from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db import transaction

from .models import ShopItem, UserStyle, UserStats


def index(request: WSGIRequest):
    context = {}
    return render(request, "index.html", context)


@login_required
def shop(request: WSGIRequest):
    items_by_type = {}
    item_types = ShopItem.ItemType.choices
    
    for item_type in item_types:
        items = ShopItem.objects.filter(type=item_type[0], is_active=True)
        items_by_type[item_type] = items
    
    user_styles = UserStyle.objects.filter(user=request.user).select_related('style')
    owned_styles = {us.style_id: us for us in user_styles}
    active_styles = {us.style.type: us for us in user_styles if us.is_active}
    
    user_stats = None
    if hasattr(request.user, 'team_memberships'):
        memberships = request.user.team_memberships.first()
        if memberships:
            user_stats = UserStats.objects.filter(user=memberships).first()
    
    context = {
        'items_by_type': items_by_type,
        'owned_styles': owned_styles,
        'active_styles': active_styles,
        'user_xp': user_stats.xp if user_stats else 0,
    }
    return render(request, 'shop.html', context)


@login_required
def buy_item(request: WSGIRequest, item_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid method'}, status=405)
    
    item = get_object_or_404(ShopItem, id=item_id, is_active=True)
    
    if UserStyle.user_has_style(request.user, item):
        return JsonResponse({'error': 'У вас уже есть этот предмет'}, status=400)
    
    memberships = request.user.team_memberships.first()
    if not memberships:
        return JsonResponse({'error': 'Вы не состоите в команде'}, status=400)
    
    user_stats = UserStats.objects.filter(user=memberships).first()
    if not user_stats:
        return JsonResponse({'error': 'У вас нет статистики'}, status=400)
    
    if user_stats.xp < item.price:
        return JsonResponse({'error': 'Недостаточно XP'}, status=400)
    
    with transaction.atomic():
        user_stats.xp -= item.price
        user_stats.save()
        UserStyle.objects.create(user=request.user, style=item, is_active=False)
    
    return JsonResponse({'success': True, 'new_xp': user_stats.xp})


@login_required
def activate_style(request: WSGIRequest, style_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid method'}, status=405)
    
    user_style = get_object_or_404(UserStyle, id=style_id, user=request.user)
    user_style.activate()
    
    return JsonResponse({'success': True})
