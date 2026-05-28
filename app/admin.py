from django.contrib import admin

from .models import Achievement, Project, Task, UserAchievement


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "team", "teamlead", "created_at")
    list_filter = ("team", "created_at")
    search_fields = ("name", "description", "team__name", "teamlead__user__username")
    ordering = ("-created_at",)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "project", "status", "priority", "due_date", "updated_at")
    list_filter = ("status", "priority", "project")
    search_fields = ("title", "description", "project__name")
    ordering = ("status", "-priority", "due_date")


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "category", "requirement", "xp_reward", "team")
    list_filter = ("category", "team")
    search_fields = ("name", "code", "description")


@admin.register(UserAchievement)
class UserAchievementAdmin(admin.ModelAdmin):
    list_display = ("user", "achievement", "earned_at")
    list_filter = ("achievement__category", "earned_at")
    search_fields = ("user__user__username", "achievement__name", "achievement__code")
