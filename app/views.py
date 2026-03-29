from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from .models import Profile
from .forms import UserEditForm, ProfileEditForm

User = get_user_model()


def main_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/main_page.html", context)


def task_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/task_page.html", context)


def profile_page(request: WSGIRequest):
    if request.user.is_authenticated:
        profile, created = Profile.objects.get_or_create(user=request.user)
    else:
        profile = None
    
    test_user = User.objects.first() if not request.user.is_authenticated else request.user
    if not profile:
        profile = Profile.objects.filter(user=test_user).first()
    
    context = {
        'profile': profile,
        'user': test_user,
    }
    return render(request, "pages/profile_page.html", context)


def teams_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/teams_page.html", context)


def minigame_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/minigame_page.html", context)


def rating_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/rating_page.html", context)


def settings_page(request: WSGIRequest):
    user = request.user if request.user.is_authenticated else User.objects.first()
    
    if not user:
        user = User.objects.create_user(username='testuser', email='test@test.com', password='testpass123')
    
    profile, created = Profile.objects.get_or_create(user=user)
    
    if request.method == 'POST':
        user_form = UserEditForm(request.POST, instance=user)
        profile_form = ProfileEditForm(request.POST, request.FILES, instance=profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Профиль успешно обновлён!')
            return redirect('settings')
    else:
        user_form = UserEditForm(instance=user)
        profile_form = ProfileEditForm(instance=profile)
    
    context = {
        'user_form': user_form,
        'profile_form': profile_form,
        'user': user,
        'profile': profile,
    }
    return render(request, "pages/settings_page.html", context)
