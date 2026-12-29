from django.contrib import admin

from .models import Cliente, ItemPedido, Pedido, Produto, Variacao


class VariacaoInline(admin.TabularInline):
    model = Variacao
    extra = 0


@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ["nome", "categoria", "preco"]
    list_filter = ["categoria"]
    search_fields = ["nome"]
    inlines = [VariacaoInline]


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ["nome", "email", "telefone"]
    search_fields = ["nome", "email"]


class ItemPedidoInline(admin.TabularInline):
    model = ItemPedido
    fields = ["variacao", "quantidade", "preco_unitario"]


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    """Somente leitura: mudar o pedido por aqui não atualizaria o estoque."""

    list_display = ["__str__", "cliente", "status", "total", "criado_em"]
    list_filter = ["status"]
    list_select_related = ["cliente"]
    inlines = [ItemPedidoInline]

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("itens")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
