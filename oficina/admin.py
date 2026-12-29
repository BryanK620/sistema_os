from django.contrib import admin
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet

from .models import Cliente, Equipamento, Item, ItemOS, OrdemServico
from .services import remover_item, salvar_item


class ItemOSFormSet(BaseInlineFormSet):
    def clean(self):
        """Mostra a falta de estoque como erro no formulário."""
        super().clean()
        for form in self.forms:
            dados = getattr(form, "cleaned_data", {})
            item = dados.get("item")
            if not item or dados.get("DELETE") or item.tipo != Item.Tipo.PECA:
                continue
            reservado = 0
            if form.initial.get("item") == item.pk:
                reservado = form.initial.get("quantidade", 0)
            if dados.get("quantidade", 0) - reservado > item.estoque:
                raise ValidationError(f"Estoque insuficiente: {item}.")


class ItemOSInline(admin.TabularInline):
    model = ItemOS
    formset = ItemOSFormSet
    extra = 1
    autocomplete_fields = ["item"]


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ["nome", "cpf", "telefone"]
    search_fields = ["nome", "cpf"]


@admin.register(Equipamento)
class EquipamentoAdmin(admin.ModelAdmin):
    list_display = ["__str__", "cliente", "numero_serie"]
    search_fields = ["marca", "modelo", "numero_serie", "cliente__nome"]
    autocomplete_fields = ["cliente"]


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ["nome", "tipo", "preco", "estoque", "ativo"]
    list_filter = ["tipo", "ativo"]
    search_fields = ["nome"]


@admin.register(OrdemServico)
class OrdemServicoAdmin(admin.ModelAdmin):
    list_display = ["protocolo", "cliente", "status", "aberta_em", "valor_total"]
    list_filter = ["status"]
    search_fields = ["protocolo", "cliente__nome", "cliente__cpf"]
    autocomplete_fields = ["cliente", "equipamento"]
    readonly_fields = ["protocolo", "valor_total"]
    inlines = [ItemOSInline]

    def has_delete_permission(self, request, obj=None):
        return False  # OS é histórico; apagar perderia o controle do estoque

    def save_formset(self, request, form, formset, change):
        formset.save(commit=False)
        for linha in formset.deleted_objects:
            remover_item(linha)
        alteradas = [obj for obj, _ in formset.changed_objects]
        for linha in alteradas + formset.new_objects:
            salvar_item(linha)
