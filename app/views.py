from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import TaskForm
from .models import Task


def home(request):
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
    tasks = Task.objects.all()
    if selected_status in Task.Status.values:
        tasks = tasks.filter(status=selected_status)

    context = {
        "tasks": tasks,
        "selected_status": selected_status,
        "status_choices": Task.Status.choices,
    }
    return render(request, "app/task_list.html", context)


def task_detail(request, pk):
    """Render a single task page."""

    task = get_object_or_404(Task, pk=pk)
    return render(request, "app/task_detail.html", {"task": task})


def task_create(request):
    """Create a new task."""

    if request.method == "POST":
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save()
            messages.success(request, "Task created successfully.")
            return redirect(task)
    else:
        form = TaskForm()

    return render(
        request,
        "app/task_form.html",
        {"form": form, "page_title": "Create task", "submit_label": "Create"},
    )


def task_update(request, pk):
    """Update an existing task."""

    task = get_object_or_404(Task, pk=pk)
    if request.method == "POST":
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            task = form.save()
            messages.success(request, "Task updated successfully.")
            return redirect(task)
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

    task = get_object_or_404(Task, pk=pk)
    next_status_map = {
        Task.Status.TODO: Task.Status.IN_PROGRESS,
        Task.Status.IN_PROGRESS: Task.Status.DONE,
        Task.Status.DONE: Task.Status.TODO,
    }
    task.status = next_status_map[task.status]
    task.save(update_fields=["status", "updated_at"])
    messages.success(request, f'"{task.title}" moved to {task.get_status_display().lower()}.')
    return redirect(request.POST.get("next") or task)


def task_delete(request, pk):
    """Delete a task after confirmation."""

    task = get_object_or_404(Task, pk=pk)
    if request.method == "POST":
        task_title = task.title
        task.delete()
        messages.success(request, f'"{task_title}" was deleted.')
        return redirect("app:task-list")

    return render(request, "app/task_confirm_delete.html", {"task": task})
