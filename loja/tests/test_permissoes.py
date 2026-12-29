from django.urls import reverse

from loja.urls import urlpatterns

from .base import LojaTestCase

PUBLICAS = {"entrar", "sair"}


class PermissoesTests(LojaTestCase):
    """Percorre todas as rotas, então uma página nova já nasce testada."""

    def urls(self):
        pks = {"produto": self.produto.pk, "pedido": self.criar_pedido().pk}
        pks["cliente"] = self.cliente.pk
        for rota in urlpatterns:
            if rota.name not in PUBLICAS:
                args = [pks[rota.name.split("_")[0]]] if "<int:pk>" in str(rota.pattern) else []
                yield reverse(rota.name, args=args)

    def test_sem_login_vai_para_a_tela_de_entrar(self):
        self.client.logout()
        for url in self.urls():
            with self.subTest(url=url):
                self.assertRedirects(self.client.get(url), f"{reverse('entrar')}?next={url}")

    def test_usuario_comum_recebe_403(self):
        self.client.force_login(self.visitante)
        for url in self.urls():
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_equipe_acessa_tudo(self):
        for url in self.urls():
            with self.subTest(url=url):
                esperado = 405 if url.endswith("/status/") else 200
                self.assertEqual(self.client.get(url).status_code, esperado)
