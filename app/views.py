from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render
from django.utils import timezone
from .models import TeamMember, UserStats, Task
def leaders_page(request: WSGIRequest):
    context={}
    return render(request, 'leaderboard.html', context)

def main_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/main_page.html", context)


def task_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/task_page.html", context)


def profile_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/profile_page.html", context)


def teams_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/teams_page.html", context)


def minigame_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/minigame_page.html", context)


def rating_page(request: WSGIRequest):
    team_members = TeamMember.objects.select_related('user', 'team', 'user__profile').prefetch_related('stats').all()

    users_data = []

    for member in team_members:
        stats = UserStats.objects.filter(user=member).first()

        completed_today = Task.objects.filter(
            assignee=member,
            status=Task.Status.DONE,
            completed_at__date=timezone.now().date()
        ).count()

        users_data.append({
            'name': member.user.profile.display_name or member.user.username,
            'team_name': member.team.name,
            'level': stats.level if stats else 1,
            'xp': stats.xp if stats else 0,
            'completed_tasks': stats.completed_tasks if stats else 0,
            'current_streak': stats.current_streak if stats else 0,
            'completed_today': completed_today,
            'avatar': member.user.profile.avatar.url if member.user.profile.avatar else None,
            'user_id': member.user.id,
        })

    users_data.sort(key=lambda x: (-x['xp'], -x['level']))

    for idx, user in enumerate(users_data, 1):
        user['place'] = idx

    teams_rating = []
    teams_data = {}

    for user in users_data:
        team_name = user['team_name']
        if team_name not in teams_data:
            teams_data[team_name] = {
                'name': team_name,
                'total_xp': 0,
                'total_tasks': 0,
                'members_count': 0,
                'avg_xp': 0,
            }
        teams_data[team_name]['total_xp'] += user['xp']
        teams_data[team_name]['total_tasks'] += user['completed_tasks']
        teams_data[team_name]['members_count'] += 1

    for team in teams_data.values():
        team['avg_xp'] = team['total_xp'] // team['members_count'] if team['members_count'] > 0 else 0

    teams_rating = sorted(teams_data.values(), key=lambda x: (-x['total_xp'], -x['avg_xp']))

    for idx, team in enumerate(teams_rating, 1):
        team['place'] = idx

    context = {
        'pagename': "Таблица лидеров",
        'users': users_data[:20],
        'teams_rating': teams_rating,
        'user_count': len(users_data),
        'team_count': len(teams_rating),
    }

    return render(request, "pages/rating_page.html", context)


def settings_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/settings_page.html", context)
