import re
import secrets
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Sum
from django.utils import timezone


def validar_cpf(valor):
    """Aceita só 11 dígitos e confere os dois dígitos verificadores."""
    # valor == valor[0] * 11 barra sequências como 11111111111
    if not re.fullmatch(r"[0-9]{11}", valor) or valor == valor[0] * 11:
        raise ValidationError("CPF inválido. Informe os 11 números.")

    for n in (9, 10):
        pesos = range(n + 1, 1, -1)
        soma = sum(int(d) * p for d, p in zip(valor[:n], pesos))
        if soma * 10 % 11 % 10 != int(valor[n]):
            raise ValidationError("CPF inválido.")


def gerar_protocolo():
    """Ex.: OS2026-9F3A1C7B (aleatório, difícil de adivinhar)."""
    ano = timezone.localdate().year
    return f"OS{ano}-{secrets.token_hex(4).upper()}"


class Cliente(models.Model):
    nome = models.CharField(max_length=120)
    cpf = models.CharField("CPF", max_length=11, unique=True,
                           validators=[validar_cpf])
    telefone = models.CharField(max_length=20)
    email = models.EmailField("e-mail", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Equipamento(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT,
                                related_name="equipamentos")
    tipo = models.CharField(max_length=50)  # notebook, celular...
    marca = models.CharField(max_length=50)
    modelo = models.CharField(max_length=80)
    numero_serie = models.CharField("número de série", max_length=80,
                                    blank=True)

    def __str__(self):
        return f"{self.tipo} {self.marca} {self.modelo}"


class Item(models.Model):
    """Peça ou serviço do catálogo."""

    class Tipo(models.TextChoices):
        PECA = "PECA", "Peça"
        SERVICO = "SERVICO", "Serviço"

    nome = models.CharField(max_length=120)
    tipo = models.CharField(max_length=7, choices=Tipo.choices)
    preco = models.DecimalField("preço", max_digits=10, decimal_places=2,
                                validators=[MinValueValidator(Decimal("0"))])
    estoque = models.PositiveIntegerField(default=0)  # ignorado em serviços
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nome"]
        verbose_name_plural = "itens"

    def __str__(self):
        return self.nome


class OrdemServico(models.Model):
    class Status(models.TextChoices):
        ABERTA = "ABERTA", "Aberta"
        EM_ANALISE = "EM_ANALISE", "Em análise"
        AGUARDANDO_PECA = "AGUARDANDO_PECA", "Aguardando peça"
        CONCLUIDA = "CONCLUIDA", "Concluída"
        ENTREGUE = "ENTREGUE", "Entregue"

    protocolo = models.CharField(max_length=20, unique=True, editable=False,
                                 default=gerar_protocolo)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT,
                                related_name="ordens")
    equipamento = models.ForeignKey(Equipamento, on_delete=models.PROTECT,
                                    related_name="ordens")
    defeito_relatado = models.TextField()
    diagnostico = models.TextField("diagnóstico técnico", blank=True)
    status = models.CharField(max_length=15, choices=Status.choices,
                              default=Status.ABERTA, db_index=True)
    itens_catalogo = models.ManyToManyField(Item, through="ItemOS",
                                            related_name="ordens", blank=True)
    tecnico = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="técnico",
        on_delete=models.SET_NULL, null=True, blank=True)
    prazo = models.DateField(null=True, blank=True)
    aberta_em = models.DateTimeField(auto_now_add=True)
    concluida_em = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-aberta_em"]
        verbose_name = "ordem de serviço"
        verbose_name_plural = "ordens de serviço"

    def __str__(self):
        return self.protocolo

    def clean(self):
        super().clean()
        if (self.cliente_id and self.equipamento_id
                and self.equipamento.cliente_id != self.cliente_id):
            raise ValidationError(
                {"equipamento": "Este equipamento é de outro cliente."}
            )

    def save(self, *args, **kwargs):
        finalizada = self.status in (self.Status.CONCLUIDA,
                                     self.Status.ENTREGUE)
        if finalizada and not self.concluida_em:
            self.concluida_em = timezone.now()
        elif not finalizada:
            self.concluida_em = None  # OS reaberta
        super().save(*args, **kwargs)

    @property
    def atrasada(self):
        finalizada = self.status in ("CONCLUIDA", "ENTREGUE")
        return bool(self.prazo and not finalizada
                    and self.prazo < timezone.localdate())

    @property
    def valor_total(self):
        if not self.pk:  # OS ainda não salva não tem itens
            return Decimal("0.00")
        resultado = self.itens.aggregate(
            total=Sum(
                F("quantidade") * F("preco_unitario"),
                output_field=models.DecimalField(max_digits=12,
                                                 decimal_places=2),
            )
        )
        return resultado["total"] or Decimal("0.00")


class ItemOS(models.Model):
    """Tabela intermediária entre OrdemServico e Item."""

    ordem = models.ForeignKey(OrdemServico, on_delete=models.CASCADE,
                              related_name="itens")
    item = models.ForeignKey(Item, on_delete=models.PROTECT,
                             related_name="usos")
    quantidade = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1)]
    )
    preco_unitario = models.DecimalField(
        "preço unitário", max_digits=10, decimal_places=2, blank=True,
        validators=[MinValueValidator(Decimal("0"))],
    )

    class Meta:
        verbose_name = "item da OS"
        verbose_name_plural = "itens da OS"
        constraints = [
            models.UniqueConstraint(fields=["ordem", "item"],
                                    name="item_unico_por_os"),
            models.CheckConstraint(condition=models.Q(quantidade__gte=1),
                                   name="quantidade_minima_1"),
        ]

    def __str__(self):
        return f"{self.quantidade}x {self.item}"

    def save(self, *args, **kwargs):
        if self.preco_unitario is None:
            self.preco_unitario = self.item.preco  # congela o preço
        super().save(*args, **kwargs)
