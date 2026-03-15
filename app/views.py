from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render


# Create your views here.

def tasks_page(request: WSGIRequest):
    context = {}
    return render(request, "tasks_page.html", context)
