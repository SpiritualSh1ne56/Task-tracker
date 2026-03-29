from django.conf import settings
from django.contrib.auth import login

from .default_account import ensure_default_account


class DefaultAccountMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (
            getattr(settings, "AUTO_LOGIN_DEFAULT_ACCOUNT", True)
            and not request.user.is_authenticated
            and not request.path.startswith("/accounts/")
            and not request.path.startswith("/admin/")
        ):
            user = ensure_default_account()
            if user is not None and user.is_active:
                login(request, user, backend="django.contrib.auth.backends.ModelBackend")

        return self.get_response(request)
