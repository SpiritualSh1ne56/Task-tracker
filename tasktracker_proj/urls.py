"""
URL configuration for tasktracker_proj project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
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