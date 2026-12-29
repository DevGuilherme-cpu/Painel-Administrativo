from django.urls import reverse

from loja.models import Cliente, Pedido

from .base import LojaTestCase


class PedidosTests(LojaTestCase):
    def mudar(self, pedido, status):
        url = reverse("pedido_status", args=[pedido.pk])
        resposta = self.client.post(url, {"status": status}, follow=True)
        pedido.refresh_from_db()
        return resposta

    def test_muda_o_status(self):
        pedido = self.criar_pedido()
        self.assertContains(self.mudar(pedido, "pago"), "agora está como Pago")
        self.assertEqual(pedido.status, "pago")

    def test_cancelar_pela_tela_devolve_o_estoque(self):
        self.mudar(self.criar_pedido(), "cancelado")
        self.assertEstoque(10)

    def test_recusa_mudancas_invalidas(self):
        for atual, novo in [
            ("entregue", "cancelado"),
            ("cancelado", "pago"),
            ("pendente", "entregue"),
            ("pendente", "inventado"),
        ]:
            with self.subTest(atual=atual, novo=novo):
                pedido = self.criar_pedido(status=atual, quantidade=1)
                self.assertContains(self.mudar(pedido, novo), "não aceita essa mudança")
                self.assertEqual(pedido.status, atual)

    def test_detalhe_mostra_o_preco_da_venda(self):
        pedido = self.criar_pedido()
        self.produto.preco = 999
        self.produto.save()
        resposta = self.client.get(reverse("pedido", args=[pedido.pk]))
        self.assertContains(resposta, "100,00")
        self.assertNotContains(resposta, "999")

    def test_busca_e_filtro(self):
        da_ana = self.criar_pedido()
        do_bruno = Pedido.objects.create(
            cliente=Cliente.objects.create(nome="Bruno", email="bruno@example.com"), status="pago"
        )
        for filtro, esperados in [
            ({"q": "ana"}, [da_ana]),
            ({"q": f"#{do_bruno.pk}"}, [do_bruno]),
            ({"q": "9" * 30}, []),
            ({"status": "pago"}, [do_bruno]),
        ]:
            with self.subTest(filtro=filtro):
                resposta = self.client.get(reverse("pedidos"), filtro)
                self.assertEqual(list(resposta.context["pagina"]), esperados)
