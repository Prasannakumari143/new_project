from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import TaskForm
from .models import Task


def task_list(request):
    if request.method == "POST":
        form = TaskForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Task added to your list.")
            return redirect("task_list")
    else:
        form = TaskForm()

    tasks = Task.objects.all()
    return render(
        request,
        "tasks/task_list.html",
        {
            "form": form,
            "tasks": tasks,
            "active_count": tasks.filter(completed=False).count(),
            "completed_count": tasks.filter(completed=True).count(),
        },
    )


@require_POST
def task_update(request, pk):
    task = get_object_or_404(Task, pk=pk)
    form = TaskForm(request.POST, instance=task)
    if form.is_valid():
        form.save()
        messages.success(request, "Your changes have been saved.")
    else:
        messages.error(request, "Couldn't save changes. Please check the task name and try again.")
    return redirect("task_list")


@require_POST
def task_toggle(request, pk):
    task = get_object_or_404(Task, pk=pk)
    task.completed = not task.completed
    task.save(update_fields=["completed"])
    messages.success(
        request,
        "Task marked as done." if task.completed else "Task moved back to your list.",
    )
    return redirect("task_list")


@require_POST
def task_delete(request, pk):
    task = get_object_or_404(Task, pk=pk)
    task.delete()
    messages.success(request, "Task deleted.")
    return redirect("task_list")