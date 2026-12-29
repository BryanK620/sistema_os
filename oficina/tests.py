from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Cliente, Equipamento, Item, ItemOS, OrdemServico
from .services import remover_item, salvar_item


class OficinaTests(TestCase):
    def setUp(self):
        cliente = Cliente.objects.create(
            nome="Ana", cpf="52998224725", telefone="1")
        aparelho = Equipamento.objects.create(
            cliente=cliente, tipo="Notebook", marca="X", modelo="Y")
        self.os = OrdemServico.objects.create(
            cliente=cliente, equipamento=aparelho, defeito_relatado="Não liga")
        self.peca = Item.objects.create(
            nome="SSD", tipo=Item.Tipo.PECA, preco=100, estoque=3)

    def estoque(self):
        self.peca.refresh_from_db()
        return self.peca.estoque

    def test_baixa_edicao_e_devolucao(self):
        linha = ItemOS(ordem=self.os, item=self.peca, quantidade=2)
        salvar_item(linha)
        self.assertEqual(self.estoque(), 1)
        linha.quantidade = 3
        salvar_item(linha)
        self.assertEqual(self.estoque(), 0)
        remover_item(linha)
        self.assertEqual(self.estoque(), 3)

    def test_estoque_insuficiente(self):
        with self.assertRaises(ValidationError):
            salvar_item(ItemOS(ordem=self.os, item=self.peca, quantidade=4))
        self.assertEqual(self.estoque(), 3)
        self.assertFalse(ItemOS.objects.exists())

    def test_consulta_publica(self):
        for termo in (self.os.protocolo, "529.982.247-25"):
            resposta = self.client.post(reverse("consulta"), {"termo": termo})
            self.assertContains(resposta, self.os.protocolo)

    def test_dashboard(self):
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)
        from django.contrib.auth.models import User
        self.client.force_login(User.objects.create_superuser("adm"))
        self.assertContains(self.client.get(reverse("dashboard")), "Total de OS")

    def test_admin_salva_os_com_peca(self):
        from django.contrib.auth.models import User
        self.client.force_login(User.objects.create_superuser("adm"))
        url = reverse("admin:oficina_ordemservico_change", args=[self.os.pk])
        resposta = self.client.post(url, {
            "cliente": self.os.cliente_id,
            "equipamento": self.os.equipamento_id,
            "defeito_relatado": "Não liga", "status": "CONCLUIDA",
            "itens-TOTAL_FORMS": 1, "itens-INITIAL_FORMS": 0,
            "itens-0-item": self.peca.pk, "itens-0-quantidade": 2,
        })
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(self.estoque(), 1)

    def test_fluxo_pelas_telas(self):
        from django.contrib.auth.models import User
        self.client.force_login(User.objects.create_superuser("adm"))
        r = self.client.post(reverse("cliente_novo"), {
            "nome": "Bia", "cpf": "111.444.777-35", "telefone": "2"})
        self.assertEqual(r.status_code, 302)
        cliente = Cliente.objects.get(cpf="11144477735")
        r = self.client.post(reverse("aparelho_novo"), {
            "cliente": cliente.pk, "tipo": "Celular", "marca": "M", "modelo": "N"})
        self.assertEqual(r.status_code, 302)
        r = self.client.post(reverse("os_nova"), {
            "equipamento": cliente.equipamentos.get().pk,
            "defeito_relatado": "Tela", "status": "ABERTA", "prazo": "2020-01-01"})
        self.assertEqual(r.status_code, 302)
        ordem = cliente.ordens.get()
        url = reverse("os_detalhe", args=[ordem.pk])
        for _ in range(2):
            self.client.post(url, {"item": self.peca.pk, "quantidade": 1})
        self.assertEqual(ordem.itens.get().quantidade, 2)
        self.assertEqual(self.estoque(), 1)
        self.assertContains(self.client.post(url, {"item": self.peca.pk, "quantidade": 5}),
                            "Estoque insuficiente")
        self.client.post(reverse("item_remover", args=[ordem.itens.get().pk]))
        self.assertEqual(self.estoque(), 3)
        for nome in ("dashboard", "ordens", "clientes", "estoque", "item_novo"):
            self.assertEqual(self.client.get(reverse(nome)).status_code, 200)
        self.assertEqual(self.client.get(url).status_code, 200)
