from django.core.paginator import Paginator
from django.db.models import Count, F, Q, Sum
from django.shortcuts import get_object_or_404, render

from ..forms import FiltroClientes
from ..models import Cliente, Pedido


def com_totais():
    return Cliente.objects.annotate(
        total_pedidos=Count("pedidos", distinct=True),
        total_gasto=Sum(
            F("pedidos__itens__quantidade") * F("pedidos__itens__preco_unitario"),
            filter=Q(pedidos__status__in=Pedido.STATUS_DE_VENDA),
        ),
    ).order_by("nome")  # o annotate com totais descarta a ordenação do modelo


def lista(request):
    clientes = com_totais()
    filtro = FiltroClientes(request.GET)
    if filtro.is_valid() and (q := filtro.cleaned_data["q"]):
        clientes = clientes.filter(Q(nome__icontains=q) | Q(email__icontains=q))

    pagina = Paginator(clientes, 15).get_page(request.GET.get("pagina"))
    return render(request, "clientes/lista.html", {"pagina": pagina, "filtro": filtro})


def detalhe(request, pk):
    cliente = get_object_or_404(com_totais(), pk=pk)
    pedidos = cliente.pedidos.prefetch_related("itens")
    pagina = Paginator(pedidos, 15).get_page(request.GET.get("pagina"))
    return render(request, "clientes/detalhe.html", {"cliente": cliente, "pagina": pagina})
