from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ..forms import FiltroPedidos
from ..models import Pedido


def lista(request):
    pedidos = Pedido.objects.select_related("cliente").prefetch_related("itens")
    filtro = FiltroPedidos(request.GET)
    if filtro.is_valid():
        q, status = filtro.cleaned_data["q"], filtro.cleaned_data["status"]
        if q:
            busca = Q(cliente__nome__icontains=q)
            numero = q.removeprefix("#")
            if numero.isdecimal():
                busca |= Q(pk=numero)
            pedidos = pedidos.filter(busca)
        if status:
            pedidos = pedidos.filter(status=status)

    pagina = Paginator(pedidos, 15).get_page(request.GET.get("pagina"))
    return render(request, "pedidos/lista.html", {"pagina": pagina, "filtro": filtro})


def detalhe(request, pk):
    pedido = get_object_or_404(
        Pedido.objects.select_related("cliente").prefetch_related("itens__variacao__produto"), pk=pk
    )
    return render(request, "pedidos/detalhe.html", {"pedido": pedido})


@require_POST
def mudar_status(request, pk):
    pedido = get_object_or_404(Pedido, pk=pk)
    try:
        pedido.mudar_status(request.POST.get("status"))
    except ValidationError as erro:
        messages.error(request, erro.message)
    else:
        messages.success(request, f"{pedido} agora está como {pedido.get_status_display()}.")
    return redirect("pedido", pk=pk)
