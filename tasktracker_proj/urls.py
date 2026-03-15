from django.contrib import admin
from django.urls import path

from main import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('create_task/', views.create_task),
    path('', views.index, name='index'),
]
