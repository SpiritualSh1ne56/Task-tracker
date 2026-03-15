from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render


# Create your views here.

def main_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/main_page.html", context)
