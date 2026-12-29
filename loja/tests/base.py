from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from loja.models import Cliente, Pedido, Produto, Variacao


class LojaTestCase(TestCase):
    """Dados mínimos usados pelos testes, já com alguém da equipe conectado."""

    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.equipe = Usuario.objects.create_user("equipe", password="senha-de-teste", is_staff=True)
        cls.visitante = Usuario.objects.create_user("visitante", password="senha-de-teste")
        cls.produto = Produto.objects.create(
            nome="Camiseta", categoria="camisetas", preco=Decimal("50.00")
        )
        cls.variacao = Variacao.objects.create(
            produto=cls.produto, tamanho="M", cor="Preto", estoque=10
        )
        cls.cliente = Cliente.objects.create(nome="Ana Souza", email="ana@example.com")

    def setUp(self):
        self.client.force_login(self.equipe)

    def criar_pedido(self, status="pendente", quantidade=2, **campos):
        pedido = Pedido.objects.create(cliente=self.cliente, status=status, **campos)
        pedido.adicionar_item(self.variacao, quantidade)
        return pedido

    def assertEstoque(self, esperado):
        self.variacao.refresh_from_db()
        self.assertEqual(self.variacao.estoque, esperado)
