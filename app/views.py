from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import OperationalError, ProgrammingError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import TaskForm
from .models import Task

DATABASE_ERRORS = (OperationalError, ProgrammingError)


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


def main(request):
    """Render the main dashboard page."""

    status_counts = {
        item["status"]: item["total"]
        for item in Task.objects.values("status").annotate(total=Count("id"))
    }
    all_tasks = Task.objects.all()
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


def task_list(request):
    """Render all tasks with optional filtering by status."""

    selected_status = request.GET.get("status", "")
    try:
        tasks = Task.objects.all()
        if selected_status in Task.Status.values:
            tasks = tasks.filter(status=selected_status)
    except DATABASE_ERRORS:
        messages.warning(request, "Task table is missing. Run migrations to load tasks.")
        tasks = []

    context = {
        "tasks": tasks,
        "selected_status": selected_status,
        "status_choices": Task.Status.choices,
    }
    return render(request, "app/task_list.html", context)


def task_detail(request, pk):
    """Render a single task page."""

    try:
        task = get_object_or_404(Task, pk=pk)
    except DATABASE_ERRORS:
        return _database_unavailable_response(request)
    return render(request, "app/task_detail.html", {"task": task})


@login_required
def task_create(request):
    """Create a new task."""

    membership = request.user.team_memberships.select_related("team").first()
    if membership is None:
        messages.error(request, "Join a team before creating tasks.")
        return redirect("app:task-list")

    if request.method == "POST":
        try:
            form = TaskForm(request.POST)
            if form.is_valid():
                task = form.save(commit=False)
                task.team = membership.team
                task.author = membership
                task.save()
                messages.success(request, "Task created successfully.")
                return redirect(task)
        except DATABASE_ERRORS:
            return _database_unavailable_response(request)
    else:
        form = TaskForm()

    return render(
        request,
        "app/task_form.html",
        {"form": form, "page_title": "Create task", "submit_label": "Create"},
    )


def task_update(request, pk):
    """Update an existing task."""

    try:
        task = get_object_or_404(Task, pk=pk)
    except DATABASE_ERRORS:
        return _database_unavailable_response(request)

    if request.method == "POST":
        try:
            form = TaskForm(request.POST, instance=task)
            if form.is_valid():
                task = form.save()
                messages.success(request, "Task updated successfully.")
                return redirect(task)
        except DATABASE_ERRORS:
            return _database_unavailable_response(request)
    else:
        form = TaskForm(instance=task)

    return render(
        request,
        "app/task_form.html",
        {"form": form, "task": task, "page_title": "Edit task", "submit_label": "Save"},
    )


@require_POST
def task_toggle_status(request, pk):
    """Move a task through its workflow states."""

    try:
        task = get_object_or_404(Task, pk=pk)
        next_status_map = {
            Task.Status.TODO: Task.Status.IN_PROGRESS,
            Task.Status.IN_PROGRESS: Task.Status.DONE,
            Task.Status.DONE: Task.Status.TODO,
        }
        task.status = next_status_map[task.status]
        task.save(update_fields=["status", "updated_at"])
    except DATABASE_ERRORS:
        return _database_unavailable_response(request)

    messages.success(request, f'"{task.title}" moved to {task.get_status_display().lower()}.')
    return redirect(request.POST.get("next") or task)


def task_delete(request, pk):
    """Delete a task after confirmation."""

    try:
        task = get_object_or_404(Task, pk=pk)
    except DATABASE_ERRORS:
        return _database_unavailable_response(request)

    if request.method == "POST":
        try:
            task_title = task.title
            task.delete()
            messages.success(request, f'"{task_title}" was deleted.')
            return redirect("app:task-list")
        except DATABASE_ERRORS:
            return _database_unavailable_response(request)

    return render(request, "app/task_confirm_delete.html", {"task": task})
