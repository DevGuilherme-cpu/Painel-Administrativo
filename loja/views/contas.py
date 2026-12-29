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
        # O PostgreSQL recusa o caractere nulo.
        usuario = self.request.POST.get("username", "").replace("\x00", "")[:150]
        # shortcut: confia no cabeçalho porque o Nginx sempre o reescreve; sem o Nginx na frente,
        # o visitante poderia inventar o IP, então use só REMOTE_ADDR.
        meta = self.request.META
        return usuario, meta.get("HTTP_X_FORWARDED_FOR") or meta["REMOTE_ADDR"]

    def post(self, request, *args, **kwargs):
        if TentativaLogin.bloqueado(*self._chave()):
            # Formulário vazio: validar o enviado conferiria a senha e revelaria se ela está certa.
            form = self.authentication_form(request)
            messages.error(request, "Muitas tentativas de login. Espere alguns minutos e tente de novo.")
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
