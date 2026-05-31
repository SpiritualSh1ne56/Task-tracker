"""Root URL configuration for the TaskTracker Django project."""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static
from app import views as app_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('account/', app_views.account, name='account'),
    path('account/edit/', app_views.edit_profile, name='edit_account'),
    path("accounts/register/", app_views.register, name="register"),
    path("accounts/logout/", app_views.logout, name='logout'),
    path("accounts/", include("django.contrib.auth.urls")),
    path("i18n/", include("django.conf.urls.i18n")),
    path("api/", include("api.urls")),
    path("llm-test/", TemplateView.as_view(template_name="llm/llm_test.html"), name="llm-test"),
    path("", include("app.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

'''from develop
path('', app_views.index, name='index'),
path('team/', app_views.team, name='team'),
path('teams/', app_views.teams, name='teams'),
path('create_task/', app_views.create_task, name='create_task'),
path('tasks/', app_views.tasks, name='tasks'),
path('tasks_page/', app_views.tasks_page, name='tasks_page'),
'''