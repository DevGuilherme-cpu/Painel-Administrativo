from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import clientes, contas, painel, pedidos, produtos

urlpatterns = [
    path("entrar/", contas.EntrarView.as_view(), name="entrar"),
    path("sair/", login_not_required(LogoutView.as_view()), name="sair"),
    path("equipe/nova/", contas.novo_membro, name="membro_novo"),
    path("", painel.visao_geral, name="painel"),
    path("produtos/", produtos.lista, name="produtos"),
    path("produtos/novo/", produtos.formulario, name="produto_novo"),
    path("produtos/<int:pk>/editar/", produtos.formulario, name="produto_editar"),
    path("produtos/<int:pk>/excluir/", produtos.excluir, name="produto_excluir"),
    path("pedidos/", pedidos.lista, name="pedidos"),
    path("pedidos/<int:pk>/", pedidos.detalhe, name="pedido"),
    path("pedidos/<int:pk>/status/", pedidos.mudar_status, name="pedido_status"),
    path("clientes/", clientes.lista, name="clientes"),
    path("clientes/<int:pk>/", clientes.detalhe, name="cliente"),
]
