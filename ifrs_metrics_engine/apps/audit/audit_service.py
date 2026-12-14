# Created by Sinatra Gunda
# Created at 12/03/2026
from django.db.models import Q
from django.utils import timezone

from ifrs_metrics_engine.apps.audit.models import UserSessionAudit
from ifrs_metrics_engine.apps.invitation.models import Invitation
from ifrs_metrics_engine.apps.users.models import Users
from ifrs_metrics_engine.utils.context_util import get_session_user


class AuditService:

    def get_user_session_audits(self, user: Users | None = None) -> dict:
        """
        Returns the caller's own session audits plus session audits for users
        they invited into the app.
        """
        owner = user or get_session_user().user_model

        user_audits = (
            UserSessionAudit.objects.filter(user=owner, active=True)
            .select_related("user")
            .order_by("-logged_in_at", "-id")
        )

        invitee_emails = (
            Invitation.objects.filter(invited_by=owner, active=True)
            .values_list("email", flat=True)
            .distinct()
        )
        invitee_users = Users.objects.filter(
            Q(email__in=invitee_emails)
            | Q(workspace_memberships__invitation__invited_by=owner)
            | Q(project_memberships__invitation__invited_by=owner)
        ).exclude(id=owner.id).distinct()

        invitees_audits = (
            UserSessionAudit.objects.filter(user__in=invitee_users, active=True)
            .select_related("user")
            .order_by("-logged_in_at", "-id")
        )

        return {
            "userAudits": list(user_audits),
            "inviteesAudits": list(invitees_audits),
        }

    def start_session_audit(
        self,
        *,
        user: Users | None = None,
        clerk_auth_id: str,
        logged_in_at=None,
    ) -> UserSessionAudit:
        owner = user or get_session_user().user_model
        return UserSessionAudit.objects.create(
            user=owner,
            clerk_auth_id=clerk_auth_id,
            logged_in_at=logged_in_at or timezone.now(),
            end_time=None,
            created_by=owner,
        )

    def end_session_audit(self, *, clerk_auth_id: str, end_time=None) -> UserSessionAudit | None:
        audit = (
            UserSessionAudit.objects.filter(
                clerk_auth_id=clerk_auth_id,
                end_time__isnull=True,
                active=True,
            )
            .order_by("-logged_in_at", "-id")
            .first()
        )
        if not audit:
            return None
        audit.end_time = end_time or timezone.now()
        audit.save(update_fields=["end_time", "updated_at"])
        return audit
