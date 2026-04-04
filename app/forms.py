from django import forms

from .models import Task


class TaskForm(forms.ModelForm):
    """Form for creating and updating tasks."""

    due_date = forms.DateField(
        required=True,
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    class Meta:
        model = Task
        fields = ["title", "description", "xp_reward", "priority", "due_date"] # , "status"
        widgets = {
            "title": forms.TextInput(
                attrs={"placeholder": "Plan sprint demo"},
            ),
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Task details"},
            ),
        }
