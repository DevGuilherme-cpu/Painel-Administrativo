from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase

from loja.models import Pedido


class PopularBancoTests(TestCase):
    def test_popula_uma_vez_e_recusa_a_segunda(self):
        call_command("popular_banco", stdout=StringIO())
        self.assertEqual(Pedido.objects.count(), 120)
        with self.assertRaises(CommandError):
            call_command("popular_banco", stdout=StringIO())
        self.assertEqual(Pedido.objects.count(), 120)
