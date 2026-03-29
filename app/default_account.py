from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import OperationalError, ProgrammingError, transaction
from django.utils.crypto import get_random_string

from .models import Profile, Team, TeamMember

DATABASE_ERRORS = (OperationalError, ProgrammingError)


def _generate_invite_code():
    preferred_code = getattr(settings, "DEFAULT_TEAM_INVITE_CODE", "DEMO2026")
    if not Team.objects.filter(invite_code=preferred_code).exists():
        return preferred_code

    while True:
        invite_code = get_random_string(8, allowed_chars="ABCDEFGHJKLMNPQRSTUVWXYZ23456789")
        if not Team.objects.filter(invite_code=invite_code).exists():
            return invite_code


def ensure_default_account():
    User = get_user_model()

    try:
        with transaction.atomic():
            username = getattr(settings, "DEFAULT_AUTOLOGIN_USERNAME", "demo")
            email = getattr(settings, "DEFAULT_AUTOLOGIN_EMAIL", "demo@example.com")
            password = getattr(settings, "DEFAULT_AUTOLOGIN_PASSWORD", "demo12345")
            team_name = getattr(settings, "DEFAULT_TEAM_NAME", "Demo Team")

            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": email},
            )
            if created:
                user.set_password(password)
                user.save(update_fields=["password"])

            Profile.objects.get_or_create(
                user=user,
                defaults={"display_name": "Demo User"},
            )

            membership = user.team_memberships.select_related("team").first()
            if membership:
                return user

            team = user.owned_teams.first()
            if team is None:
                team = Team.objects.create(
                    name=team_name,
                    description="Temporary default workspace for local development.",
                    invite_code=_generate_invite_code(),
                    owner=user,
                )

            TeamMember.objects.get_or_create(
                user=user,
                team=team,
                defaults={"role": TeamMember.Role.OWNER},
            )
            return user
    except DATABASE_ERRORS:
        return None
