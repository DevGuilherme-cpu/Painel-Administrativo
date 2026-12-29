import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from loja.models import Cliente, Pedido, Produto, Variacao

LETRAS = ["P", "M", "G", "GG"]
NUMEROS = ["38", "40", "42", "44"]
UNICO = ["U"]

PRODUTOS = [
    ("Camiseta Básica", "camisetas", "59.90", LETRAS, ["Preto", "Branco", "Cinza"]),
    ("Camiseta Oversized", "camisetas", "89.90", LETRAS, ["Preto", "Bege"]),
    ("Camisa de Linho", "camisas", "179.90", LETRAS, ["Branco", "Azul"]),
    ("Camisa Social Slim", "camisas", "159.90", LETRAS, ["Branco", "Preto"]),
    ("Calça Jeans Reta", "calcas", "199.90", NUMEROS, ["Azul", "Preto"]),
    ("Calça de Alfaiataria", "calcas", "229.90", NUMEROS, ["Preto", "Bege"]),
    ("Vestido Midi", "vestidos", "249.90", LETRAS, ["Preto", "Verde"]),
    ("Vestido Floral", "vestidos", "219.90", LETRAS, ["Rosa", "Azul"]),
    ("Jaqueta Jeans", "casacos", "289.90", LETRAS, ["Azul", "Preto"]),
    ("Moletom com Capuz", "casacos", "189.90", LETRAS, ["Cinza", "Preto"]),
    ("Cinto de Couro", "acessorios", "79.90", UNICO, ["Preto", "Marrom"]),
    ("Boné Clássico", "acessorios", "69.90", UNICO, ["Preto", "Bege"]),
]

NOMES = [
    "Ana Souza", "Bruno Lima", "Carla Mendes", "Diego Rocha", "Elisa Martins",
    "Felipe Castro", "Gabriela Nunes", "Henrique Alves", "Isabela Ramos", "João Pereira",
    "Karina Dias", "Lucas Barbosa", "Mariana Costa", "Nicolas Freitas", "Olívia Cardoso",
    "Paulo Teixeira", "Renata Gomes", "Samuel Ribeiro", "Tatiane Moura", "Vitor Azevedo",
]  # fmt: skip

TOTAL_PEDIDOS = 120
DIAS = 90
DIAS_REAJUSTE = 45  # antes disso, os produtos custavam 10% menos


class Command(BaseCommand):
    help = "Preenche o banco com dados fictícios."

    @transaction.atomic
    def handle(self, *args, **options):
        if any(m.objects.exists() for m in (Produto, Cliente, Pedido)):
            raise CommandError("O banco já tem dados da loja. Nada foi alterado.")

        rng = random.Random(42)  # semente fixa: gera sempre os mesmos dados
        agora = timezone.now()

        precos_atuais = {}
        for nome, categoria, preco, tamanhos, cores in PRODUTOS:
            preco_antigo = round(Decimal(preco) * Decimal("0.90"), 2)
            produto = Produto.objects.create(nome=nome, categoria=categoria, preco=preco_antigo)
            precos_atuais[produto.pk] = Decimal(preco)
            for cor in cores:
                for tamanho in tamanhos:
                    estoque = rng.choice([8, 10, 15, 20, 30])
                    Variacao.objects.create(
                        produto=produto, tamanho=tamanho, cor=cor, estoque=estoque
                    )

        clientes = [
            Cliente.objects.create(
                nome=nome,
                email=f"cliente{i:02}@example.com",
                telefone=f"(11) 90000-{i:04}",
                criado_em=agora - timedelta(days=DIAS + i),
            )
            for i, nome in enumerate(NOMES, start=1)
        ]

        datas = sorted(
            agora - timedelta(minutes=rng.randrange(DIAS * 24 * 60)) for _ in range(TOTAL_PEDIDOS)
        )
        reajustado = False
        for data in datas:
            dias = (agora - data).days
            if dias <= DIAS_REAJUSTE and not reajustado:
                for pk, preco in precos_atuais.items():
                    Produto.objects.filter(pk=pk).update(preco=preco)
                reajustado = True
            if dias < 3:
                opcoes = ["pendente", "pago"]
            elif dias < 8:
                opcoes = ["pago", "enviado"]
            else:
                opcoes = ["entregue"] * 9 + ["cancelado"]
            pedido = Pedido.objects.create(cliente=rng.choice(clientes), criado_em=data)
            disponiveis = list(
                Variacao.objects.filter(estoque__gte=2).order_by("pk").select_related("produto")
            )
            for variacao in rng.sample(disponiveis, rng.randint(1, 3)):
                pedido.adicionar_item(variacao, rng.randint(1, 2))
            status = rng.choice(opcoes)
            if status == "cancelado":
                pedido.mudar_status(status)  # devolve o estoque
            else:
                pedido.status = status
                pedido.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"Criados: {len(PRODUTOS)} produtos, {Variacao.objects.count()} variações, "
                f"{len(clientes)} clientes e {TOTAL_PEDIDOS} pedidos."
            )
        )
