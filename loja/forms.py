from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError

from .models import Pedido, Produto, Variacao


class EntrarForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise ValidationError("Esta conta não faz parte da equipe.", code="fora_da_equipe")


class NovoMembroForm(UserCreationForm):
    """Cria uma conta já como membro da equipe. Só a equipe acessa esta página."""

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username",)

    def save(self, commit=True):
        membro = super().save(commit=False)
        membro.is_staff = True
        if commit:
            membro.save()
        return membro


class ProdutoForm(forms.ModelForm):
    class Meta:
        model = Produto
        fields = ["nome", "categoria", "preco"]
        labels = {"preco": "Preço (R$)"}


class VariacoesBaseFormSet(forms.BaseInlineFormSet):
    default_error_messages = {"too_few_forms": "Cadastre pelo menos uma variação."}

    def clean(self):
        super().clean()
        # A regra do banco só compara com o que já está salvo; aqui comparamos as linhas entre si.
        vistas = set()
        for form in self.forms:
            dados = getattr(form, "cleaned_data", {})
            if dados.get("DELETE"):
                if form.instance.pk and form.instance.itens.exists():
                    raise ValidationError(
                        f"{form.instance} já foi vendida e não pode ser removida. "
                        "Deixe o estoque em 0 para parar de vender."
                    )
            elif dados.get("cor") and dados.get("tamanho"):
                chave = (dados["tamanho"], dados["cor"].lower())
                if chave in vistas:
                    raise ValidationError("Há variações repetidas com o mesmo tamanho e cor.")
                vistas.add(chave)


# shortcut: salvar grava o estoque digitado por cima do atual; se houver vendas durante a
# edição, trocar por um lançamento de entrada/saída.
VariacoesFormSet = forms.inlineformset_factory(
    Produto,
    Variacao,
    formset=VariacoesBaseFormSet,
    fields=["tamanho", "cor", "estoque"],
    extra=0,
    min_num=1,
    validate_min=True,
)


def opcoes_de_cor():
    cores = Variacao.objects.order_by("cor").values_list("cor", flat=True).distinct()
    return [("", "Todas"), *((cor, cor) for cor in cores)]


class FiltroProdutos(forms.Form):
    q = forms.CharField(label="Buscar por nome", required=False, widget=forms.SearchInput)
    categoria = forms.ChoiceField(
        required=False, choices=[("", "Todas"), *Produto.Categoria.choices]
    )
    tamanho = forms.ChoiceField(required=False, choices=[("", "Todos"), *Variacao.Tamanho.choices])
    cor = forms.ChoiceField(required=False, choices=opcoes_de_cor)
    estoque_baixo = forms.BooleanField(label="Só estoque baixo", required=False)


class FiltroPedidos(forms.Form):
    q = forms.CharField(
        label="Buscar por número ou cliente", required=False, widget=forms.SearchInput
    )
    status = forms.ChoiceField(required=False, choices=[("", "Todos"), *Pedido.Status.choices])


class FiltroClientes(forms.Form):
    q = forms.CharField(
        label="Buscar por nome ou e-mail", required=False, widget=forms.SearchInput
    )
