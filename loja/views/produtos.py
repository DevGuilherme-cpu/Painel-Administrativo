from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Exists, OuterRef, ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from ..forms import FiltroProdutos, ProdutoForm, VariacoesFormSet
from ..models import ESTOQUE_BAIXO, ItemPedido, Produto, Variacao


def lista(request):
    produtos = Produto.objects.prefetch_related("variacoes")
    filtro = FiltroProdutos(request.GET)
    if filtro.is_valid():
        dados = filtro.cleaned_data
        if dados["q"]:
            produtos = produtos.filter(nome__icontains=dados["q"])
        if dados["categoria"]:
            produtos = produtos.filter(categoria=dados["categoria"])

        # Tamanho, cor e estoque precisam valer para a mesma variação.
        da_variacao = {}
        if dados["tamanho"]:
            da_variacao["tamanho"] = dados["tamanho"]
        if dados["cor"]:
            da_variacao["cor__iexact"] = dados["cor"]
        if dados["estoque_baixo"]:
            da_variacao["estoque__lte"] = ESTOQUE_BAIXO
        if da_variacao:
            produtos = produtos.filter(
                Exists(Variacao.objects.filter(produto=OuterRef("pk"), **da_variacao))
            )

    pagina = Paginator(produtos, 10).get_page(request.GET.get("pagina"))
    return render(request, "produtos/lista.html", {"pagina": pagina, "filtro": filtro})


def formulario(request, pk=None):
    """Cadastra (sem pk) ou edita um produto junto com suas variações."""
    produto = get_object_or_404(Produto, pk=pk) if pk else Produto()
    form = ProdutoForm(request.POST or None, instance=produto)
    variacoes = VariacoesFormSet(request.POST or None, instance=produto)

    if request.method == "POST" and all([form.is_valid(), variacoes.is_valid()]):
        with transaction.atomic():
            form.save()
            variacoes.save()
        messages.success(request, f"{produto} foi salvo.")
        return redirect("produtos")

    contexto = {"form": form, "variacoes": variacoes, "editando": pk is not None}
    return render(request, "produtos/formulario.html", contexto)


def excluir(request, pk):
    produto = get_object_or_404(Produto, pk=pk)
    if request.method == "POST":
        try:
            produto.delete()
        except ProtectedError:
            messages.error(request, f"{produto} já foi vendido e não pode ser excluído.")
        else:
            messages.success(request, f"{produto} foi excluído.")
        return redirect("produtos")

    vendido = ItemPedido.objects.filter(variacao__produto=produto).exists()
    return render(request, "produtos/excluir.html", {"produto": produto, "vendido": vendido})
