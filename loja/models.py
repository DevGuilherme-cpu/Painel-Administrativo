from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.db.models import F
from django.db.models.functions import Lower
from django.utils import timezone

ESTOQUE_BAIXO = 5  # uma variação com esta quantidade ou menos aparece como estoque baixo


class Produto(models.Model):
    class Categoria(models.TextChoices):
        CAMISETAS = "camisetas", "Camisetas"
        CAMISAS = "camisas", "Camisas"
        CALCAS = "calcas", "Calças"
        VESTIDOS = "vestidos", "Vestidos"
        CASACOS = "casacos", "Casacos"
        ACESSORIOS = "acessorios", "Acessórios"

    nome = models.CharField(max_length=120)
    categoria = models.CharField(max_length=20, choices=Categoria)
    preco = models.DecimalField(
        "preço", max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    criado_em = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    # Estas propriedades leem variacoes.all(): use prefetch_related("variacoes") nas listas.
    @property
    def cores(self):
        return sorted({v.cor for v in self.variacoes.all()})

    @property
    def tamanhos(self):
        usados = {v.tamanho for v in self.variacoes.all()}
        return [t.label for t in Variacao.Tamanho if t in usados]

    @property
    def estoque_total(self):
        return sum(v.estoque for v in self.variacoes.all())

    @property
    def variacoes_baixas(self):
        return sum(v.estoque <= ESTOQUE_BAIXO for v in self.variacoes.all())


class Variacao(models.Model):
    class Tamanho(models.TextChoices):
        PP = "PP", "PP"
        P = "P", "P"
        M = "M", "M"
        G = "G", "G"
        GG = "GG", "GG"
        T38 = "38", "38"
        T40 = "40", "40"
        T42 = "42", "42"
        T44 = "44", "44"
        UNICO = "U", "Único"

    produto = models.ForeignKey(Produto, on_delete=models.CASCADE, related_name="variacoes")
    tamanho = models.CharField(max_length=2, choices=Tamanho)
    cor = models.CharField(max_length=30)
    estoque = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "variação"
        verbose_name_plural = "variações"
        ordering = ["produto", "cor", "id"]
        constraints = [
            # Lower: "Preto" e "preto" contam como a mesma cor.
            models.UniqueConstraint(
                "produto",
                "tamanho",
                Lower("cor"),
                name="variacao_unica",
                violation_error_message="Este produto já tem essa combinação de tamanho e cor.",
            )
        ]

    def __str__(self):
        return f"{self.produto} - {self.cor} / {self.get_tamanho_display()}"


class Cliente(models.Model):
    nome = models.CharField(max_length=120)
    email = models.EmailField("e-mail", unique=True)
    telefone = models.CharField(max_length=20, blank=True)
    criado_em = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Pedido(models.Model):
    class Status(models.TextChoices):
        PENDENTE = "pendente", "Pendente"
        PAGO = "pago", "Pago"
        ENVIADO = "enviado", "Enviado"
        ENTREGUE = "entregue", "Entregue"
        CANCELADO = "cancelado", "Cancelado"

    # Para onde cada status pode ir. Entregue e cancelado são finais.
    TRANSICOES = {
        Status.PENDENTE: [Status.PAGO, Status.CANCELADO],
        Status.PAGO: [Status.ENVIADO, Status.CANCELADO],
        Status.ENVIADO: [Status.ENTREGUE],
        Status.ENTREGUE: [],
        Status.CANCELADO: [],
    }
    # Só estes status contam como venda nos totais.
    STATUS_DE_VENDA = [Status.PAGO, Status.ENVIADO, Status.ENTREGUE]

    # PROTECT: o banco recusa apagar um cliente que tem pedidos.
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name="pedidos")
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDENTE)
    criado_em = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["-criado_em"]

    def __str__(self):
        return f"Pedido #{self.pk}"

    @property
    def total(self):
        return sum(item.subtotal for item in self.itens.all())

    @property
    def proximos_status(self):
        return self.TRANSICOES[self.status]

    @transaction.atomic
    def adicionar_item(self, variacao, quantidade):
        """Registra a venda de um item e baixa o estoque."""
        if quantidade < 1:
            raise ValidationError("A quantidade deve ser pelo menos 1.")
        # Verifica e baixa em um só UPDATE: duas vendas simultâneas não levam a mesma peça.
        baixou = Variacao.objects.filter(pk=variacao.pk, estoque__gte=quantidade).update(
            estoque=F("estoque") - quantidade
        )
        if not baixou:
            raise ValidationError(f"Estoque insuficiente de {variacao}.")
        return self.itens.create(variacao=variacao, quantidade=quantidade)

    @transaction.atomic
    def mudar_status(self, novo):
        """Avança o pedido. Ao cancelar, devolve os itens ao estoque."""
        # O bloqueio impede que dois cancelamentos simultâneos devolvam o estoque em dobro.
        atual = Pedido.objects.select_for_update().get(pk=self.pk)
        if novo not in atual.proximos_status:
            raise ValidationError(
                f"Um pedido {atual.get_status_display().lower()} não aceita essa mudança."
            )
        if novo == self.Status.CANCELADO:
            for item in atual.itens.order_by("variacao_id"):
                Variacao.objects.filter(pk=item.variacao_id).update(
                    estoque=F("estoque") + item.quantidade
                )
        self.status = novo
        self.save(update_fields=["status"])


class ItemPedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="itens")
    variacao = models.ForeignKey(
        Variacao, on_delete=models.PROTECT, related_name="itens", verbose_name="variação"
    )
    quantidade = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    preco_unitario = models.DecimalField(
        "preço na venda", max_digits=10, decimal_places=2, editable=False
    )

    class Meta:
        verbose_name = "item do pedido"
        verbose_name_plural = "itens do pedido"

    def __str__(self):
        return f"{self.quantidade}x {self.variacao}"

    def save(self, *args, **kwargs):
        # Só copia o preço quando ainda não há um: salvar de novo não altera a venda.
        if self.preco_unitario is None:
            self.preco_unitario = self.variacao.produto.preco
        super().save(*args, **kwargs)

    @property
    def subtotal(self):
        return self.quantidade * self.preco_unitario


class TentativaLogin(models.Model):
    """Registra logins falhos para travar força bruta por usuário e IP, mesmo sem o Nginx."""

    MAXIMO = 5
    JANELA = timedelta(minutes=15)

    usuario = models.CharField(max_length=150)
    ip = models.GenericIPAddressField()
    criado_em = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        indexes = [models.Index(fields=["usuario", "ip", "criado_em"])]

    @classmethod
    def bloqueado(cls, usuario, ip):
        desde = timezone.now() - cls.JANELA
        recentes = cls.objects.filter(usuario=usuario, ip=ip, criado_em__gte=desde)
        return recentes.count() >= cls.MAXIMO

    @classmethod
    def registrar(cls, usuario, ip):
        cls.objects.create(usuario=usuario, ip=ip)

    @classmethod
    def limpar(cls, usuario, ip):
        # shortcut: não apaga tentativas antigas de outras contas; um comando periódico resolveria.
        cls.objects.filter(usuario=usuario, ip=ip).delete()
