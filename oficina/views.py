from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Count, DecimalField, F, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, ListView, UpdateView

from .forms import (AdicionarItemForm, ClienteForm, ConsultaForm,
                    EquipamentoForm, ItemForm, OSForm)
from .models import Cliente, Equipamento, Item, ItemOS, OrdemServico
from .services import remover_item, salvar_item


def consulta(request):
    # POST evita que o CPF apareça na URL e nos logs de acesso
    form = ConsultaForm(request.POST or None)
    ordens = None
    if form.is_valid():
        termo = form.cleaned_data["termo"]
        campo = "protocolo" if termo.startswith("OS") else "cliente__cpf"
        ordens = OrdemServico.objects.filter(
            **{campo: termo}).select_related("equipamento")
    return render(request, "oficina/consulta.html",
                  {"form": form, "ordens": ordens})


def dashboard(request):
    hoje = timezone.localdate()
    S = OrdemServico.Status
    todas = OrdemServico.objects.all()
    finalizada = Q(status__in=[S.CONCLUIDA, S.ENTREGUE])
    atrasada = ~finalizada & Q(prazo__lt=hoje)
    no_prazo = ~finalizada & (Q(prazo__gte=hoje) | Q(prazo__isnull=True))
    r = todas.aggregate(
        total=Count("pk"),
        abertas=Count("pk", filter=no_prazo & Q(status=S.ABERTA)),
        andamento=Count("pk", filter=no_prazo & ~Q(status=S.ABERTA)),
        concluidas=Count("pk", filter=finalizada),
        atrasadas=Count("pk", filter=atrasada),
    )
    faturamento = ItemOS.objects.filter(
        ordem__concluida_em__year=hoje.year,
        ordem__concluida_em__month=hoje.month,
    ).aggregate(total=Sum(F("quantidade") * F("preco_unitario"),
                          output_field=DecimalField()))["total"] or Decimal("0")
    dias = [hoje - timedelta(days=n) for n in range(6, -1, -1)]
    return render(request, "oficina/dashboard.html", {
        "r": r,
        "faturamento": faturamento,
        "rosca": [r["abertas"], r["andamento"], r["concluidas"], r["atrasadas"]],
        "dias": [d.strftime("%d/%m") for d in dias],
        "por_dia": [todas.filter(aberta_em__date=d).count() for d in dias],
        "recentes": todas.select_related("cliente", "tecnico")[:5],
    })


class Lista(ListView):
    paginate_by = 20
    busca = []

    def get_queryset(self):
        qs = super().get_queryset()
        termo = self.request.GET.get("q", "").strip()
        if termo:
            filtro = Q()
            for campo in self.busca:
                filtro |= Q(**{f"{campo}__icontains": termo})
            qs = qs.filter(filtro)
        return qs


class OrdemLista(Lista):
    model = OrdemServico
    busca = ["protocolo", "cliente__nome", "defeito_relatado"]


class ClienteLista(Lista):
    model = Cliente
    busca = ["nome", "cpf"]


class ItemLista(Lista):
    model = Item
    busca = ["nome"]


class Salvar:
    """Comportamento comum das telas de formulário."""
    template_name = "oficina/form.html"
    titulo = ""

    def get_context_data(self, **kwargs):
        return super().get_context_data(titulo=self.titulo, **kwargs)

    def form_valid(self, form):
        resposta = super().form_valid(form)
        messages.success(self.request, "Salvo com sucesso.")
        return resposta


class ClienteNovo(Salvar, CreateView):
    form_class, titulo = ClienteForm, "Novo cliente"

    def get_success_url(self):
        return reverse("aparelho_novo") + f"?cliente={self.object.pk}"


class ClienteEditar(Salvar, UpdateView):
    model, form_class, titulo = Cliente, ClienteForm, "Editar cliente"
    success_url = reverse_lazy("clientes")


class AparelhoNovo(Salvar, CreateView):
    form_class, titulo = EquipamentoForm, "Novo aparelho"

    def get_initial(self):
        return {"cliente": self.request.GET.get("cliente")}

    def get_success_url(self):
        return reverse("os_nova") + f"?equipamento={self.object.pk}"


class ItemNovo(Salvar, CreateView):
    form_class, titulo = ItemForm, "Nova peça ou serviço"
    success_url = reverse_lazy("estoque")


class ItemEditar(Salvar, UpdateView):
    model, form_class, titulo = Item, ItemForm, "Editar peça ou serviço"
    success_url = reverse_lazy("estoque")


class OrdemNova(Salvar, CreateView):
    form_class, titulo = OSForm, "Nova ordem de serviço"

    def get_initial(self):
        return {"equipamento": self.request.GET.get("equipamento")}

    def get_success_url(self):
        return reverse("os_detalhe", args=[self.object.pk])


class OrdemEditar(Salvar, UpdateView):
    model, form_class, titulo = OrdemServico, OSForm, "Editar ordem de serviço"

    def get_success_url(self):
        return reverse("os_detalhe", args=[self.object.pk])


def os_detalhe(request, pk):
    ordem = get_object_or_404(OrdemServico, pk=pk)
    form = AdicionarItemForm(request.POST or None)
    if form.is_valid():
        item = form.cleaned_data["item"]
        linha = (ordem.itens.filter(item=item).first()
                 or ItemOS(ordem=ordem, item=item, quantidade=0))
        linha.quantidade += form.cleaned_data["quantidade"]
        try:
            salvar_item(linha)
            return redirect("os_detalhe", pk=pk)
        except ValidationError as erro:
            form.add_error(None, erro)
    return render(request, "oficina/os_detalhe.html",
                  {"os": ordem, "form": form})


@require_POST
def item_remover(request, pk):
    linha = get_object_or_404(ItemOS, pk=pk)
    remover_item(linha)
    return redirect("os_detalhe", pk=linha.ordem_id)
