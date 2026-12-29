from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views


def equipe(view):
    """Só usuários da equipe (is_staff) entram."""
    return staff_member_required(view, login_url="login")


urlpatterns = [
    path("", views.consulta, name="consulta"),
    path("login/", LoginView.as_view(template_name="oficina/login.html"), name="login"),
    path("sair/", LogoutView.as_view(), name="logout"),
    path("dashboard/", equipe(views.dashboard), name="dashboard"),
    path("ordens/", equipe(views.OrdemLista.as_view()), name="ordens"),
    path("ordens/nova/", equipe(views.OrdemNova.as_view()), name="os_nova"),
    path("ordens/<int:pk>/", equipe(views.os_detalhe), name="os_detalhe"),
    path("ordens/<int:pk>/editar/", equipe(views.OrdemEditar.as_view()), name="os_editar"),
    path("itens-os/<int:pk>/remover/", equipe(views.item_remover), name="item_remover"),
    path("clientes/", equipe(views.ClienteLista.as_view()), name="clientes"),
    path("clientes/novo/", equipe(views.ClienteNovo.as_view()), name="cliente_novo"),
    path("clientes/<int:pk>/", equipe(views.ClienteEditar.as_view()), name="cliente_editar"),
    path("aparelhos/novo/", equipe(views.AparelhoNovo.as_view()), name="aparelho_novo"),
    path("estoque/", equipe(views.ItemLista.as_view()), name="estoque"),
    path("estoque/novo/", equipe(views.ItemNovo.as_view()), name="item_novo"),
    path("estoque/<int:pk>/", equipe(views.ItemEditar.as_view()), name="item_editar"),
]
