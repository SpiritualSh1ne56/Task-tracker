from django.shortcuts import render
from rest_framework import status

def page_not_found_handler(request, exception=None):
    return render(request, "pages/error_page.html", status=status.HTTP_404_NOT_FOUND)