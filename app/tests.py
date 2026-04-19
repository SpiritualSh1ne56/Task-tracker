from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Profile, Project, Task, Team, TeamMember

User = get_user_model()


class RegistrationFlowTests(TestCase):
    def test_register_creates_user_profile_and_team_membership(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "alice",
                "email": "alice@http_client.com",
                "password1": "StrongPass123",
                "password2": "StrongPass123",
            },
        )

        self.assertRedirects(response, reverse("login"))
        user = User.objects.get(username="alice")
        self.assertEqual(user.email, "alice@http_client.com")
        self.assertTrue(Profile.objects.filter(user=user).exists())

        membership = TeamMember.objects.select_related("team").get(user=user)
        self.assertEqual(membership.role, TeamMember.Role.OWNER)
        self.assertEqual(membership.team.owner, user)
        self.assertTrue(Team.objects.filter(owner=user).exists())

    def test_login_works_with_registered_user(self):
        self.client.post(
            reverse("register"),
            {
                "username": "bob",
                "email": "bob@http_client.com",
                "password1": "AnotherPass123",
                "password2": "AnotherPass123",
            },
        )

        response = self.client.post(
            reverse("login"),
            {
                "username": "bob",
                "password": "AnotherPass123",
            },
        )

        self.assertRedirects(response, reverse("app:home"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), User.objects.get(username="bob").pk)

    def test_homepage_shows_zero_tasks_when_not_logged_in(self):
        owner = User.objects.create_user(username="owner", password="OwnerPass123")
        team = Team.objects.create(
            name="Owner team",
            description="Private",
            invite_code="OWNR1234",
            owner=owner,
        )
        membership = TeamMember.objects.create(user=owner, team=team, role=TeamMember.Role.OWNER)
        Task.objects.create(
            title="Private task",
            team=team,
            author=membership,
            assignee=membership,
        )

        response = self.client.get(reverse("app:home"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_tasks"], 0)
        self.assertEqual(list(response.context["recent_tasks"]), [])

    def test_anonymous_user_is_redirected_from_task_pages_to_login(self):
        response = self.client.get(reverse("app:task-list"))

        self.assertRedirects(response, f"{reverse('login')}?next={reverse('app:task-list')}")

    def test_user_only_sees_own_tasks(self):
        first_user = User.objects.create_user(username="first", password="FirstPass123")
        second_user = User.objects.create_user(username="second", password="SecondPass123")

        first_team = Team.objects.create(
            name="First team",
            description="Private",
            invite_code="FRST1234",
            owner=first_user,
        )
        second_team = Team.objects.create(
            name="Second team",
            description="Private",
            invite_code="SCND1234",
            owner=second_user,
        )

        first_member = TeamMember.objects.create(
            user=first_user,
            team=first_team,
            role=TeamMember.Role.OWNER,
        )
        second_member = TeamMember.objects.create(
            user=second_user,
            team=second_team,
            role=TeamMember.Role.OWNER,
        )

        own_task = Task.objects.create(
            title="First task",
            team=first_team,
            author=first_member,
            assignee=first_member,
        )
        other_task = Task.objects.create(
            title="Second task",
            team=second_team,
            author=second_member,
            assignee=second_member,
        )

        self.client.force_login(first_user)
        list_response = self.client.get(reverse("app:task-list"))
        detail_response = self.client.get(reverse("app:task-detail", args=[other_task.pk]))

        self.assertContains(list_response, "First task")
        self.assertNotContains(list_response, "Second task")
        self.assertEqual(detail_response.status_code, 404)
        self.assertEqual(self.client.get(reverse("app:task-detail", args=[own_task.pk])).status_code, 200)


class ProjectModelTests(TestCase):
    def test_create_for_member_sets_member_team_and_teamlead(self):
        owner = User.objects.create_user(username="lead", password="LeadPass123")
        team = Team.objects.create(
            name="Core team",
            description="Core",
            invite_code="CORE1234",
            owner=owner,
        )
        member = TeamMember.objects.create(
            user=owner,
            team=team,
            role=TeamMember.Role.OWNER,
        )

        project = Project.create_for_member(
            member,
            name="Platform",
            description="Internal tools",
        )

        self.assertEqual(project.team, team)
        self.assertEqual(project.teamlead, member)

    def test_project_teamlead_must_belong_to_same_team(self):
        first_user = User.objects.create_user(username="alpha", password="AlphaPass123")
        second_user = User.objects.create_user(username="beta", password="BetaPass123")

        first_team = Team.objects.create(
            name="Alpha",
            description="First",
            invite_code="ALPH1234",
            owner=first_user,
        )
        second_team = Team.objects.create(
            name="Beta",
            description="Second",
            invite_code="BETA1234",
            owner=second_user,
        )

        foreign_member = TeamMember.objects.create(
            user=second_user,
            team=second_team,
            role=TeamMember.Role.OWNER,
        )

        with self.assertRaises(ValidationError):
            Project.objects.create(
                name="Forbidden",
                description="Wrong lead",
                team=first_team,
                teamlead=foreign_member,
            )

    def test_deleting_project_deletes_related_tasks(self):
        owner = User.objects.create_user(username="owner_project", password="OwnerPass123")
        team = Team.objects.create(
            name="Projects",
            description="Workspace",
            invite_code="PRJT1234",
            owner=owner,
        )
        member = TeamMember.objects.create(
            user=owner,
            team=team,
            role=TeamMember.Role.OWNER,
        )
        project = Project.create_for_member(member, name="Launch", description="Release prep")
        task = Task.objects.create(
            title="Ship release",
            team=team,
            project=project,
            author=member,
            assignee=member,
        )

        project.delete()

        self.assertFalse(Task.objects.filter(pk=task.pk).exists())
