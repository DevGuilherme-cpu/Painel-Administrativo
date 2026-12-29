from datetime import timedelta

from django.db.models import F, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import render
from django.utils import timezone

from ..models import ESTOQUE_BAIXO, ItemPedido, Pedido, Produto, Variacao

DIAS = 30


def visao_geral(request):
    hoje = timezone.localdate()
    inicio = hoje - timedelta(days=DIAS - 1)

    # Uma linha por dia que teve venda: {data: total}
    por_dia = dict(
        ItemPedido.objects.filter(
            pedido__status__in=Pedido.STATUS_DE_VENDA, pedido__criado_em__date__gte=inicio
        )
        .annotate(dia=TruncDate("pedido__criado_em"))
        .values_list("dia")
        .annotate(total=Sum(F("quantidade") * F("preco_unitario")))
    )
    # Dias sem venda entram com zero; senão o gráfico os esconderia.
    dias = [inicio + timedelta(days=n) for n in range(DIAS)]
    serie = [{"dia": dia, "total": por_dia.get(dia, 0)} for dia in dias]

    contexto = {
        "dias": DIAS,
        "vendas": sum(por_dia.values()),
        "total_pedidos": Pedido.objects.filter(criado_em__date__gte=inicio).count(),
        "total_produtos": Produto.objects.count(),
        "estoque_baixo": Variacao.objects.filter(estoque__lte=ESTOQUE_BAIXO).count(),
        "serie": serie,
        "grafico": [{"dia": f"{p['dia']:%d/%m}", "total": float(p["total"])} for p in serie],
        "ultimos_pedidos": Pedido.objects.select_related("cliente").prefetch_related("itens")[:6],
    }
    return render(request, "painel/visao_geral.html", contexto)
