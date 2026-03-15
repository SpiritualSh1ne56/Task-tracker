from django.contrib import admin
from django.urls import path

from app import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('create_task/', views.create_task),
    path('', views.index, name='index'),
]
