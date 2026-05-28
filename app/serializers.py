from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Profile, UserStats, ShopItem, UserStyle, Task, Tag, Project, Team, TeamMember

User = get_user_model()


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['id', 'name', 'color']


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ['id', 'name']


class TeamSerializer(serializers.ModelSerializer):
    class Meta:
        model = Team
        fields = ['id', 'name']


class TeamMemberSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = TeamMember
        fields = ['id', 'user']


class TaskSerializer(serializers.ModelSerializer):
    project = ProjectSerializer(read_only=True)
    team = TeamSerializer(read_only=True)
    assignee = TeamMemberSerializer(read_only=True)
    author = TeamMemberSerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = Task
        fields = [
            'id', 'title', 'description', 'status', 'priority',
            'project', 'team', 'assignee', 'author', 'tags',
            'due_date', 'xp_reward', 'coins_reward',
            'created_at', 'updated_at', 'completed_at', 'is_overdue'
        ]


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