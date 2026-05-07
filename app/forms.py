from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Task, Project

User = get_user_model()


class RegisterForm(UserCreationForm):
    """Form for creating a new user account."""

    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "password1", "password2")
        widgets = {
            "username": forms.TextInput(attrs={"placeholder": "alex"}),
            "email": forms.EmailInput(attrs={"placeholder": "alex@example.com"}),
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email


class TaskForm(forms.ModelForm):
    """Form for creating and updating tasks."""

    due_date = forms.DateField(
        required=True,
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    coins_reward = forms.IntegerField(
        required=False,
        disabled=True,
        widget=forms.NumberInput(attrs={"readonly": True}),
    )

    class Meta:
        model = Task
        fields = ["title", "description", "xp_reward", "coins_reward", "priority", "due_date"] # , "status"
        widgets = {
            "title": forms.TextInput(
                attrs={"placeholder": "Plan sprint demo"},
            ),
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Task details"},
            ),
        }


class ProjectForm(forms.ModelForm):
    """Form for creating and updating projects."""

    class Meta:
        model = Project
        fields = ["name", "description"]
        widgets = {
            "name": forms.TextInput(
                attrs={"placeholder": "Project name"},
            ),
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Project description"},
            ),
        }
