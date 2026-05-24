from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db import OperationalError, ProgrammingError
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.views.decorators.http import require_POST
from types import SimpleNamespace
from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render
from django.utils import timezone
from .models import TeamMember, UserStats, Task
from django.apps import apps
from django.shortcuts import render, get_object_or_404
from django.core.handlers.wsgi import WSGIRequest
from .models import Team, TeamMember

from .forms import RegisterForm, TaskForm, ProjectForm
from .models import Profile, Task, Team, TeamMember, UserStats, Project
from django.contrib.auth import logout as auth_logout

DATABASE_ERRORS = (IntegrityError, OperationalError, ProgrammingError)

BOARD_COLUMNS = (
    {
        "status": Task.Status.TODO,
        "title": "К выполнению",
    },
    {
        "status": Task.Status.IN_PROGRESS,
        "title": "В работе",
    },
    {
        "status": Task.Status.DONE,
        "title": "Выполнено",
    },
)


def _build_profile(user):
    profile = getattr(user, "profile", None)
    if profile is not None:
        return profile

    return SimpleNamespace(
        display_name=user.get_username(),
        bio="",
        timezone="Europe/Moscow",
    )


def _get_model(model_name):
    try:
        return apps.get_model("app", model_name)
    except LookupError:
        return None


def _generate_invite_code():
    while True:
        invite_code = get_random_string(8, allowed_chars="ABCDEFGHJKLMNPQRSTUVWXYZ23456789")
        if not Team.objects.filter(invite_code=invite_code).exists():
            return invite_code


def _dashboard_context():
    return {
        "total_tasks": 0,
        "todo_tasks": 0,
        "in_progress_tasks": 0,
        "done_tasks": 0,
        "overdue_tasks": 0,
        "recent_tasks": [],
        "urgent_tasks": [],
    }


def _database_unavailable_response(request, redirect_to="app:home"):
    messages.warning(request, "Database tables are not ready yet. Run migrations and try again.")
    return redirect(redirect_to)


def _advance_target_status(current_status):
    return {
        Task.Status.TODO: Task.Status.IN_PROGRESS,
        Task.Status.IN_PROGRESS: Task.Status.DONE,
        Task.Status.REVIEW: Task.Status.DONE,
    }.get(current_status)


def _task_belongs_to_column(task, column_status):
    if column_status == Task.Status.IN_PROGRESS:
        return task.status in {Task.Status.IN_PROGRESS, Task.Status.REVIEW}
    return task.status == column_status


def _user_tasks_queryset(user):
    return Task.objects.filter(
        Q(author__user=user)
        | Q(assignee__user=user)
        | Q(team__owner=user)
    ).distinct()


def _award_task_completion(task, user):
    recipient = task.assignee
    if recipient is None and getattr(user, "is_authenticated", False):
        recipient = user.team_memberships.filter(team=task.team).first()

    if recipient is None:
        return

    stats, _ = UserStats.objects.get_or_create(user=recipient)
    stats.xp += task.xp_reward
    stats.level = stats.xp // 100 + 1
    stats.completed_tasks += 1
    stats.last_activity = timezone.now()
    stats.save(update_fields=["xp", "level", "completed_tasks", "last_activity"])

    profile, _ = Profile.objects.get_or_create(user=recipient.user)
    profile.coins += task.coins_reward
    profile.save(update_fields=["coins"])

def main(request):
    """Render the main dashboard page."""

    if not request.user.is_authenticated:
        return render(request, "app/home.html", _dashboard_context())

    if not request.user.team_memberships.exists():
        return redirect("app:team_choice")

    user_tasks = _user_tasks_queryset(request.user)
    status_counts = {
        item["status"]: item["total"]
        for item in user_tasks.values("status").annotate(total=Count("id"))
    }
    all_tasks = user_tasks
    recent_tasks = all_tasks.order_by("-updated_at")[:5]
    urgent_tasks = all_tasks.exclude(status=Task.Status.DONE).filter(
        Q(due_date__isnull=False)
    ).order_by("due_date", "-priority")[:5]

    context = {
        "total_tasks": all_tasks.count(),
        "todo_tasks": status_counts.get(Task.Status.TODO, 0),
        "in_progress_tasks": status_counts.get(Task.Status.IN_PROGRESS, 0),
        "done_tasks": status_counts.get(Task.Status.DONE, 0),
        "overdue_tasks": sum(task.is_overdue for task in all_tasks),
        "recent_tasks": recent_tasks,
        "urgent_tasks": urgent_tasks,
    }

    return render(request, "app/home.html", context)


def register(request):
    """Create a new account."""

    if request.user.is_authenticated:
        return redirect("app:home")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    user = form.save(commit=False)
                    user.email = form.cleaned_data["email"]
                    user.save()

                    Profile.objects.create(user=user, display_name=user.username)
            except DATABASE_ERRORS:
                messages.error(request, "Could not create the account right now. Please try again.")
            else:
                login(request, user)
                messages.success(request, "Account created successfully. You are now logged in.")
                return redirect("app:team_choice")
    else:
        form = RegisterForm()

    return render(request, "registration/register.html", {"form": form})


@login_required
def team_choice(request):
    """Choose to create or join a team."""

    # Check if user already has a team
    if request.user.team_memberships.exists():
        return redirect("app:home")

    return render(request, "app/team_choice.html")


@login_required
def team_create(request):
    """Create a new team."""

    if request.user.team_memberships.exists():
        messages.error(request, "You are already a member of a team.")
        return redirect("app:home")

    if request.method == "POST":
        name = request.POST.get("name")
        description = request.POST.get("description")
        if name:
            try:
                with transaction.atomic():
                    team = Team.objects.create(
                        name=name,
                        description=description or "",
                        invite_code=_generate_invite_code(),
                        owner=request.user,
                    )
                    TeamMember.objects.create(
                        user=request.user,
                        team=team,
                        role=TeamMember.Role.OWNER,
                    )
                messages.success(request, f'Team "{team.name}" created successfully.')
                return redirect("app:home")
            except DATABASE_ERRORS:
                messages.error(request, "Could not create the team right now. Please try again.")
        else:
            messages.error(request, "Team name is required.")
    return render(request, "app/team_create.html")


@login_required
def team_join(request):
    """Join an existing team using invite code."""

    if request.user.team_memberships.exists():
        messages.error(request, "You are already a member of a team.")
        return redirect("app:home")

    if request.method == "POST":
        invite_code = request.POST.get("invite_code")
        if invite_code:
            try:
                team = Team.objects.get(invite_code=invite_code)
                # Check if user is already a member
                if TeamMember.objects.filter(user=request.user, team=team).exists():
                    messages.error(request, "You are already a member of this team.")
                else:
                    TeamMember.objects.create(
                        user=request.user,
                        team=team,
                        role=TeamMember.Role.MEMBER,
                    )
                    messages.success(request, f'Successfully joined team "{team.name}".')
                    return redirect("app:home")
            except Team.DoesNotExist:
                messages.error(request, "Invalid invite code.")
            except DATABASE_ERRORS:
                messages.error(request, "Could not join the team right now. Please try again.")
        else:
            messages.error(request, "Invite code is required.")
    return render(request, "app/team_join.html")

def team_edit(request):
    """Edit team details (only for team owners)."""

    membership = request.user.team_memberships.select_related("team").first()
    if membership is None:
        messages.error(request, "Join a team to edit its details.")
        return redirect("app:team_choice")

    team = membership.team
    if membership.role != TeamMember.Role.OWNER:
        messages.error(request, "Only team owners can edit team details.")
        return redirect("app:team-page")

    if request.method == "POST":
        # support multiple actions: update team, remove member, make teamlead
        action = request.POST.get("action")
        try:
            if action == "update":
                name = request.POST.get("name")
                description = request.POST.get("description")
                if not name:
                    messages.error(request, "Team name is required.")
                else:
                    team.name = name
                    team.description = description or ""
                    team.save()
                    messages.success(request, f'Team "{team.name}" updated successfully.')
                    return redirect("app:team-page")

            elif action == "remove_member":
                member_id = request.POST.get("member_id")
                if not member_id:
                    messages.error(request, "Member id required.")
                else:
                    member = TeamMember.objects.filter(pk=member_id, team=team).first()
                    if member is None:
                        messages.error(request, "Member not found.")
                    elif member.role == TeamMember.Role.OWNER:
                        messages.error(request, "Cannot remove the team owner.")
                    else:
                        member.delete()
                        messages.success(request, f'Member "{member.user.username}" removed from the team.')
                        return redirect("app:team-edit")

            elif action == "make_teamlead":
                member_id = request.POST.get("member_id")
                if not member_id:
                    messages.error(request, "Member id required.")
                else:
                    member = TeamMember.objects.filter(pk=member_id, team=team).first()
                    if member is None:
                        messages.error(request, "Member not found.")
                    else:
                        TeamMember.objects.filter(team=team, role=TeamMember.Role.OWNER).exclude(pk=member.pk).update(role=TeamMember.Role.MEMBER)
                        member.role = TeamMember.Role.OWNER
                        member.save(update_fields=["role"])
                        messages.success(request, f'{member.user.username} promoted to team admin.')
                        return redirect("app:team-edit")
        except DATABASE_ERRORS:
            messages.error(request, "Could not update the team right now. Please try again.")

    # include current members for rendering
    members = list(team.members.select_related("user").all())
    return render(request, "app/team_edit.html", {"team": team, "members": members})

@login_required
def task_list(request):
    """Render tasks as a three-column board."""

    try:
        tasks = list(_user_tasks_queryset(request.user))
    except DATABASE_ERRORS:
        messages.warning(request, "Task table is missing. Run migrations to load tasks.")
        tasks = []

    columns = [
        {
            **column,
            "tasks": [task for task in tasks if _task_belongs_to_column(task, column["status"])],
        }
        for column in BOARD_COLUMNS
    ]

    context = {
        "columns": columns,
        "task_count": len(tasks),
    }
    return render(request, "app/task_list.html", context)


@login_required
def task_detail(request, pk):
    """Render a single task page."""

    try:
        task = get_object_or_404(_user_tasks_queryset(request.user), pk=pk)
    except DATABASE_ERRORS:
        return _database_unavailable_response(request)
    return render(request, "app/task_detail.html", {"task": task})

@login_required
def project_list(request):
    """Render all projects from user's teams."""

    if not request.user.team_memberships.exists():
        return redirect("app:team_choice")

    try:
        memberships = request.user.team_memberships.select_related("team")
        teams = [m.team for m in memberships]
        projects = Project.objects.filter(team__in=teams).select_related("team", "teamlead__user").annotate(task_count=Count("tasks"))
    except DATABASE_ERRORS:
        messages.warning(request, "Project table is missing. Run migrations.")
        projects = []

    context = {
        "projects": projects,
        "project_count": len(projects),
    }
    return render(request, "app/project_list.html", context)


@login_required
def project_create(request):
    """Create a new project."""

    membership = request.user.team_memberships.select_related("team").first()
    if membership is None:
        messages.error(request, "Join a team before creating projects.")
        return redirect("app:team_choice")

    if request.method == "POST":
        try:
            form = ProjectForm(request.POST)
            if form.is_valid():
                project = form.save(commit=False)
                project.team = membership.team
                project.teamlead = membership
                project.save()
                messages.success(request, f'Project "{project.name}" created successfully.')
                return redirect("app:project-detail", pk=project.pk)
        except DATABASE_ERRORS:
            return _database_unavailable_response(request, "app:project-list")
    else:
        form = ProjectForm()

    return render(
        request,
        "app/project_form.html",
        {"form": form, "page_title": "Create project", "submit_label": "Create"},
    )


@login_required
def project_detail(request, pk):
    """Show project with embedded Kanban board for project's tasks."""

    try:
        project = get_object_or_404(Project.objects.select_related("team", "teamlead__user"), pk=pk)
        if not request.user.team_memberships.filter(team=project.team).exists():
            messages.error(request, "You don't have access to this project.")
            return redirect("app:project-list")

        all_tasks = list(Task.objects.filter(project=project).order_by("created_at"))
    except DATABASE_ERRORS:
        return _database_unavailable_response(request, "app:project-list")

    columns = [
        {
            **column,
            "tasks": [task for task in all_tasks if _task_belongs_to_column(task, column["status"]) and (task.assignee == request.user.team_memberships.filter(team=project.team).first() or request.user.team_memberships.filter(team=project.team).first().get_role_display() == "Владелец")],
        }
        for column in BOARD_COLUMNS
    ]

    context = {
        "project": project,
        "columns": columns,
        "task_count": len(all_tasks),
    }
    return render(request, "app/project_detail.html", context)


def leaders_page(request: WSGIRequest):
    context={}
    return render(request, 'leaderboard.html', context)

@login_required
def task_create(request):
    """Create a new task."""

    membership = request.user.team_memberships.select_related("team").first()
    if membership is None:
        messages.error(request, "Join a team before creating tasks.")
        return redirect("app:team_choice")

    project = None
    project_id = request.GET.get("project_id")
    if project_id:
        try:
            project = get_object_or_404(Project.objects.select_related("team"), pk=project_id)
            if project.team != membership.team:
                messages.error(request, "You don't have access to this project.")
                return redirect("app:task-list")
        except DATABASE_ERRORS:
            messages.error(request, "Could not load project.")
            return redirect("app:task-list")

    if request.method == "POST":
        try:
            form = TaskForm(request.POST, team=membership.team)
            if form.is_valid():
                task = form.save(commit=False)
                task.team = membership.team
                task.project = project
                task.author = membership
                task.assignee = form.cleaned_data["assignee"]
                task.coins_reward = task.xp_reward // 10
                task.save()
                messages.success(request, f'Task "{task.title}" created successfully.')
                if project:
                    return redirect("app:project-detail", pk=project.pk)
                return redirect(task)
        except DATABASE_ERRORS:
            return _database_unavailable_response(request)
    else:
        form = TaskForm(team=membership.team)

    return render(
        request,
        "app/task_form.html",
        {"form": form, "page_title": "Create task", "submit_label": "Create", "project": project},
    )


@login_required
def task_update(request, pk):
    """Update an existing task."""

    membership = request.user.team_memberships.select_related("team").first()
    if membership is None:
        messages.error(request, "Join a team before creating tasks.")
        return redirect("app:team_choice")

    try:
        task = get_object_or_404(_user_tasks_queryset(request.user), pk=pk)
    except DATABASE_ERRORS:
        return _database_unavailable_response(request)

    if request.method == "POST":
        try:
            form = TaskForm(request.POST, instance=task, team=membership.team)
            if form.is_valid() and task.status != Task.Status.DONE:
                task = form.save(commit=False)
                task.team = membership.team
                task.project = task.project
                task.author = membership
                task.assignee = form.cleaned_data["assignee"]
                task.coins_reward = task.xp_reward // 10
                task.save()
                messages.success(request, "Task updated successfully.")
                return redirect(task)
            else:
                messages.error(request, "Cannot edit a completed task.")
        except DATABASE_ERRORS:
            return _database_unavailable_response(request)
    else:
        form = TaskForm(instance=task, team=membership.team)

    return render(
        request,
        "app/task_form.html",
        {"form": form, "task": task, "project": task.project, "page_title": "Edit task", "submit_label": "Save"},
    )


@login_required
@require_POST
def task_move(request, pk):
    """Move a task to the next allowed board column via drag and drop."""

    try:
        task = get_object_or_404(_user_tasks_queryset(request.user), pk=pk)
        target_status = request.POST.get("status")
        allowed_target = _advance_target_status(task.status)

        if target_status != allowed_target:
            return JsonResponse(
                {"error": "Tasks can only be moved forward to the next column."},
                status=400,
            )

        was_done = task.status == Task.Status.DONE
        task.status = target_status
        if target_status == Task.Status.DONE and not was_done:
            task.completed_at = timezone.now()
            task.save(update_fields=["status", "completed_at", "updated_at"])
            _award_task_completion(task, request.user)
            messages.success(request, f'"{task.title}" completed successfully.')
        else:
            task.save(update_fields=["status", "updated_at"])
    except DATABASE_ERRORS:
        return JsonResponse({"error": "Database tables are not ready yet."}, status=503)

    return JsonResponse(
        {
            "status": task.status,
            "status_label": task.get_status_display(),
            "message": f'"{task.title}" moved to {task.get_status_display().lower()}.',
        }
    )


@login_required
def task_delete(request, pk):
    """Delete a task after confirmation."""

    try:
        task = get_object_or_404(_user_tasks_queryset(request.user), pk=pk)
    except DATABASE_ERRORS:
        return _database_unavailable_response(request)

    if request.method == "POST":
        try:
            task_title = task.title
            task.delete()
            messages.success(request, f'Task "{task_title}" was deleted.')
            return redirect("app:project-detail", pk=task.project.pk)
        except DATABASE_ERRORS:
            return _database_unavailable_response(request)

    return render(request, "app/task_confirm_delete.html", {"task": task})


@login_required
def account(request):
    """Render the account page with optional profile and progress data."""

    user = request.user
    profile = _build_profile(user)
    coins = Profile.objects.filter(user=user).values_list("coins", flat=True).first() or 0
    context = {
        "profile": profile,
        "coins": coins,
        "total_tasks": 0,
        "completed_tasks": 0,
        "in_progress_tasks": 0,
        "user_level": 1,
        "user_xp": 0,
        "current_streak": 0,
        "longest_streak": 0,
        "team_count": 0,
        "recent_tasks": [],
    }

    TeamMember = _get_model("TeamMember")
    Task = _get_model("Task")
    UserStats = _get_model("UserStats")

    if TeamMember is None or Task is None:
        return render(request, "app/account.html", context)

    try:
        memberships = TeamMember.objects.filter(user=user)
        context["team_count"] = memberships.count()

        tasks = Task.objects.filter(author__user=user).distinct()
        total_tasks = tasks.count()
        completed_tasks = tasks.filter(status="done").count()
        in_progress_tasks = tasks.filter(
            Q(status="in_progress") | Q(status="review")
        ).count()

        context["total_tasks"] = total_tasks
        context["completed_tasks"] = completed_tasks
        context["in_progress_tasks"] = in_progress_tasks
        context["recent_tasks"] = tasks.order_by("-updated_at")[:5]

        if total_tasks > 0:
            context["progress_percent"] = int((completed_tasks / total_tasks) * 100)
        else:
            context["progress_percent"] = 0

        if UserStats is not None:
            stats = UserStats.objects.filter(user__user=user).first()
            if stats is not None:
                context["user_level"] = stats.level
                context["user_xp"] = stats.xp
                context["current_streak"] = stats.current_streak
                context["longest_streak"] = stats.longest_streak
                context["completed_tasks"] = stats.completed_tasks
    except DATABASE_ERRORS:
        pass

    return render(request, "app/account.html", context)

def logout(request):
    auth_logout(request)
    return redirect("app:home")

def team(request: WSGIRequest):
    user = request.user
    membership = get_object_or_404(TeamMember.objects.select_related('team'), user_id=user.id)
    team = membership.team

    team = Team.objects.prefetch_related('projects', 'tags', 'achievements').get(pk=team.pk)
    members = (
        TeamMember.objects.filter(team=team)
        .select_related('user', 'user__profile')
        .annotate(
            completed_tasks=Count(
                'assigned_tasks',
                filter=Q(assigned_tasks__status=Task.Status.DONE),
            ),
            active_tasks=Count(
                'assigned_tasks',
                filter=Q(assigned_tasks__status=Task.Status.IN_PROGRESS) | Q(assigned_tasks__status=Task.Status.REVIEW),
            ),
            total_tasks=Count('assigned_tasks'),
        )
    )

    tasks_done = Task.objects.filter(team=team, status=Task.Status.DONE)
    tasks_in_progress = Task.objects.filter(team=team, status__in=[Task.Status.IN_PROGRESS, Task.Status.REVIEW])
    tasks_total = Task.objects.filter(team=team)

    total_tasks_count = len(tasks_total)
    completed_count = len(tasks_done)
    in_progress_count = len(tasks_in_progress)
    
    done_percentage = int((completed_count / total_tasks_count * 100) if total_tasks_count > 0 else 0)
    in_progress_percentage = int((in_progress_count / total_tasks_count * 100) if total_tasks_count > 0 else 0)

    stats = {
        "done": completed_count,
        "done_percentage": done_percentage,
        "in_progress": in_progress_count,
        "in_progress_percentage": in_progress_percentage,
        "total": total_tasks_count
    }

    context = {
        "team": team,
        "invite_code": team.invite_code,
        "tasks_count": stats,
        "members": members,
        "can_edit_team": membership.role == TeamMember.Role.OWNER,
    }
    return render(request, "app/team.html", context)

def teams(request: WSGIRequest):
    context = {}
    return render(request, "pages/teams.html", context)


def index(request: WSGIRequest):
    context = {}
    return render(request, "pages/index.html", context)

def create_task(request: WSGIRequest):
    context = {}
    return render(request, "pages/create_task.html", context)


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

    return render(request, "app/rating_page.html", context)

def profile(request: WSGIRequest):
    context = {}
    return render(request, "pages/profile.html", context)


def main_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/main_page.html", context)


def task_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/tasks_page.html", context)


def profile_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/profile.html", context)


def teams_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/teams.html", context)


def minigame_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/tasks_page.html", context)


def settings_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/profile.html", context)


def shop_page(request: WSGIRequest):
    from .models import Style, Profile
    styles = list(Style.objects.all())
    user_profile = None
    owned_style_ids = []
    if request.user.is_authenticated:
        user_profile = getattr(request.user, 'profile', None)
        if user_profile and user_profile.available_styles:
            owned_style_ids = [int(sid) for sid in user_profile.available_styles.split(",") if sid.strip()]
    
    context = {
        "styles": styles,
        "user_profile": user_profile,
        "owned_style_ids": owned_style_ids,
    }
    return render(request, "pages/shop_page.html", context)


@require_POST
def buy_style(request: WSGIRequest):
    from django.http import JsonResponse
    from .models import Style, Profile
    
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Войдите в аккаунт"}, status=403)
    
    style_id = request.POST.get("style_id")
    try:
        style = Style.objects.get(pk=style_id)
    except Style.DoesNotExist:
        return JsonResponse({"error": "Стиль не найден"}, status=404)
    
    profile, _ = Profile.objects.get_or_create(user=request.user)
    
    if style.price == 0 or str(style_id) in (profile.available_styles or "").split(","):
        profile.current_style = style
        profile.save()
        return JsonResponse({"success": True, "message": f"Стиль '{style.name}' активирован"})
    
    if profile.coins < style.price:
        return JsonResponse({"error": "Недостаточно монет"}, status=400)
    
    profile.coins -= style.price
    available = profile.available_styles or ""
    if str(style_id) not in available.split(","):
        available = f"{available},{style_id}" if available else str(style_id)
    profile.available_styles = available
    profile.current_style = style
    profile.save()
    
    return JsonResponse({"success": True, "message": f"Стиль '{style.name}' куплен и активирован"})


@require_POST
def switch_style(request: WSGIRequest):
    from django.http import JsonResponse
    from .models import Style, Profile
    
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Войдите в аккаунт"}, status=403)
    
    style_id = request.POST.get("style_id")
    try:
        style = Style.objects.get(pk=style_id)
    except Style.DoesNotExist:
        return JsonResponse({"error": "Стиль не найден"}, status=404)
    
    profile, _ = Profile.objects.get_or_create(user=request.user)
    
    if str(style_id) not in (profile.available_styles or "").split(",") and style.price > 0:
        return JsonResponse({"error": "Стиль не куплен"}, status=403)
    
    profile.current_style = style
    profile.save()
    
    return JsonResponse({"success": True, "message": f"Стиль '{style.name}' активирован"})
