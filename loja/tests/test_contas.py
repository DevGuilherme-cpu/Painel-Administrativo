from django.contrib.auth import get_user_model
from django.urls import reverse

from .base import LojaTestCase


class EntrarESairTests(LojaTestCase):
    def setUp(self):
        self.url = reverse("entrar")

    def entrar(self, usuario, senha="senha-de-teste", **extra):
        return self.client.post(self.url, {"username": usuario, "password": senha, **extra})

    def test_equipe_entra_e_vai_para_o_painel(self):
        self.assertRedirects(self.entrar("equipe"), reverse("painel"))

    def test_volta_para_a_pagina_pedida(self):
        self.assertRedirects(self.entrar("equipe", next="/clientes/"), "/clientes/")

    def test_nao_redireciona_para_outro_site(self):
        resposta = self.entrar("equipe", next="https://exemplo.invalid/")
        self.assertRedirects(resposta, reverse("painel"))

    def test_senha_errada_e_recusada(self):
        self.assertEqual(self.entrar("equipe", "errada").status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_quem_nao_e_da_equipe_nao_entra(self):
        self.assertContains(self.entrar("visitante"), "não faz parte da equipe")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_sair_encerra_a_sessao(self):
        self.client.force_login(self.equipe)
        self.assertRedirects(self.client.post(reverse("sair")), self.url)
        self.assertNotIn("_auth_user_id", self.client.session)


class CadastroDeMembroTests(LojaTestCase):
    """O cadastro fica dentro do painel; só a equipe (já conectada no setUp) cria contas."""

    def test_equipe_cria_conta_com_acesso(self):
        resposta = self.client.post(
            reverse("membro_novo"),
            {"username": "novo", "password1": "umaSenhaForte123", "password2": "umaSenhaForte123"},
        )
        self.assertRedirects(resposta, reverse("membro_novo"))
        membro = get_user_model().objects.get(username="novo")
        self.assertTrue(membro.is_staff)

    def test_senhas_diferentes_nao_criam_conta(self):
        self.client.post(
            reverse("membro_novo"),
            {"username": "novo", "password1": "umaSenhaForte123", "password2": "outra-coisa"},
        )
        self.assertFalse(get_user_model().objects.filter(username="novo").exists())


class LimiteDeLoginTests(LojaTestCase):
    def setUp(self):
        self.url = reverse("entrar")  # sobrescreve o login automático do setUp base

    def errar(self, vezes):
        for _ in range(vezes):
            self.client.post(self.url, {"username": "equipe", "password": "errada"})

    def test_bloqueia_apos_tentativas_demais(self):
        self.errar(5)
        resposta = self.client.post(self.url, {"username": "equipe", "password": "senha-de-teste"})
        self.assertEqual(resposta.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_certo_antes_do_limite_zera_a_contagem(self):
        self.errar(4)
        self.assertRedirects(
            self.client.post(self.url, {"username": "equipe", "password": "senha-de-teste"}),
            reverse("painel"),
        )

    def test_bloqueado_nao_revela_se_a_senha_esta_certa(self):
        self.errar(5)
        certa, errada = (
            self.client.post(self.url, {"username": "equipe", "password": senha})
            for senha in ("senha-de-teste", "errada")
        )
        self.assertContains(certa, "Muitas tentativas", status_code=429)
        for resposta in (certa, errada):
            self.assertNotContains(resposta, "errorlist", status_code=429)

    def test_bloqueio_vale_so_para_o_ip_que_errou(self):
        dados = {"username": "equipe", "password": "errada"}
        for _ in range(5):
            self.client.post(self.url, dados, headers={"X-Forwarded-For": "203.0.113.5"})
        dados["password"] = "senha-de-teste"
        resposta = self.client.post(self.url, dados, headers={"X-Forwarded-For": "203.0.113.9"})
        self.assertRedirects(resposta, reverse("painel"))

    def test_caractere_nulo_no_usuario_nao_derruba_a_pagina(self):
        resposta = self.client.post(self.url, {"username": "a\x00", "password": "x"})
        self.assertEqual(resposta.status_code, 200)
