from datetime import datetime
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Profile, Project, Task, Team, TeamMember, UserAchievement, UserStats

User = get_user_model()


class RegistrationFlowTests(TestCase):
    def test_register_creates_user_profile_and_redirects_to_team_choice(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "alice",
                "email": "alice@example.com",
                "password1": "StrongPass123",
                "password2": "StrongPass123",
            },
        )

        self.assertRedirects(response, reverse("app:team_choice"))
        user = User.objects.get(username="alice")
        self.assertEqual(user.email, "alice@example.com")
        self.assertTrue(Profile.objects.filter(user=user).exists())

        # Registration no longer creates a team automatically.
        # The user is logged in and sent to the create/join team choice page.
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        self.assertFalse(TeamMember.objects.filter(user=user).exists())
        self.assertFalse(Team.objects.filter(owner=user).exists())

    def test_login_works_with_registered_user(self):
        User.objects.create_user(
            username="bob",
            email="bob@example.com",
            password="AnotherPass123",
        )

        response = self.client.post(
            reverse("login"),
            {
                "username": "bob",
                "password": "AnotherPass123",
            },
        )

        self.assertRedirects(response, reverse("app:home"), fetch_redirect_response=False)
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

    def test_anonymous_user_is_redirected_from_project_pages_to_login(self):
        project_list_url = reverse("app:project-list")

        response = self.client.get(project_list_url)

        self.assertRedirects(response, f"{reverse('login')}?next={project_list_url}")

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

        own_project = Project.create_for_member(
            first_member,
            name="First project",
            description="Visible project",
        )
        other_project = Project.create_for_member(
            second_member,
            name="Second project",
            description="Hidden project",
        )
        own_task = Task.objects.create(
            title="First task",
            team=first_team,
            project=own_project,
            author=first_member,
            assignee=first_member,
        )
        other_task = Task.objects.create(
            title="Second task",
            team=second_team,
            project=other_project,
            author=second_member,
            assignee=second_member,
        )

        self.client.force_login(first_user)
        list_response = self.client.get(reverse("app:project-list"))
        detail_response = self.client.get(reverse("app:task-detail", args=[other_task.pk]))

        self.assertContains(list_response, "First project")
        self.assertNotContains(list_response, "Second project")
        self.assertEqual(detail_response.status_code, 404)
        self.assertEqual(self.client.get(reverse("app:task-detail", args=[own_task.pk])).status_code, 200)


class TeamAchievementFlowTests(TestCase):
    def test_team_create_unlocks_team_member_achievement(self):
        user = User.objects.create_user(username="creator", password="CreatorPass123")
        self.client.force_login(user)

        response = self.client.post(
            reverse("app:team_create"),
            {
                "name": "Fresh team",
                "description": "A new workspace",
            },
        )

        self.assertRedirects(response, reverse("app:home"))
        membership = TeamMember.objects.get(user=user)
        self.assertTrue(
            UserAchievement.objects.filter(
                user=membership,
                achievement__code="team_member",
            ).exists()
        )

    def test_team_join_unlocks_team_member_achievement(self):
        owner = User.objects.create_user(username="team_owner", password="OwnerPass123")
        joiner = User.objects.create_user(username="joiner", password="JoinerPass123")
        team = Team.objects.create(
            name="Existing team",
            description="Joinable",
            invite_code="JOIN1234",
            owner=owner,
        )
        TeamMember.objects.create(user=owner, team=team, role=TeamMember.Role.OWNER)
        self.client.force_login(joiner)

        response = self.client.post(
            reverse("app:team_join"),
            {
                "invite_code": "JOIN1234",
            },
        )

        self.assertRedirects(response, reverse("app:home"))
        membership = TeamMember.objects.get(user=joiner, team=team)
        self.assertTrue(
            UserAchievement.objects.filter(
                user=membership,
                achievement__code="team_member",
            ).exists()
        )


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
        self.assertEqual(project.visible_tasks_per_column, 4)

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


class TaskAssigneeFlowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="OwnerPass123")
        self.worker = User.objects.create_user(username="worker", password="WorkerPass123")
        self.team = Team.objects.create(
            name="Build team",
            description="Workspace",
            invite_code="BLDT1234",
            owner=self.owner,
        )
        self.owner_member = TeamMember.objects.create(
            user=self.owner,
            team=self.team,
            role=TeamMember.Role.OWNER,
        )
        self.worker_member = TeamMember.objects.create(
            user=self.worker,
            team=self.team,
            role=TeamMember.Role.MEMBER,
        )
        self.project = Project.create_for_member(
            self.owner_member,
            name="Roadmap",
            description="Planning work",
        )

    def test_task_create_uses_selected_assignee(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("app:task-create") + f"?project_id={self.project.pk}",
            {
                "title": "Assign teammate",
                "description": "Created for another member",
                "xp_reward": 50,
                "coins_reward": 5,
                "priority": Task.Priority.MEDIUM,
                "due_date": "2026-05-20",
                "assignee": self.worker_member.pk,
            },
        )

        task = Task.objects.get(title="Assign teammate")
        self.assertEqual(task.assignee, self.worker_member)
        self.assertRedirects(response, reverse("app:project-detail", args=[self.project.pk]))

    def test_task_update_uses_selected_assignee(self):
        task = Task.objects.create(
            title="Reassign task",
            description="Switch owner",
            team=self.team,
            project=self.project,
            author=self.owner_member,
            assignee=self.owner_member,
            priority=Task.Priority.MEDIUM,
            due_date=timezone.make_aware(datetime(2026, 5, 20)),
            xp_reward=20,
            coins_reward=2,
        )
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("app:task-update", args=[task.pk]),
            {
                "title": task.title,
                "description": task.description,
                "xp_reward": 20,
                "coins_reward": 2,
                "priority": Task.Priority.MEDIUM,
                "due_date": "2026-05-21",
                "assignee": self.worker_member.pk,
            },
        )

        task.refresh_from_db()
        self.assertEqual(task.assignee, self.worker_member)
        self.assertRedirects(response, reverse("app:task-detail", args=[task.pk]))

    def test_completing_task_awards_real_achievements(self):
        task = Task.objects.create(
            title="Handle incident",
            description="Important work",
            team=self.team,
            project=self.project,
            author=self.owner_member,
            assignee=self.worker_member,
            priority=Task.Priority.HIGH,
            status=Task.Status.IN_PROGRESS,
            xp_reward=20,
            coins_reward=2,
        )
        self.client.force_login(self.worker)

        response = self.client.post(reverse("app:task-move", args=[task.pk]), {"status": Task.Status.DONE})

        self.assertEqual(response.status_code, 200)
        task.refresh_from_db()
        self.assertEqual(task.status, Task.Status.DONE)
        self.assertIsNotNone(task.completed_at)

        stats = UserStats.objects.get(user=self.worker_member)
        self.assertEqual(stats.completed_tasks, 1)
        self.assertEqual(stats.current_streak, 1)

        earned_codes = set(
            UserAchievement.objects.filter(user=self.worker_member).values_list("achievement__code", flat=True)
        )
        self.assertIn("first_task", earned_codes)
        self.assertIn("urgent_done", earned_codes)


class ProjectEditFlowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="project_owner", password="OwnerPass123")
        self.lead = User.objects.create_user(username="project_lead", password="LeadPass123")
        self.member_user = User.objects.create_user(username="project_member", password="MemberPass123")
        self.team = Team.objects.create(
            name="Delivery",
            description="Delivery team",
            invite_code="DLVY1234",
            owner=self.owner,
        )
        self.owner_member = TeamMember.objects.create(
            user=self.owner,
            team=self.team,
            role=TeamMember.Role.OWNER,
        )
        self.lead_member = TeamMember.objects.create(
            user=self.lead,
            team=self.team,
            role=TeamMember.Role.ADMIN,
        )
        self.member = TeamMember.objects.create(
            user=self.member_user,
            team=self.team,
            role=TeamMember.Role.MEMBER,
        )
        self.project = Project.objects.create(
            name="Website refresh",
            description="Initial scope",
            team=self.team,
            teamlead=self.lead_member,
        )

    def test_project_detail_shows_edit_link_for_project_lead(self):
        self.client.force_login(self.lead)

        response = self.client.get(reverse("app:project-detail", args=[self.project.pk]))

        self.assertContains(response, reverse("app:project-update", args=[self.project.pk]))
        self.assertContains(response, "Edit project")

    def test_project_lead_sees_all_project_tasks(self):
        Task.objects.create(
            title="Owner-only task",
            team=self.team,
            project=self.project,
            author=self.owner_member,
            assignee=self.owner_member,
        )
        Task.objects.create(
            title="Member-only task",
            team=self.team,
            project=self.project,
            author=self.owner_member,
            assignee=self.member,
        )
        self.client.force_login(self.lead)

        response = self.client.get(reverse("app:project-detail", args=[self.project.pk]))

        self.assertContains(response, "Owner-only task")
        self.assertContains(response, "Member-only task")

    def test_team_owner_only_sees_assigned_project_tasks(self):
        Task.objects.create(
            title="Visible owner task",
            team=self.team,
            project=self.project,
            author=self.lead_member,
            assignee=self.owner_member,
        )
        Task.objects.create(
            title="Hidden member task",
            team=self.team,
            project=self.project,
            author=self.lead_member,
            assignee=self.member,
        )
        self.client.force_login(self.owner)

        response = self.client.get(reverse("app:project-detail", args=[self.project.pk]))

        self.assertContains(response, "Visible owner task")
        self.assertNotContains(response, "Hidden member task")

    def test_project_lead_can_open_unassigned_task_detail(self):
        task = Task.objects.create(
            title="Lead-visible task detail",
            team=self.team,
            project=self.project,
            author=self.owner_member,
            assignee=self.member,
        )
        self.client.force_login(self.lead)

        response = self.client.get(reverse("app:task-detail", args=[task.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Lead-visible task detail")

    def test_team_owner_cannot_open_unassigned_task_detail(self):
        task = Task.objects.create(
            title="Owner-hidden task detail",
            team=self.team,
            project=self.project,
            author=self.lead_member,
            assignee=self.member,
        )
        self.client.force_login(self.owner)

        response = self.client.get(reverse("app:task-detail", args=[task.pk]))

        self.assertEqual(response.status_code, 404)

    def test_project_create_uses_default_visible_task_limit(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("app:project-create"),
            {
                "name": "Operations",
                "description": "Ops board",
                "visible_tasks_per_column": "",
            },
        )

        project = Project.objects.get(name="Operations")
        self.assertEqual(project.visible_tasks_per_column, 4)
        self.assertRedirects(response, reverse("app:project-detail", args=[project.pk]))

    def test_project_lead_can_update_project(self):
        self.client.force_login(self.lead)

        response = self.client.post(
            reverse("app:project-update", args=[self.project.pk]),
            {
                "name": "Website refresh v2",
                "description": "Updated scope",
                "visible_tasks_per_column": 6,
            },
        )

        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "Website refresh v2")
        self.assertEqual(self.project.description, "Updated scope")
        self.assertEqual(self.project.visible_tasks_per_column, 6)
        self.assertRedirects(response, reverse("app:project-detail", args=[self.project.pk]))

    def test_regular_member_cannot_update_project(self):
        self.client.force_login(self.member_user)

        response = self.client.post(
            reverse("app:project-update", args=[self.project.pk]),
            {
                "name": "Unauthorized change",
                "description": "Should not persist",
                "visible_tasks_per_column": 8,
            },
        )

        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "Website refresh")
        self.assertEqual(self.project.visible_tasks_per_column, 4)
        self.assertRedirects(response, reverse("app:project-detail", args=[self.project.pk]))


class AccountViewTests(TestCase):
    def test_account_page_loads_for_user_with_multiple_team_memberships(self):
        user = User.objects.create_user(username="account_user", password="StrongPass123")
        teammate = User.objects.create_user(username="teammate", password="StrongPass123")

        first_team = Team.objects.create(
            name="First team",
            description="Primary",
            invite_code="ACCT1234",
            owner=user,
        )
        second_team = Team.objects.create(
            name="Second team",
            description="Secondary",
            invite_code="ACCT5678",
            owner=teammate,
        )

        first_member = TeamMember.objects.create(
            user=user,
            team=first_team,
            role=TeamMember.Role.OWNER,
        )
        second_member = TeamMember.objects.create(
            user=user,
            team=second_team,
            role=TeamMember.Role.MEMBER,
        )
        team_owner_member = TeamMember.objects.create(
            user=teammate,
            team=second_team,
            role=TeamMember.Role.OWNER,
        )

        Task.objects.create(
            title="Owned task",
            team=first_team,
            author=first_member,
            assignee=first_member,
            status=Task.Status.DONE,
        )
        Task.objects.create(
            title="Assigned task",
            team=second_team,
            author=team_owner_member,
            assignee=second_member,
            status=Task.Status.IN_PROGRESS,
        )

        self.client.force_login(user)
        response = self.client.get(reverse("account"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["team_count"], 2)
        self.assertEqual(response.context["total_tasks"], 2)
        self.assertEqual(response.context["completed_tasks"], 1)
        self.assertEqual(response.context["in_progress_tasks"], 1)


class TeamDeleteFlowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="team_owner", password="OwnerPass123")
        self.member_user = User.objects.create_user(username="team_member", password="MemberPass123")
        self.team = Team.objects.create(
            name="Delete me",
            description="Temporary team",
            invite_code="DLTM1234",
            owner=self.owner,
        )
        self.owner_member = TeamMember.objects.create(
            user=self.owner,
            team=self.team,
            role=TeamMember.Role.OWNER,
        )
        self.member = TeamMember.objects.create(
            user=self.member_user,
            team=self.team,
            role=TeamMember.Role.MEMBER,
        )

    def test_team_page_disables_delete_while_other_members_exist(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("app:team-page"))

        self.assertContains(response, "Delete Team")
        self.assertContains(response, "disabled")
        self.assertNotContains(response, f'href="{reverse("app:team-delete")}"')

    def test_team_delete_redirects_when_other_members_exist(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("app:team-delete"))

        self.assertRedirects(response, reverse("app:team-page"))

    def test_team_delete_confirmation_allows_owner_only_team(self):
        self.member.delete()
        self.client.force_login(self.owner)

        response = self.client.get(reverse("app:team-delete"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Delete team")
        self.assertContains(
            response,
            '<button type="submit" class="danger">Delete team</button>',
            html=True,
        )
