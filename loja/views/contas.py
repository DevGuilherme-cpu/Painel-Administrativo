from django.contrib import messages
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render

from ..forms import EntrarForm, NovoMembroForm
from ..models import TentativaLogin


class EntrarView(LoginView):
    template_name = "contas/entrar.html"
    authentication_form = EntrarForm
    redirect_authenticated_user = True

    def _chave(self):
        usuario = self.request.POST.get("username", "")[:150]
        return usuario, self.request.META.get("REMOTE_ADDR") or "0.0.0.0"

    def post(self, request, *args, **kwargs):
        if TentativaLogin.bloqueado(*self._chave()):
            form = self.get_form()
            form.add_error(None, "Muitas tentativas de login. Espere alguns minutos e tente de novo.")
            return self.render_to_response(self.get_context_data(form=form), status=429)
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        TentativaLogin.limpar(*self._chave())
        return super().form_valid(form)

    def form_invalid(self, form):
        TentativaLogin.registrar(*self._chave())
        return super().form_invalid(form)


def novo_membro(request):
    form = NovoMembroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        membro = form.save()
        messages.success(request, f"Conta de {membro.get_username()} criada. Já pode entrar no painel.")
        return redirect("membro_novo")
    return render(request, "contas/membro.html", {"form": form})
