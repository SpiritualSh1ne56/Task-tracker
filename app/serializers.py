from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Profile, UserStats, ShopItem, UserStyle

User = get_user_model()


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ['bio', 'avatar', 'timezone', 'github', 'display_name', 'coins']
        read_only_fields = []


class UserSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(required=False)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'profile']


class UserStatsSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserStats
        fields = ['xp', 'level', 'completed_tasks', 'current_streak', 'longest_streak', 'last_activity']


class ShopItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShopItem
        fields = ['id', 'title', 'description', 'type', 'price', 'image']


class UserStyleSerializer(serializers.ModelSerializer):
    style = ShopItemSerializer(read_only=True)
    
    class Meta:
        model = UserStyle
        fields = ['id', 'style', 'is_active', 'purchased_at']