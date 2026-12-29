import re

from django import forms

from .models import Cliente, Equipamento, Item, OrdemServico


class BootstrapMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            w = campo.widget
            if isinstance(w, forms.CheckboxInput):
                w.attrs["class"] = "form-check-input"
            elif isinstance(w, forms.Select):
                w.attrs["class"] = "form-select"
            else:
                w.attrs["class"] = "form-control"


class ClienteForm(BootstrapMixin, forms.ModelForm):
    cpf = forms.CharField(label="CPF", max_length=14)

    class Meta:
        model = Cliente
        fields = ["nome", "cpf", "telefone", "email"]

    def clean_cpf(self):
        return re.sub(r"[.\- ]", "", self.cleaned_data["cpf"])


class EquipamentoForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Equipamento
        fields = ["cliente", "tipo", "marca", "modelo", "numero_serie"]


class ItemForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Item
        fields = ["nome", "tipo", "preco", "estoque", "ativo"]


class OSForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = OrdemServico
        fields = ["equipamento", "defeito_relatado", "diagnostico",
                  "status", "tecnico", "prazo"]
        widgets = {
            "defeito_relatado": forms.Textarea(attrs={"rows": 3}),
            "diagnostico": forms.Textarea(attrs={"rows": 3}),
            "prazo": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        campo = self.fields["equipamento"]
        campo.queryset = Equipamento.objects.select_related(
            "cliente").order_by("cliente__nome")
        campo.label_from_instance = lambda e: f"{e.cliente} - {e}"
        tecnicos = self.fields["tecnico"]
        tecnicos.queryset = tecnicos.queryset.filter(
            is_staff=True, is_active=True)

    def clean(self):
        dados = super().clean()
        aparelho = dados.get("equipamento")
        # o cliente vem do aparelho: ninguém escolhe a combinação errada
        if aparelho and (not self.instance.pk
                         or "equipamento" in self.changed_data):
            self.instance.cliente = aparelho.cliente
        return dados


class AdicionarItemForm(BootstrapMixin, forms.Form):
    item = forms.ModelChoiceField(
        label="Peça ou serviço", queryset=Item.objects.filter(ativo=True))
    quantidade = forms.IntegerField(min_value=1, initial=1)


class ConsultaForm(forms.Form):
    termo = forms.CharField(
        label="Número da OS ou CPF", max_length=20,
        widget=forms.TextInput(attrs={"class": "form-control"}))

    def clean_termo(self):
        termo = self.cleaned_data["termo"].strip().upper()
        if termo.startswith("OS"):
            return termo
        cpf = re.sub(r"[.\- ]", "", termo)
        if re.fullmatch(r"[0-9]{11}", cpf):
            return cpf
        raise forms.ValidationError("Informe o número da OS ou o CPF.")
