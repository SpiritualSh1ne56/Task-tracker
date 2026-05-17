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
from app import views as app_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('account/', app_views.account, name='account'),
    path("accounts/register/", app_views.register, name="register"),
    path("accounts/logout/", app_views.logout, name='logout'),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("app.urls")),
    path('', app_views.main_page, name='index'),
    path('tasks_page/', app_views.task_page, name='tasks'),
    path('profile_page/', app_views.profile_page, name='profile'),
    path('teams_page/', app_views.teams_page, name='teams'),
    path('minigame_page/', app_views.minigame_page, name='minigame'),
    path('rating_page/', app_views.rating_page, name='rating'),
    path('settings_page/', app_views.settings_page, name='settings'),
    path('shop_page/', app_views.shop_page, name='shop'),
]
