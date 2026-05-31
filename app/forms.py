from datetime import datetime, time
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.forms.widgets import ClearableFileInput
from django.utils.translation import gettext_lazy as _
from django.utils import timezone

from .models import Profile, Task, Project, TeamMember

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
            raise forms.ValidationError(_("A user with this email already exists."))
        return email


class AvatarClearableFileInput(ClearableFileInput):
    template_name = "app/widgets/avatar_clearable_file_input.html"


class ProfileForm(forms.ModelForm):
    """Form for editing user profile details."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and not self.initial.get("display_name"):
            self.initial["display_name"] = self.instance.display_name or self.instance.user.username

    def clean_display_name(self):
        display_name = (self.cleaned_data.get("display_name") or "").strip()
        current_user = self.instance.user

        if not display_name:
            return current_user.username

        username_taken = (
            User.objects.filter(username__iexact=display_name)
            .exclude(pk=current_user.pk)
            .exists()
        )
        if username_taken:
            raise forms.ValidationError(_("This display name is already taken."))

        return display_name

    class Meta:
        model = Profile
        fields = ["display_name", "bio", "github", "timezone", "avatar"]
        widgets = {
            "display_name": forms.TextInput(attrs={"placeholder": _("Display name")}),
            "bio": forms.Textarea(attrs={"rows": 4, "placeholder": _("Tell us about yourself")}),
            "github": forms.TextInput(attrs={"placeholder": "GitHub username"}),
            "timezone": forms.TextInput(attrs={"placeholder": "Europe/Moscow"}),
            "avatar": AvatarClearableFileInput(attrs={"class": "avatar-input", "accept": "image/*"}),
        }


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

    assignee = forms.ModelChoiceField(
        queryset=TeamMember.objects.none(),
        empty_label=_("Select assignee"),
        required=True,
    )

    def __init__(self, *args, team=None, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["assignee"].label_from_instance = self.get_assignee_label
        if team is not None:
            self.fields["assignee"].queryset = TeamMember.objects.filter(team=team).select_related("user")

    def clean_xp_reward(self):
        value = self.cleaned_data.get("xp_reward")
        if value and value > 1000:
            raise forms.ValidationError(_("XP reward cannot exceed 1000."))
        return value

    def get_assignee_label(self, obj):
        label = f"{obj.user} ({obj.get_role_display()})"
        if self.user is not None and obj.user_id == self.user.pk:
            label = _("%(label)s (You)") % {"label": label}
        return label
    
    def clean_due_date(self):
        value = self.cleaned_data.get("due_date")

        if value is None:
            return value

        if isinstance(value, datetime):
            due_datetime = value
        else:
            due_datetime = datetime.combine(value, time.min)

        if timezone.is_naive(due_datetime):
            due_datetime = timezone.make_aware(due_datetime, timezone.get_current_timezone())

        return due_datetime

    class Meta:
        model = Task
        fields = ["title", "description", "xp_reward", "coins_reward", "priority", "due_date", "assignee"]
        widgets = {
            "title": forms.TextInput(
                attrs={"placeholder": _("Plan sprint demo")},
            ),
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": _("Task details")},
            ),
            "xp_reward": forms.NumberInput(attrs={"max": 1000}),
            "assignee": forms.Select(),
        }


class ProjectForm(forms.ModelForm):
    """Form for creating and updating projects."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["visible_tasks_per_column"].required = False
        self.fields["visible_tasks_per_column"].initial = (
            self.instance.visible_tasks_per_column
            if self.instance and self.instance.pk
            else Project._meta.get_field("visible_tasks_per_column").default
        )

    class Meta:
        model = Project
        fields = ["name", "description", "visible_tasks_per_column"]
        widgets = {
            "name": forms.TextInput(
                attrs={"placeholder": _("Project name")},
            ),
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": _("Project description")},
            ),
            "visible_tasks_per_column": forms.NumberInput(
                attrs={"min": 1, "max": 20, "placeholder": "4"},
            ),
        }

    def clean_visible_tasks_per_column(self):
        value = self.cleaned_data.get("visible_tasks_per_column")
        if value in (None, ""):
            value = Project._meta.get_field("visible_tasks_per_column").default
        if value < 1:
            raise forms.ValidationError(_("Show at least 1 task per column."))
        if value > 20:
            raise forms.ValidationError(_("Use 20 tasks or fewer per column."))
        return value
