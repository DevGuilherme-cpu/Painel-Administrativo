from decimal import Decimal

from django.urls import reverse

from loja.models import Cliente

from .base import LojaTestCase


class ClientesTests(LojaTestCase):
    def test_historico_e_total_comprado(self):
        pago = self.criar_pedido(status="pago", quantidade=2)
        cancelado = self.criar_pedido(status="cancelado", quantidade=1)

        resposta = self.client.get(reverse("cliente", args=[self.cliente.pk]))

        self.assertCountEqual(resposta.context["pagina"], [pago, cancelado])
        self.assertEqual(resposta.context["cliente"].total_pedidos, 2)
        self.assertEqual(resposta.context["cliente"].total_gasto, Decimal("100.00"))

    def test_lista_em_ordem_alfabetica(self):
        Cliente.objects.create(nome="Zeca", email="zeca@example.com")
        Cliente.objects.create(nome="Alice", email="alice@example.com")
        pagina = self.client.get(reverse("clientes")).context["pagina"]
        self.assertEqual([c.nome for c in pagina], ["Alice", "Ana Souza", "Zeca"])

    def test_busca_por_nome_ou_email(self):
        Cliente.objects.create(nome="Bruno", email="bruno@example.com")
        for busca, esperado in [("souza", "Ana Souza"), ("bruno@", "Bruno")]:
            with self.subTest(busca=busca):
                resposta = self.client.get(reverse("clientes"), {"q": busca})
                self.assertEqual([c.nome for c in resposta.context["pagina"]], [esperado])
