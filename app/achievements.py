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
        "code": "team_trio",
        "name": "Team Trio",
        "description": "Be part of a team with at least 3 members.",
        "category": Achievement.Category.TEAM,
        "icon": "👥",
        "xp_reward": 20,
        "requirement": 3,
    },
    {
        "code": "team_circle",
        "name": "Team Circle",
        "description": "Be part of a team with at least 5 members.",
        "category": Achievement.Category.TEAM,
        "icon": "🌐",
        "xp_reward": 35,
        "requirement": 5,
    },
    {
        "code": "team_network",
        "name": "Team Network",
        "description": "Be part of a team with at least 10 members.",
        "category": Achievement.Category.TEAM,
        "icon": "🕸️",
        "xp_reward": 75,
        "requirement": 10,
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
        "code": "project_captain",
        "name": "Project Captain",
        "description": "Led 3 projects.",
        "category": Achievement.Category.TEAM,
        "icon": "🧭",
        "xp_reward": 40,
        "requirement": 3,
    },
    {
        "code": "project_portfolio",
        "name": "Project Portfolio",
        "description": "Led 5 projects.",
        "category": Achievement.Category.TEAM,
        "icon": "📁",
        "xp_reward": 70,
        "requirement": 5,
    },
    {
        "code": "project_madness",
        "name": "Project Madness",
        "description": "Led 10 projects.",
        "category": Achievement.Category.TEAM,
        "icon": "🏢",
        "xp_reward": 150,
        "requirement": 10,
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
        "code": "task_planner",
        "name": "Task Planner",
        "description": "Created 5 tasks.",
        "category": Achievement.Category.TASK,
        "icon": "📝",
        "xp_reward": 25,
        "requirement": 5,
    },
    {
        "code": "task_architect",
        "name": "Task Architect",
        "description": "Created 20 tasks.",
        "category": Achievement.Category.TASK,
        "icon": "🏗️",
        "xp_reward": 80,
        "requirement": 20,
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
        "code": "marathoner",
        "name": "Marathoner",
        "description": "Completed 50 assigned tasks.",
        "category": Achievement.Category.TASK,
        "icon": "🥇",
        "xp_reward": 160,
        "requirement": 50,
    },
    {
        "code": "century_club",
        "name": "Century Club",
        "description": "Completed 100 assigned tasks.",
        "category": Achievement.Category.TASK,
        "icon": "💯",
        "xp_reward": 300,
        "requirement": 100,
    },
    {
        "code": "self_starter",
        "name": "Self Starter",
        "description": "Completed a task you created yourself.",
        "category": Achievement.Category.TASK,
        "icon": "🔁",
        "xp_reward": 20,
        "requirement": 1,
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
        "code": "priority_pro",
        "name": "Priority Pro",
        "description": "Completed 5 high-priority tasks.",
        "category": Achievement.Category.TASK,
        "icon": "🚨",
        "xp_reward": 60,
        "requirement": 5,
    },
    {
        "code": "pressure_master",
        "name": "Pressure Master",
        "description": "Completed 10 high-priority tasks.",
        "category": Achievement.Category.TASK,
        "icon": "🛡️",
        "xp_reward": 110,
        "requirement": 10,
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
        "code": "daily_five",
        "name": "Big Sprint",
        "description": "Completed 5 tasks in one day.",
        "category": Achievement.Category.SPECIAL,
        "icon": "✨",
        "xp_reward": 75,
        "requirement": 5,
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
    {
        "code": "streak_fourteen",
        "name": "Two Week Rhythm",
        "description": "Completed tasks on 14 days in a row.",
        "category": Achievement.Category.STREAK,
        "icon": "🗓️",
        "xp_reward": 140,
        "requirement": 14,
    },
    {
        "code": "streak_thirty",
        "name": "Monthly Momentum",
        "description": "Completed tasks on 30 days in a row.",
        "category": Achievement.Category.STREAK,
        "icon": "🌙",
        "xp_reward": 300,
        "requirement": 30,
    },
    {
        "code": "xp_rookie",
        "name": "XP Rookie",
        "description": "Earned 100 XP.",
        "category": Achievement.Category.SPECIAL,
        "icon": "⭐",
        "xp_reward": 25,
        "requirement": 100,
    },
    {
        "code": "xp_pro",
        "name": "XP Pro",
        "description": "Earned 500 XP.",
        "category": Achievement.Category.SPECIAL,
        "icon": "🌟",
        "xp_reward": 100,
        "requirement": 500,
    },
    {
        "code": "xp_master",
        "name": "XP Master",
        "description": "Earned 1000 XP.",
        "category": Achievement.Category.SPECIAL,
        "icon": "👑",
        "xp_reward": 200,
        "requirement": 1000,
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
    authored_count = Task.objects.filter(author=member).count()
    led_project_count = Project.objects.filter(teamlead=member).count()
    now = timezone.now()
    today = now.date() if timezone.is_naive(now) else timezone.localtime(now).date()
    high_priority_count = completed_tasks.filter(
        priority__in=[Task.Priority.HIGH, Task.Priority.URGENT, Task.Priority.IMPORTANT]
    ).count()
    today_completed_count = completed_tasks.filter(completed_at__date=today).count()

    progress = {
        "team_member": 1,
        "team_trio": member.team.members.count(),
        "team_circle": member.team.members.count(),
        "team_network": member.team.members.count(),
        "project_starter": led_project_count,
        "project_captain": led_project_count,
        "project_portfolio": led_project_count,
        "project_madness": led_project_count,
        "task_author": authored_count,
        "task_planner": authored_count,
        "task_architect": authored_count,
        "first_task": completed_count,
        "five_tasks": completed_count,
        "ten_tasks": completed_count,
        "twenty_five_tasks": completed_count,
        "marathoner": completed_count,
        "century_club": completed_count,
        "self_starter": completed_tasks.filter(author=member).count(),
        "urgent_done": high_priority_count,
        "priority_pro": high_priority_count,
        "pressure_master": high_priority_count,
        "daily_three": today_completed_count,
        "daily_five": today_completed_count,
        "streak_three": stats.longest_streak,
        "streak_seven": stats.longest_streak,
        "streak_fourteen": stats.longest_streak,
        "streak_thirty": stats.longest_streak,
        "xp_rookie": stats.xp,
        "xp_pro": stats.xp,
        "xp_master": stats.xp,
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
