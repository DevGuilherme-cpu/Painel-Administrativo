from django.contrib.auth.middleware import LoginRequiredMiddleware
from django.core.exceptions import PermissionDenied


class EquipeMiddleware(LoginRequiredMiddleware):
    """Toda página exige login de alguém da equipe, menos as marcadas com login_not_required."""

    def process_view(self, request, view_func, view_args, view_kwargs):
        resposta = super().process_view(request, view_func, view_args, view_kwargs)
        if resposta is None and getattr(view_func, "login_required", True):
            if not request.user.is_staff:
                raise PermissionDenied
        return resposta
