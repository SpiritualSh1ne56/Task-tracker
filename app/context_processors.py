from .models import UserStyle


def theme_processor(request):
    if request.user.is_authenticated:
        active = UserStyle.get_active_style(request.user, "theme")
        return {
            "active_theme": active,
            "is_dark_theme": bool(active and active.style.title == "Тёмная тема"),
        }
    return {}
