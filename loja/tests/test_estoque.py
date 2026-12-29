from decimal import Decimal

from django.core.exceptions import ValidationError

from loja.models import ItemPedido, Pedido

from .base import LojaTestCase


class EstoqueTests(LojaTestCase):
    def test_vender_baixa_o_estoque(self):
        self.criar_pedido(quantidade=3)
        self.assertEstoque(7)

    def test_nao_vende_mais_do_que_tem(self):
        pedido = Pedido.objects.create(cliente=self.cliente)
        with self.assertRaises(ValidationError):
            pedido.adicionar_item(self.variacao, 11)
        self.assertEstoque(10)
        self.assertFalse(pedido.itens.exists())

    def test_quantidade_precisa_ser_positiva(self):
        pedido = Pedido.objects.create(cliente=self.cliente)
        for quantidade in (0, -1):
            with self.subTest(quantidade=quantidade), self.assertRaises(ValidationError):
                pedido.adicionar_item(self.variacao, quantidade)
        self.assertEstoque(10)

    def test_cancelar_devolve_o_estoque_uma_vez_so(self):
        pedido = self.criar_pedido(quantidade=3)
        copia_antiga = Pedido.objects.get(pk=pedido.pk)
        pedido.mudar_status("cancelado")
        self.assertEstoque(10)
        with self.assertRaises(ValidationError):
            copia_antiga.mudar_status("cancelado")
        self.assertEstoque(10)

    def test_outras_mudancas_de_status_nao_mexem_no_estoque(self):
        pedido = self.criar_pedido(quantidade=3)
        for status in ("pago", "enviado", "entregue"):
            pedido.mudar_status(status)
        self.assertEstoque(7)

    def test_item_mantem_o_preco_do_momento_da_venda(self):
        pedido = self.criar_pedido(quantidade=2)
        self.produto.preco = Decimal("80.00")
        self.produto.save()

        item = ItemPedido.objects.get(pedido=pedido)
        item.save()

        self.assertEqual(item.preco_unitario, Decimal("50.00"))
        self.assertEqual(pedido.total, Decimal("100.00"))
