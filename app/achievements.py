from datetime import timedelta

from django.db import IntegrityError
from django.db.models import Q
from django.utils import timezone

from .models import Achievement, Notification, Project, Task, TeamMember, UserAchievement, UserStats, calculate_level


DEFAULT_ACHIEVEMENTS = (
    {
        "code": "team_member",
        "name": "Team Member",
        "description": "Joined a team workspace.",
        "category": Achievement.Category.TEAM,
        "icon": "🤝",
        "xp_reward": 10,
        "requirement": 1,
    },
    {
        "code": "project_starter",
        "name": "Project Starter",
        "description": "Created or led your first project.",
        "category": Achievement.Category.TEAM,
        "icon": "🚀",
        "xp_reward": 15,
        "requirement": 1,
    },
    {
        "code": "task_author",
        "name": "Task Author",
        "description": "Created your first task.",
        "category": Achievement.Category.TASK,
        "icon": "✍️",
        "xp_reward": 10,
        "requirement": 1,
    },
    {
        "code": "first_task",
        "name": "First Task",
        "description": "Completed your first assigned task.",
        "category": Achievement.Category.TASK,
        "icon": "🎯",
        "xp_reward": 20,
        "requirement": 1,
    },
    {
        "code": "five_tasks",
        "name": "Task Hunter",
        "description": "Completed 5 assigned tasks.",
        "category": Achievement.Category.TASK,
        "icon": "🏹",
        "xp_reward": 30,
        "requirement": 5,
    },
    {
        "code": "ten_tasks",
        "name": "Task Machine",
        "description": "Completed 10 assigned tasks.",
        "category": Achievement.Category.TASK,
        "icon": "⚙️",
        "xp_reward": 50,
        "requirement": 10,
    },
    {
        "code": "twenty_five_tasks",
        "name": "Finisher",
        "description": "Completed 25 assigned tasks.",
        "category": Achievement.Category.TASK,
        "icon": "🏁",
        "xp_reward": 100,
        "requirement": 25,
    },
    {
        "code": "urgent_done",
        "name": "Firefighter",
        "description": "Completed a high-priority task.",
        "category": Achievement.Category.TASK,
        "icon": "🔥",
        "xp_reward": 25,
        "requirement": 1,
    },
    {
        "code": "daily_three",
        "name": "Sprint Day",
        "description": "Completed 3 tasks in one day.",
        "category": Achievement.Category.SPECIAL,
        "icon": "⚡",
        "xp_reward": 35,
        "requirement": 3,
    },
    {
        "code": "streak_three",
        "name": "On Fire",
        "description": "Completed tasks on 3 days in a row.",
        "category": Achievement.Category.STREAK,
        "icon": "🔥",
        "xp_reward": 40,
        "requirement": 3,
    },
    {
        "code": "streak_seven",
        "name": "Consistency",
        "description": "Completed tasks on 7 days in a row.",
        "category": Achievement.Category.STREAK,
        "icon": "📅",
        "xp_reward": 80,
        "requirement": 7,
    },
)


def ensure_default_achievements():
    for definition in DEFAULT_ACHIEVEMENTS:
        achievement = (
            Achievement.objects.filter(code=definition["code"]).first()
            or Achievement.objects.filter(name=definition["name"]).first()
        )
        if achievement is None:
            Achievement.objects.create(**definition)
        else:
            for field, value in definition.items():
                setattr(achievement, field, value)
            achievement.save(update_fields=list(definition.keys()))


def update_completion_streak(stats, completed_at=None):
    completed_at = completed_at or timezone.now()
    if timezone.is_naive(completed_at):
        completed_at = timezone.make_aware(completed_at, timezone.get_current_timezone())
    completed_date = timezone.localtime(completed_at).date()
    previous_activity = stats.last_activity
    if previous_activity and timezone.is_naive(previous_activity):
        previous_activity = timezone.make_aware(previous_activity, timezone.get_current_timezone())
    previous_date = timezone.localtime(previous_activity).date() if previous_activity else None

    if previous_date == completed_date:
        return

    if previous_date == completed_date - timedelta(days=1):
        stats.current_streak += 1
    else:
        stats.current_streak = 1

    stats.longest_streak = max(stats.longest_streak, stats.current_streak)


def check_member_achievements(member):
    ensure_default_achievements()

    stats, _ = UserStats.objects.get_or_create(user=member)
    completed_tasks = Task.objects.filter(assignee=member, status=Task.Status.DONE)
    completed_count = completed_tasks.count()
    now = timezone.now()
    today = now.date() if timezone.is_naive(now) else timezone.localtime(now).date()

    progress = {
        "team_member": 1,
        "project_starter": Project.objects.filter(teamlead=member).count(),
        "task_author": Task.objects.filter(author=member).count(),
        "first_task": completed_count,
        "five_tasks": completed_count,
        "ten_tasks": completed_count,
        "twenty_five_tasks": completed_count,
        "urgent_done": completed_tasks.filter(
            priority__in=[Task.Priority.HIGH, Task.Priority.URGENT, Task.Priority.IMPORTANT]
        ).count(),
        "daily_three": completed_tasks.filter(completed_at__date=today).count(),
        "streak_three": stats.longest_streak,
        "streak_seven": stats.longest_streak,
    }

    earned_codes = set(
        UserAchievement.objects.filter(user=member).values_list("achievement__code", flat=True)
    )
    achievements = {
        achievement.code: achievement
        for achievement in Achievement.objects.filter(
            Q(team__isnull=True) | Q(team=member.team),
            code__in=progress.keys(),
        )
    }

    newly_earned = []
    for code, value in progress.items():
        achievement = achievements.get(code)
        if achievement is None or code in earned_codes or value < achievement.requirement:
            continue

        try:
            user_achievement, created = UserAchievement.objects.get_or_create(
                user=member,
                achievement=achievement,
            )
        except IntegrityError:
            continue

        if not created:
            continue

        newly_earned.append(user_achievement)
        if achievement.xp_reward:
            stats.xp += achievement.xp_reward
            stats.level = calculate_level(stats.xp, stats.level)
        Notification.objects.create(
            user=member.user,
            type=Notification.Type.ACHIEVEMENT,
            title=f"Achievement unlocked: {achievement.name}",
            message=achievement.description,
            link="/account/",
        )

    if newly_earned and any(item.achievement.xp_reward for item in newly_earned):
        stats.save(update_fields=["xp", "level"])

    return newly_earned
