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
from django.urls import path

from main import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.index, name='index'),
    path('team/', views.team, name='team'),
    path('teams/', views.teams, name='teams'),
    path('create_task/', views.create_task, name='create_task'),
    path('tasks/', views.tasks, name='tasks'),
    path('profile/', views.profile, name='profile'),
    path('', views.main_page, name='index'),
    path('tasks_page/', views.task_page, name='tasks'),
    path('authorization_page/', views.authorization_page, name ='authorization'),
    path('authorization_page2/', views.authorization2_page, name ='authorization2'),
    path('profile_page/', views.profile_page, name='profile'),
    path('teams_page/', views.teams_page, name='teams'),
    path('minigame_page/', views.minigame_page, name='minigame'),
    path('rating_page/', views.rating_page, name='rating'),
    path('settings_page/', views.settings_page, name='settings'),
]
