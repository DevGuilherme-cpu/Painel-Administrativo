from datetime import timedelta
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone

from loja.models import Variacao

from .base import LojaTestCase


class VisaoGeralTests(LojaTestCase):
    def test_so_soma_vendas_confirmadas_do_periodo(self):
        self.criar_pedido(status="pago", quantidade=2)
        self.criar_pedido(status="pendente", quantidade=1)
        self.criar_pedido(status="cancelado", quantidade=1)
        antigo = timezone.now() - timedelta(days=40)
        self.criar_pedido(status="entregue", quantidade=1, criado_em=antigo)

        contexto = self.client.get(reverse("painel")).context

        self.assertEqual(contexto["vendas"], Decimal("100.00"))
        self.assertEqual(contexto["total_pedidos"], 3)
        self.assertEqual(len(contexto["grafico"]), 30)
        self.assertEqual(contexto["grafico"][-1]["total"], 100.0)

    def test_conta_estoque_baixo_ate_o_limite(self):
        for tamanho, estoque in [("P", 0), ("G", 5), ("GG", 6)]:
            Variacao.objects.create(
                produto=self.produto, tamanho=tamanho, cor="Preto", estoque=estoque
            )
        self.assertEqual(self.client.get(reverse("painel")).context["estoque_baixo"], 2)

    def test_abre_sem_nenhuma_venda(self):
        self.assertContains(self.client.get(reverse("painel")), "Ainda não há pedidos.")
