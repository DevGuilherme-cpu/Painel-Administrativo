from django.urls import reverse

from loja.models import Produto, Variacao

from .base import LojaTestCase


def dados(*variacoes, existentes=0, **produto):
    """Monta o POST do formulário: cada variação é um dicionário com os campos da linha."""
    campos = {"nome": "Calça", "categoria": "calcas", "preco": "120.00", **produto}
    campos |= {"variacoes-TOTAL_FORMS": len(variacoes), "variacoes-INITIAL_FORMS": existentes}
    for n, variacao in enumerate(variacoes):
        linha = {"tamanho": "40", "cor": "Azul", "estoque": 5, **variacao}
        campos |= {f"variacoes-{n}-{campo}": valor for campo, valor in linha.items()}
    return campos


class FormularioTests(LojaTestCase):
    def assertRecusado(self, campos, mensagem, url=None):
        resposta = self.client.post(url or reverse("produto_novo"), campos)
        self.assertContains(resposta, mensagem)
        self.assertEqual(Produto.objects.count(), 1)

    def test_cadastra_produto_com_variacoes(self):
        resposta = self.client.post(reverse("produto_novo"), dados({}, {"tamanho": "42"}))
        self.assertRedirects(resposta, reverse("produtos"))
        self.assertEqual(Produto.objects.get(nome="Calça").tamanhos, ["40", "42"])

    def test_recusa_dados_invalidos(self):
        self.assertRecusado(dados({}, nome=""), "Este campo é obrigatório.")
        self.assertRecusado(dados({}, preco="0"), "maior ou igual a 0.01")
        self.assertRecusado(dados({"estoque": -1}), "maior ou igual a 0")
        self.assertRecusado(dados({"DELETE": "on"}), "Cadastre pelo menos uma variação.")

    def test_recusa_variacoes_repetidas_no_mesmo_envio(self):
        self.assertRecusado(dados({"cor": "Azul"}, {"cor": "azul"}), "variações repetidas")

    def test_recusa_variacao_que_o_produto_ja_tem(self):
        campos = dados(
            {"id": self.variacao.pk, "tamanho": "M", "cor": "Preto"},
            {"tamanho": "M", "cor": "preto"},
            existentes=1,
        )
        url = reverse("produto_editar", args=[self.produto.pk])
        self.assertEqual(self.client.post(url, campos).status_code, 200)
        self.assertEqual(self.produto.variacoes.count(), 1)

    def test_edita_preco_e_estoque(self):
        campos = dados(
            {"id": self.variacao.pk, "tamanho": "M", "cor": "Preto", "estoque": 33},
            existentes=1,
            preco="75.50",
        )
        self.client.post(reverse("produto_editar", args=[self.produto.pk]), campos)
        self.assertEstoque(33)
        self.assertEqual(str(Produto.objects.get(pk=self.produto.pk).preco), "75.50")

    def test_nao_remove_variacao_vendida(self):
        self.criar_pedido()
        campos = dados(
            {"id": self.variacao.pk, "tamanho": "M", "cor": "Preto", "DELETE": "on"},
            {"tamanho": "G"},
            existentes=1,
        )
        url = reverse("produto_editar", args=[self.produto.pk])
        self.assertRecusado(campos, "já foi vendida", url)
        self.assertTrue(Variacao.objects.filter(pk=self.variacao.pk).exists())


class ExcluirTests(LojaTestCase):
    def setUp(self):
        super().setUp()
        self.url = reverse("produto_excluir", args=[self.produto.pk])

    def test_abrir_a_confirmacao_nao_exclui(self):
        self.assertContains(self.client.get(self.url), "Excluir Camiseta?")
        self.assertTrue(Produto.objects.exists())

    def test_confirmar_exclui(self):
        self.assertRedirects(self.client.post(self.url), reverse("produtos"))
        self.assertFalse(Produto.objects.exists())

    def test_produto_vendido_nao_e_excluido(self):
        self.criar_pedido()
        self.assertContains(self.client.get(self.url), "não pode ser excluído")
        self.assertContains(self.client.post(self.url, follow=True), "já foi vendido")
        self.assertTrue(Produto.objects.exists())


class ListaTests(LojaTestCase):
    def setUp(self):
        super().setUp()
        self.calca = Produto.objects.create(nome="Calça", categoria="calcas", preco=100)
        Variacao.objects.create(produto=self.calca, tamanho="40", cor="Azul", estoque=20)
        Variacao.objects.create(produto=self.calca, tamanho="42", cor="Preto", estoque=2)

    def assertLista(self, filtro, *esperados):
        with self.subTest(filtro=filtro):
            resposta = self.client.get(reverse("produtos"), filtro)
            self.assertEqual({p.nome for p in resposta.context["pagina"]}, set(esperados))

    def test_busca_e_filtros(self):
        self.assertLista({}, "Camiseta", "Calça")
        self.assertLista({"q": "camis"}, "Camiseta")
        self.assertLista({"categoria": "calcas"}, "Calça")
        self.assertLista({"cor": "Preto"}, "Camiseta", "Calça")
        self.assertLista({"estoque_baixo": "on"}, "Calça")

    def test_filtros_valem_para_a_mesma_variacao(self):
        self.assertLista({"tamanho": "42", "cor": "Preto"}, "Calça")
        self.assertLista({"tamanho": "40", "cor": "Preto"})
