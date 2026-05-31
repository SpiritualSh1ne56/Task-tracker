import logging
import math
from collections import defaultdict

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db import OperationalError, ProgrammingError
from django.db.models import Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.utils.translation import gettext_lazy as _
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

from .forms import RegisterForm, ProfileForm, TaskForm, ProjectForm
from .achievements import check_member_achievements, update_completion_streak
from .models import Achievement, Profile, Task, Team, TeamMember, UserAchievement, UserStats, Project, calculate_level, ShopItem, UserStyle
from django.contrib.auth import logout as auth_logout

DATABASE_ERRORS = (IntegrityError, OperationalError, ProgrammingError)

logger = logging.getLogger(__name__)

BOARD_COLUMNS = (
    {
        "status": Task.Status.TODO,
        "title": _("To do"),
    },
    {
        "status": Task.Status.IN_PROGRESS,
        "title": _("In progress"),
    },
    {
        "status": Task.Status.DONE,
        "title": _("Done"),
    },
)

WEEKDAY_AXES = (
    ("Mon", _("Mon")),
    ("Tue", _("Tue")),
    ("Wed", _("Wed")),
    ("Thu", _("Thu")),
    ("Fri", _("Fri")),
    ("Sat", _("Sat")),
    ("Sun", _("Sun")),
)

TIME_AXES = (
    ("Early", _("Early")),
    ("Morning", _("Morning")),
    ("Midday", _("Midday")),
    ("Afternoon", _("Afternoon")),
    ("Evening", _("Evening")),
    ("Night", _("Night")),
)


def _axis_key(axis):
    return axis[0] if isinstance(axis, tuple) else axis


def _axis_label(axis):
    return axis[1] if isinstance(axis, tuple) else axis


def _svg_num(value):
    return f"{value:.1f}"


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
    messages.warning(request, _("Database tables are not ready yet. Run migrations and try again."))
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
        | Q(project__teamlead__user=user)
    ).distinct()


def _award_task_completion(task, user):
    recipient = task.assignee
    if recipient is None and getattr(user, "is_authenticated", False):
        recipient = user.team_memberships.filter(team=task.team).first()

    if recipient is None:
        return

    stats, _ = UserStats.objects.get_or_create(user=recipient)
    update_completion_streak(stats, task.completed_at)
    stats.xp += task.xp_reward
    stats.level = calculate_level(stats.xp, stats.level)
    stats.completed_tasks += 1
    stats.last_activity = timezone.now()
    stats.save(update_fields=["xp", "level", "completed_tasks", "current_streak", "longest_streak", "last_activity"])

    profile, _ = Profile.objects.get_or_create(user=recipient.user)
    profile.coins += task.coins_reward
    profile.save(update_fields=["coins"])
    return check_member_achievements(recipient)

def main(request):
    """Render the main dashboard page."""

    if not request.user.is_authenticated:
        return render(request, "app/home.html", _dashboard_context())

    all_tasks = Task.objects.filter(
        assignee__user=request.user
    )

    status_counts = {
        item["status"]: item["total"]
        for item in all_tasks.values("status").annotate(total=Count("id"))
    }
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
                messages.error(request, _("Could not create the account right now. Please try again."))
            else:
                login(request, user)
                messages.success(request, _("Account created successfully. You are now logged in."))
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
        messages.error(request, _("You are already a member of a team."))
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
                    membership = TeamMember.objects.create(
                        user=request.user,
                        team=team,
                        role=TeamMember.Role.OWNER,
                    )
                    check_member_achievements(membership)
                logger.info("Team %s created by user %s", team.pk, request.user.pk)
                messages.success(request, _('Team "%(name)s" created successfully.') % {"name": team.name})
                return redirect("app:home")
            except DATABASE_ERRORS:
                logger.exception("Could not create team for user %s", request.user.pk)
                messages.error(request, _("Could not create the team right now. Please try again."))
        else:
            messages.error(request, _("Team name is required."))
    return render(request, "app/team_create.html")


@login_required
def team_join(request):
    """Join an existing team using invite code."""

    if request.user.team_memberships.exists():
        messages.error(request, _("You are already a member of a team."))
        return redirect("app:home")

    if request.method == "POST":
        invite_code = request.POST.get("invite_code")
        if invite_code:
            try:
                team = Team.objects.get(invite_code=invite_code)
                # Check if user is already a member
                if TeamMember.objects.filter(user=request.user, team=team).exists():
                    messages.error(request, _("You are already a member of this team."))
                else:
                    membership = TeamMember.objects.create(
                        user=request.user,
                        team=team,
                        role=TeamMember.Role.MEMBER,
                    )
                    check_member_achievements(membership)
                    logger.info("User %s joined team %s", request.user.pk, team.pk)
                    messages.success(request, _('Successfully joined team "%(name)s".') % {"name": team.name})
                    return redirect("app:home")
            except Team.DoesNotExist:
                logger.warning("Invalid invite code used by user %s", request.user.pk)
                messages.error(request, _("Invalid invite code."))
            except DATABASE_ERRORS:
                logger.exception("Could not join team for user %s", request.user.pk)
                messages.error(request, _("Could not join the team right now. Please try again."))
        else:
            messages.error(request, _("Invite code is required."))
    return render(request, "app/team_join.html")

def team_edit(request):
    """Edit team details (only for team owners)."""

    membership = request.user.team_memberships.select_related("team").first()
    if membership is None:
        messages.error(request, _("Join a team to edit its details."))
        return redirect("app:team_choice")

    team = membership.team
    if membership.role != TeamMember.Role.OWNER:
        messages.error(request, _("Only team owners can edit team details."))
        return redirect("app:team-page")

    if request.method == "POST":
        # support multiple actions: update team, remove member, make teamlead
        action = request.POST.get("action")
        try:
            if action == "update":
                name = request.POST.get("name")
                description = request.POST.get("description")
                if not name:
                    messages.error(request, _("Team name is required."))
                else:
                    team.name = name
                    team.description = description or ""
                    team.save()
                    messages.success(request, _('Team "%(name)s" updated successfully.') % {"name": team.name})
                    return redirect("app:team-page")

            elif action == "remove_member":
                member_id = request.POST.get("member_id")
                if not member_id:
                    messages.error(request, _("Member id required."))
                else:
                    member = TeamMember.objects.filter(pk=member_id, team=team).first()
                    if member is None:
                        messages.error(request, _("Member not found."))
                    elif member.role == TeamMember.Role.OWNER:
                        messages.error(request, _("Cannot remove the team owner."))
                    else:
                        # Redirect to confirmation page
                        return redirect("app:team-member-remove-confirm", member_id=member_id)

            elif action == "make_teamlead":
                member_id = request.POST.get("member_id")
                if not member_id:
                    messages.error(request, _("Member id required."))
                else:
                    member = TeamMember.objects.filter(pk=member_id, team=team).first()
                    if member is None:
                        messages.error(request, _("Member not found."))
                    else:
                        TeamMember.objects.filter(team=team, role=TeamMember.Role.OWNER).exclude(pk=member.pk).update(role=TeamMember.Role.MEMBER)
                        member.role = TeamMember.Role.OWNER
                        member.save(update_fields=["role"])
                        messages.success(request, _("%(username)s promoted to team admin.") % {"username": member.user.username})
                        return redirect("app:team-edit")
        except DATABASE_ERRORS:
            messages.error(request, _("Could not update the team right now. Please try again."))

    # include current members for rendering
    members = list(team.members.select_related("user").all())
    return render(request, "app/team_edit.html", {"team": team, "members": members})

@login_required
def task_list(request):
    """Render tasks as a three-column board."""

    try:
        tasks = list(_user_tasks_queryset(request.user))
    except DATABASE_ERRORS:
        messages.warning(request, _("Task table is missing. Run migrations to load tasks."))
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
        task_qs = _user_tasks_queryset(request.user).select_related(
            "project", "project__team", "project__teamlead__user", "assignee__user"
        )
        task = get_object_or_404(task_qs, pk=pk)
        project = task.project
    except DATABASE_ERRORS:
        return _database_unavailable_response(request)
    return render(request, "app/task_detail.html", {"task": task, "project": project})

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
        messages.warning(request, _("Project table is missing. Run migrations."))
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
        messages.error(request, _("Join a team before creating projects."))
        return redirect("app:team_choice")

    if request.method == "POST":
        try:
            form = ProjectForm(request.POST)
            if form.is_valid():
                project = form.save(commit=False)
                project.team = membership.team
                project.teamlead = membership
                project.save()
                check_member_achievements(membership)
                logger.info("Project %s created by user %s in team %s", project.pk, request.user.pk, membership.team_id)
                messages.success(request, _('Project "%(name)s" created successfully.') % {"name": project.name})
                return redirect("app:project-detail", pk=project.pk)
        except DATABASE_ERRORS:
            return _database_unavailable_response(request, "app:project-list")
    else:
        form = ProjectForm()

    return render(
        request,
        "app/project_form.html",
        {
            "form": form,
            "page_title": _("Create project"),
            "submit_label": _("Create"),
            "form_description": _("Create a new workspace for your team to collaborate."),
            "back_url": "app:project-list",
            "back_label": _("Back to projects"),
        },
    )


@login_required
def project_detail(request, pk):
    """Show project with embedded Kanban board for project's tasks."""

    try:
        project = get_object_or_404(Project.objects.select_related("team", "teamlead__user"), pk=pk)
        membership = request.user.team_memberships.filter(team=project.team).first()
        if membership is None:
            logger.warning("Forbidden project access: user=%s project=%s", request.user.pk, project.pk)
            messages.error(request, _("You don't have access to this project."))
            return redirect("app:project-list")

        all_tasks = list(Task.objects.filter(project=project).order_by("created_at"))
    except DATABASE_ERRORS:
        return _database_unavailable_response(request, "app:project-list")

    can_view_all_tasks = membership.pk == project.teamlead_id
    visible_tasks = all_tasks if can_view_all_tasks else [
        task for task in all_tasks if task.assignee_id == membership.pk
    ]

    columns = [
        {
            **column,
            "tasks": [task for task in visible_tasks if _task_belongs_to_column(task, column["status"])],
        }
        for column in BOARD_COLUMNS
    ]

    context = {
        "project": project,
        "columns": columns,
        "task_count": len(visible_tasks),
        "can_edit_project": (
            membership.role == TeamMember.Role.OWNER
            or membership.pk == project.teamlead_id
        ),
    }
    return render(request, "app/project_detail.html", context)


@login_required
def project_update(request, pk):
    """Update an existing project."""

    membership = request.user.team_memberships.select_related("team").first()
    if membership is None:
        messages.error(request, _("Join a team before editing projects."))
        return redirect("app:team_choice")

    try:
        project = get_object_or_404(Project.objects.select_related("team", "teamlead"), pk=pk)
    except DATABASE_ERRORS:
        return _database_unavailable_response(request, "app:project-list")

    if membership.team_id != project.team_id:
        logger.warning("Forbidden project access: user=%s project=%s", request.user.pk, project.pk)
        messages.error(request, _("You don't have access to this project."))
        return redirect("app:project-list")

    can_edit_project = (
        membership.role == TeamMember.Role.OWNER
        or membership.pk == project.teamlead_id
    )
    if not can_edit_project:
        logger.warning("Forbidden project edit: user=%s project=%s", request.user.pk, project.pk)
        messages.error(request, _("Only the team owner or project lead can edit this project."))
        return redirect("app:project-detail", pk=project.pk)

    if request.method == "POST":
        try:
            form = ProjectForm(request.POST, instance=project)
            if form.is_valid():
                form.save()
                logger.info("Project %s updated by user %s", project.pk, request.user.pk)
                messages.success(request, _('Project "%(name)s" updated successfully.') % {"name": project.name})
                return redirect("app:project-detail", pk=project.pk)
        except DATABASE_ERRORS:
            return _database_unavailable_response(request, "app:project-list")
    else:
        form = ProjectForm(instance=project)

    return render(
        request,
        "app/project_form.html",
        {
            "form": form,
            "project": project,
            "page_title": _("Edit project"),
            "submit_label": _("Save"),
            "form_description": _("Update this project's name and description."),
            "back_url": "app:project-detail",
            "back_url_kwargs": {"pk": project.pk},
            "back_label": _("Back to project"),
        },
    )


def leaders_page(request: WSGIRequest):
    context={}
    return render(request, 'leaderboard.html', context)

@login_required
def task_create(request):
    """Create a new task."""

    membership = request.user.team_memberships.select_related("team").first()
    if membership is None:
        messages.error(request, _("Join a team before creating tasks."))
        return redirect("app:team_choice")
    
    project = None
    project_id = request.GET.get("project_id")
    if project_id:
        try:
            project = get_object_or_404(Project.objects.select_related("team"), pk=project_id)
            if project.team != membership.team:
                logger.warning("Forbidden project access: user=%s project=%s", request.user.pk, project.pk)
                messages.error(request, _("You don't have access to this project."))
                return redirect("app:project-list")
        except DATABASE_ERRORS:
            logger.exception("Could not load project %s for user %s", project_id, request.user.pk)
            messages.error(request, _("Could not load project."))
            return redirect("app:project-list")
    
    can_create_task = (
        membership.role == TeamMember.Role.OWNER
        or membership.pk == project.teamlead_id
    )
    if not can_create_task:
        logger.warning("Forbidden task create: user=%s project=%s", request.user.pk, project_id)
        messages.error(request, _("Only the team owner or project lead can create tasks."))
        return redirect("app:project-detail", pk=project_id)

    if request.method == "POST":
        try:
            form = TaskForm(request.POST, team=membership.team, user=request.user)
            if form.is_valid():
                task = form.save(commit=False)
                task.team = membership.team
                task.project = project
                task.author = membership
                task.assignee = form.cleaned_data["assignee"]
                task.coins_reward = task.xp_reward // 10
                task.save()
                check_member_achievements(membership)
                logger.info("Task %s created by user %s in project %s", task.pk, request.user.pk, task.project_id)
                messages.success(request, _('Task "%(title)s" created successfully.') % {"title": task.title})
                if project:
                    return redirect("app:project-detail", pk=project.pk)
                return redirect(task)
        except DATABASE_ERRORS:
            return _database_unavailable_response(request)
    else:
        form = TaskForm(team=membership.team, user=request.user)

    return render(
        request,
        "app/task_form.html",
        {"form": form, "page_title": _("Create task"), "submit_label": _("Create"), "project": project},
    )


@login_required
def task_update(request, pk):
    """Update an existing task."""

    membership = request.user.team_memberships.select_related("team").first()
    if membership is None:
        messages.error(request, _("Join a team before creating tasks."))
        return redirect("app:team_choice")

    try:
        task = get_object_or_404(_user_tasks_queryset(request.user), pk=pk)
    except DATABASE_ERRORS:
        return _database_unavailable_response(request)

    if request.method == "POST":
        logger.debug("Task update payload: %s", request.POST.dict())
        try:
            form = TaskForm(request.POST, instance=task, team=membership.team, user=request.user)
            if form.is_valid() and task.status != Task.Status.DONE:
                task = form.save(commit=False)
                task.team = membership.team
                task.project = task.project
                task.author = membership
                task.assignee = form.cleaned_data["assignee"]
                task.coins_reward = task.xp_reward // 10
                task.save()
                logger.info("Task %s updated by user %s", task.pk, request.user.pk)
                messages.success(request, _("Task updated successfully."))
                return redirect(task)
            else:
                logger.warning("Completed task edit attempt: user=%s task=%s", request.user.pk, task.pk)
                messages.error(request, _("Cannot edit a completed task."))
        except DATABASE_ERRORS:
            return _database_unavailable_response(request)
    else:
        form = TaskForm(instance=task, team=membership.team, user=request.user)

    return render(
        request,
        "app/task_form.html",
        {"form": form, "task": task, "project": task.project, "page_title": _("Edit task"), "submit_label": _("Save")},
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
            logger.warning(
                "Invalid task move: user=%s task=%s from=%s target=%s allowed=%s",
                request.user.pk,
                task.pk,
                task.status,
                target_status,
                allowed_target,
            )
            return JsonResponse(
                {"error": _("Tasks can only be moved forward to the next column.")},
                status=400,
            )
        membership = request.user.team_memberships.filter(team=task.team).first()
        if membership and membership.role == TeamMember.Role.OWNER and task.assignee != membership:
            logger.warning("Forbidden task move: user=%s task=%s", request.user.pk, task.pk)
            return JsonResponse(
                {"error": _("Only task assignees can move tasks.")},
                status=403
            )

        was_done = task.status == Task.Status.DONE
        task.status = target_status
        if target_status == Task.Status.DONE and not was_done:
            task.completed_at = timezone.now()
            task.save(update_fields=["status", "completed_at", "updated_at"])
            _award_task_completion(task, request.user)
            logger.info("Task %s completed by user %s", task.pk, request.user.pk)
            messages.success(request, _('"%(title)s" completed successfully.') % {"title": task.title})
        else:
            task.save(update_fields=["status", "updated_at"])
            logger.info("Task %s moved to %s by user %s", task.pk, task.status, request.user.pk)
    except DATABASE_ERRORS:
        logger.exception("Could not move task %s by user %s", pk, request.user.pk)
        return JsonResponse({"error": _("Database tables are not ready yet.")}, status=503)

    return JsonResponse(
        {
            "status": task.status,
            "status_label": task.get_status_display(),
            "message": _('"%(title)s" moved to %(status)s.') % {"title": task.title, "status": task.get_status_display().lower()},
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
            task_id = task.pk
            task.delete()
            logger.info("Task %s deleted by user %s", task_id, request.user.pk)
            messages.success(request, _('Task "%(title)s" was deleted.') % {"title": task_title})
            return redirect("app:project-detail", pk=task.project.pk)
        except DATABASE_ERRORS:
            return _database_unavailable_response(request)

    return render(request, "app/task_confirm_delete.html", {"task": task})


def _compute_radar(axes, values, cx=130, cy=120, max_r=78, min_r=18, label_offset=22):
    n = len(axes)
    max_val = max(values) or 1

    grid_levels = [0.25, 0.5, 0.75]
    grid_polygons = []

    for level in grid_levels:
        r = min_r + level * (max_r - min_r)
        pts = [
            f"{cx + r * math.cos(2 * math.pi * i / n - math.pi / 2):.1f},"
            f"{cy + r * math.sin(2 * math.pi * i / n - math.pi / 2):.1f}"
            for i in range(n)
        ]
        grid_polygons.append(" ".join(pts))

    axis_ends = []
    for i in range(n):
        a = 2 * math.pi * i / n - math.pi / 2
        x = cx + max_r * math.cos(a)
        y = cy + max_r * math.sin(a)
        axis_ends.append((_svg_num(x), _svg_num(y)))

    raw_data_coords = []
    data_coords = []

    for i in range(n):
        a = 2 * math.pi * i / n - math.pi / 2
        r = min_r + (values[i] / max_val) * (max_r - min_r)
        x = cx + r * math.cos(a)
        y = cy + r * math.sin(a)

        raw_data_coords.append((x, y))
        data_coords.append((_svg_num(x), _svg_num(y)))

    data_polygon = " ".join(f"{x:.1f},{y:.1f}" for x, y in raw_data_coords)

    label_positions = []
    for i in range(n):
        a = 2 * math.pi * i / n - math.pi / 2
        lr = max_r + label_offset
        lx = cx + lr * math.cos(a)
        ly = cy + lr * math.sin(a)

        if lx > cx + 5:
            anchor = "start"
        elif lx < cx - 5:
            anchor = "end"
        else:
            anchor = "middle"

        label_positions.append((
            _svg_num(lx),
            _svg_num(ly),
            anchor,
            _axis_label(axes[i]),
        ))

    best_index = values.index(max(values))

    return {
        "grid_polygons": grid_polygons,
        "axis_ends": axis_ends,
        "data_polygon": data_polygon,
        "data_coords": data_coords,
        "label_positions": label_positions,
        "max_val": max_val,
        "best": _axis_label(axes[best_index]),
        "best_key": _axis_key(axes[best_index]),
    }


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
        "recent_achievements": [],
        "all_achievements": [],
        "achievement_count": 0,
        "achievement_total": 0,
    }
    TeamMemberModel = _get_model("TeamMember")
    TaskModel = _get_model("Task")
    UserStatsModel = _get_model("UserStats")

    if TeamMemberModel is None or TaskModel is None or UserStatsModel is None:
        return render(request, "app/account.html", context)

    try:
        memberships = list(TeamMemberModel.objects.filter(user=user).select_related("team"))
        if not memberships:
            return render(request, "app/account.html", context)

        context["team_count"] = len(memberships)
        for membership in memberships:
            check_member_achievements(membership)

        user_stats = list(UserStatsModel.objects.filter(user__in=memberships))
        total_xp = sum(stats.xp for stats in user_stats)
        best_level = max((stats.level for stats in user_stats), default=1)
        context["user_xp"] = total_xp
        context["user_level"] = calculate_level(total_xp, best_level) if total_xp else 1
        context["current_streak"] = max((stats.current_streak for stats in user_stats), default=0)
        context["longest_streak"] = max((stats.longest_streak for stats in user_stats), default=0)

        tasks = _user_tasks_queryset(user)
        total_tasks = tasks.filter(Q(assignee__user=user)).count()
        completed_tasks = tasks.filter(Q(status=TaskModel.Status.DONE) & Q(assignee__user=user)).count()
        in_progress_tasks = tasks.filter(
            Q(Q(status=TaskModel.Status.IN_PROGRESS) | Q(status=TaskModel.Status.REVIEW)) & Q(assignee__user=user)
        ).count()

        context["total_tasks"] = total_tasks
        context["completed_tasks"] = completed_tasks
        context["in_progress_tasks"] = in_progress_tasks
        context["recent_tasks"] = tasks.order_by("-updated_at")[:5]
        earned_achievements = UserAchievement.objects.filter(user__in=memberships).select_related(
            "achievement", "user__team"
        ).order_by("-earned_at")
        context["recent_achievements"] = earned_achievements
        context["achievement_count"] = earned_achievements.count()
        available_achievements = Achievement.objects.filter(
            Q(team__isnull=True) | Q(team__in=[membership.team for membership in memberships])
        ).distinct().order_by("category", "requirement", "name")
        earned_by_achievement = {
            earned.achievement_id: earned
            for earned in earned_achievements
        }
        for achievement in available_achievements:
            earned = earned_by_achievement.get(achievement.pk)
            achievement.is_earned = earned is not None
            achievement.earned_at = earned.earned_at if earned else None
        context["all_achievements"] = available_achievements
        context["achievement_total"] = available_achievements.count()

        if total_tasks > 0:
            context["progress_percent"] = int((completed_tasks / total_tasks) * 100)
        else:
            context["progress_percent"] = 0

        possible_xp = TaskModel.objects.filter(Q(assignee__user=user)).aggregate(total_xp=Sum("xp_reward"))["total_xp"] or 0
        other_xp = max(possible_xp - context["user_xp"], 0)

        if context["user_xp"] + other_xp > 0:
            context["productivity"] = round(context["user_xp"] / (context["user_xp"] + other_xp) * 100, 2)
        else:
            context["productivity"] = 0
    except DATABASE_ERRORS:
        pass

    # Compute chart data for Task Completion Patterns
    completed_times = list(
        TaskModel.objects.filter(completed_at__isnull=False, assignee__user=user)
        .values_list("completed_at", flat=True)
    )

    weekly_pattern = {key: 0 for key, label in WEEKDAY_AXES}
    time_pattern = {key: 0 for key, label in TIME_AXES}

    for dt in completed_times:
        if dt:
            day_key = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][dt.weekday()]
            weekly_pattern[day_key] += 1

            hour = dt.hour
            if 2 <= hour < 6:
                time_pattern["Early"] += 1
            elif 6 <= hour < 10:
                time_pattern["Morning"] += 1
            elif 10 <= hour < 14:
                time_pattern["Midday"] += 1
            elif 14 <= hour < 18:
                time_pattern["Afternoon"] += 1
            elif 18 <= hour < 22:
                time_pattern["Evening"] += 1
            else:
                time_pattern["Night"] += 1

    weekly_values = [weekly_pattern[key] for key, label in WEEKDAY_AXES]
    time_values = [time_pattern[key] for key, label in TIME_AXES]

    weekly_chart = _compute_radar(WEEKDAY_AXES, weekly_values)
    time_chart = _compute_radar(TIME_AXES, time_values)

    context.update(
        {
            "weekly_chart": weekly_chart,
            "time_chart": time_chart,
        }
    )

    return render(request, "app/account.html", context)


@login_required
def edit_profile(request):
    """Render and handle profile editing."""
    profile, _ = Profile.objects.get_or_create(user=request.user, defaults={"display_name": request.user.username})

    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            profile = form.save(commit=False)
            new_username = form.cleaned_data["display_name"]

            if request.user.username != new_username:
                request.user.username = new_username
                request.user.save(update_fields=["username"])

            profile.display_name = request.user.username
            profile.save()

            messages.success(request, _("Your profile has been updated."))
            return redirect("account")
    else:
        form = ProfileForm(instance=profile)

    return render(request, "app/edit_profile.html", {"form": form, "profile": profile})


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

    # Compute chart data for each member
    member_completed = list(
        Task.objects.filter(assignee__in=members, completed_at__isnull=False)
        .values_list("assignee_id", "completed_at")
    )
    tasks_by_member = defaultdict(list)
    for assignee_id, dt in member_completed:
        if dt:
            tasks_by_member[assignee_id].append(dt)

    for member in members:
        completed_times = tasks_by_member.get(member.id, [])
        weekly_pattern = {key: 0 for key, label in WEEKDAY_AXES}
        time_pattern = {key: 0 for key, label in TIME_AXES}

        for dt in completed_times:
            day_key = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][dt.weekday()]
            weekly_pattern[day_key] += 1

            hour = dt.hour
            if 2 <= hour < 6:
                time_pattern["Early"] += 1
            elif 6 <= hour < 10:
                time_pattern["Morning"] += 1
            elif 10 <= hour < 14:
                time_pattern["Midday"] += 1
            elif 14 <= hour < 18:
                time_pattern["Afternoon"] += 1
            elif 18 <= hour < 22:
                time_pattern["Evening"] += 1
            else:
                time_pattern["Night"] += 1

        weekly_values = [weekly_pattern[key] for key, label in WEEKDAY_AXES]
        time_values = [time_pattern[key] for key, label in TIME_AXES]

        member.charts_data = {
            "weekly": _compute_radar(WEEKDAY_AXES, weekly_values),
            "time": _compute_radar(TIME_AXES, time_values),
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


@login_required
def team_member_remove_confirm(request, member_id):
    """Confirmation page for removing a team member."""
    
    membership = request.user.team_memberships.select_related("team").first()
    if membership is None:
        messages.error(request, _("Join a team to manage it."))
        return redirect("app:team_choice")
    
    team = membership.team
    if membership.role != TeamMember.Role.OWNER:
        messages.error(request, _("Only team owners can remove members."))
        return redirect("app:team-page")
    
    member = TeamMember.objects.select_related("user").filter(pk=member_id, team=team).first()
    if member is None:
        messages.error(request, _("Member not found."))
        return redirect("app:team-edit")
    
    if member.role == TeamMember.Role.OWNER:
        messages.error(request, _("Cannot remove the team owner."))
        return redirect("app:team-edit")
    
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "confirm":
            try:
                username = member.user.username
                member_id = member.pk
                member.delete()
                logger.info("Member %s removed from team %s by user %s", member_id, team.pk, request.user.pk)
                messages.success(request, _('Member "%(username)s" removed from the team.') % {"username": username})
                return redirect("app:team-edit")
            except DATABASE_ERRORS:
                messages.error(request, _("Could not remove the member right now. Please try again."))
                return redirect("app:team-edit")
        else:
            # Cancel
            return redirect("app:team-edit")
    
    return render(request, "app/team_member_remove_confirm.html", {"team": team, "member": member})


@login_required
def team_delete(request):
    """Delete the current team when only the owner remains."""

    membership = request.user.team_memberships.select_related("team").first()
    if membership is None:
        messages.error(request, _("Join a team to manage it."))
        return redirect("app:team_choice")

    team = membership.team
    if membership.role != TeamMember.Role.OWNER:
        messages.error(request, _("Only team owners can delete the team."))
        return redirect("app:team-page")

    # Prevent deletion while any non-owner members still belong to the team.
    members_count = team.members.count()
    if members_count > 1:
        messages.error(request, _("Remove all other members before deleting the team."))
        return redirect("app:team-page")

    if request.method == "POST":
        try:
            team_id = team.pk
            team.delete()
            logger.info("Team %s deleted by user %s", team_id, request.user.pk)
            messages.success(request, _('Team "%(name)s" deleted.') % {"name": team.name})
            return redirect("app:team_choice")
        except DATABASE_ERRORS:
            messages.error(request, _("Could not delete the team right now. Please try again."))
            return redirect("app:team-page")

    return render(request, "app/team_delete_confirm.html", {"team": team, "members_count": members_count})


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
        'pagename': _("Leaderboard"),
        'users': users_data[:20],
        'teams_rating': teams_rating,
        'user_count': len(users_data),
        'team_count': len(teams_rating),
    }

    return render(request, "app/rating_page.html", context)

@login_required
def shop_page(request):
    light_theme, _ = ShopItem.objects.get_or_create(
        title="Светлая тема",
        defaults=dict(
            description="Стандартная светлая тема оформления",
            type=ShopItem.ItemType.THEME,
            price=0,
        ),
    )
    dark_theme, _ = ShopItem.objects.get_or_create(
        title="Тёмная тема",
        defaults=dict(
            description="Тёмная тема для комфортной работы в ночное время",
            type=ShopItem.ItemType.THEME,
            price=500,
        ),
    )

    items_qs = ShopItem.objects.filter(type=ShopItem.ItemType.THEME, is_active=True)
    user_styles = UserStyle.objects.filter(
        user=request.user, style__type=ShopItem.ItemType.THEME
    ).select_related("style")
    style_by_item = {us.style_id: us for us in user_styles}
    profile, _ = Profile.objects.get_or_create(
        user=request.user,
        defaults={"display_name": request.user.username},
    )

    if request.method == "POST":
        action = request.POST.get("action")
        item_id = request.POST.get("item_id")

        if action == "buy" and item_id:
            item = get_object_or_404(ShopItem, pk=item_id, type=ShopItem.ItemType.THEME, is_active=True)
            if int(item_id) in style_by_item:
                messages.info(request, "У вас уже есть этот товар.")
            elif profile.coins < item.price:
                messages.error(request, f"Недостаточно монет. Нужно {item.price} 🪙.")
            else:
                profile.coins -= item.price
                profile.save(update_fields=["coins"])
                UserStyle.objects.create(
                    user=request.user, style=item,
                    is_active=(item.price == 0)
                )
                messages.success(request, f"Вы купили «{item.title}»!")

        elif action == "activate" and item_id:
            style = get_object_or_404(UserStyle, pk=item_id, user=request.user)
            style.activate()
            messages.success(request, f"Тема «{style.style.title}» активирована.")

        return redirect("app:shop")

    items_data = []
    for item in items_qs:
        us = style_by_item.get(item.id)
        items_data.append({
            "item": item,
            "owned": us is not None,
            "user_style_id": us.id if us else None,
            "is_active": us.is_active if us else False,
        })

    context = {
        "items_data": items_data,
        "coins": profile.coins,
    }
    return render(request, "app/shop.html", context)


def profile(request: WSGIRequest):
    context = {}
    return render(request, "pages/profile.html", context)
