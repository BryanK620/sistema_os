from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F

from .models import Item, ItemOS, OrdemServico


def _baixar(item_id, quantidade):
    pecas = Item.objects.filter(pk=item_id, tipo=Item.Tipo.PECA)
    # UPDATE condicional: confere e baixa em um único comando no banco
    baixou = pecas.filter(estoque__gte=quantidade).update(
        estoque=F("estoque") - quantidade)
    if not baixou and pecas.exists():
        raise ValidationError("Estoque insuficiente.")


def _devolver(item_id, quantidade):
    Item.objects.filter(pk=item_id, tipo=Item.Tipo.PECA).update(
        estoque=F("estoque") + quantidade)


def _travar(ordem_id):
    # Duas edições da mesma OS entram em fila (vale no PostgreSQL)
    OrdemServico.objects.select_for_update().get(pk=ordem_id)


@transaction.atomic
def salvar_item(linha):
    """Cria ou edita um item da OS, ajustando o estoque."""
    _travar(linha.ordem_id)
    antiga = ItemOS.objects.filter(pk=linha.pk).first() if linha.pk else None
    if antiga:
        _devolver(antiga.item_id, antiga.quantidade)
        trocou = antiga.item_id != linha.item_id
        if trocou and linha.preco_unitario == antiga.preco_unitario:
            linha.preco_unitario = None  # usa o preço do novo item
    _baixar(linha.item_id, linha.quantidade)
    linha.save()


@transaction.atomic
def remover_item(linha):
    _travar(linha.ordem_id)
    atual = ItemOS.objects.filter(pk=linha.pk).first()
    if atual:
        _devolver(atual.item_id, atual.quantidade)
        atual.delete()
