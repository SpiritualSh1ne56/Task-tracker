from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Profile, Task, Team, TeamMember

User = get_user_model()


class RegistrationFlowTests(TestCase):
    def test_register_creates_user_profile_and_team_membership(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "alice",
                "email": "alice@example.com",
                "password1": "StrongPass123",
                "password2": "StrongPass123",
            },
        )

        self.assertRedirects(response, reverse("login"))
        user = User.objects.get(username="alice")
        self.assertEqual(user.email, "alice@example.com")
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
                "email": "bob@example.com",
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
