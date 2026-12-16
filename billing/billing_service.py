# Created by Sinatra Gunda
# Created at 01/12/2026 12:45
# Kindly contact me at @sinatragunda or treyviis@gmail.com
from django.db.models import Prefetch
from django.utils import timezone
from rest_framework.exceptions import NotFound

from billing.models import Invoice, InvoiceLine, Payment, Subscription
from ifrs_metrics_engine.utils.choices import SUBSCRIPTION_STATUS
from ifrs_metrics_engine.utils.context_util import get_session_user, get_session_user_model

ACTIVE_SUBSCRIPTION_STATUSES = (
    SUBSCRIPTION_STATUS.TRIALING,
    SUBSCRIPTION_STATUS.ACTIVE,
    SUBSCRIPTION_STATUS.PAST_DUE,
)

# Members may use the owner's workspaces/projects only while entitlement is live.
COLLABORATOR_ENTITLEMENTS = frozenset({"full", "grace"})
# Expired/canceled: original owner keeps read access; collaborators do not.
OWNER_READ_ENTITLEMENTS = frozenset({"full", "grace", "read_only"})

class BillingService:

    def get_billing_history(self, user=None):
        owner = user or get_session_user().user_model
        return (
            Invoice.objects.filter(lines__subscription__owner_user=owner)
            .prefetch_related(
                Prefetch(
                    "lines",
                    queryset=InvoiceLine.objects.select_related(
                        "subscription__plan",
                        "subscription__owner_user",
                    ),
                ),
                Prefetch(
                    "payments",
                    queryset=Payment.objects.order_by("-attempted_at"),
                ),
            )
            .distinct()
            .order_by("-issued_on", "-id")
        )

    def get_billing_detail(self, invoice_id, user=None):
        owner = user or get_session_user().user_model
        invoice = (
            Invoice.objects.filter(number=invoice_id, lines__subscription__owner_user=owner)
            .prefetch_related(
                Prefetch(
                    "lines",
                    queryset=InvoiceLine.objects.select_related(
                        "subscription__plan",
                        "subscription__owner_user",
                    ),
                ),
                Prefetch(
                    "payments",
                    queryset=Payment.objects.order_by("-attempted_at"),
                ),
            )
            .distinct()
            .first()
        )
        if not invoice:
            raise NotFound(f"Billing record with id {invoice_id} was not found")
        return invoice

    def __get_active_subscription(self, user=None):

        if user is None:
            user = get_session_user_model()

        now = timezone.now()

        subscription = (
            Subscription.objects.filter(
                owner_user=user,
                status__in=ACTIVE_SUBSCRIPTION_STATUSES,
                period_end__gte=now,
            )
            .select_related("plan")
            .order_by("-period_end", "-id")
            .first()
        )

        if subscription:
            return subscription

        return (
            Subscription.objects.filter(owner_user=user)
            .select_related("plan")
            .order_by("-period_end", "-id")
            .first()
        )

    def get_active_subscription_status(self, user=None):
        if user is None:
            user = get_session_user_model()
        subscription = self.__get_active_subscription(user=user)

        if not subscription:
            return {
                "hasActiveSubscription": False,
                "status": None,
                "entitlement": "none",
                "subscription": None,
            }

        now = timezone.now()
        is_active = (
            subscription.status in ACTIVE_SUBSCRIPTION_STATUSES
            and subscription.period_end >= now
        )

        permissions = ["admin"]

        return {
            "hasActiveSubscription": is_active,
            "status": subscription.status,
            "entitlement": self.__entitlement_for(subscription, now),
            "subscription": subscription,
            "permissions": permissions
        }

    def get_payment_details(self, payment_intent_id):
        return Payment.objects.filter(payment_intent_id=payment_intent_id).first()

    def entitlement_for_user(self, user=None):
        return self.get_active_subscription_status(user=user)["entitlement"]

    def allows_collaborator_access(self, user=None):
        """True when this user's subscription still lets invitees/members into their resources."""
        if user is None:
            return False
        return self.entitlement_for_user(user) in COLLABORATOR_ENTITLEMENTS

    def allows_owner_read_access(self, user=None):
        """True when the original owner may still read their own resources (incl. expired)."""
        if user is None:
            return False
        return self.entitlement_for_user(user) in OWNER_READ_ENTITLEMENTS

    def clerk_ids_allowing_collaborator_access(self, clerk_user_ids):
        """Clerk IDs of resource owners whose subscriptions still grant member access."""
        from ifrs_metrics_engine.apps.users.models import Users

        ids = {clerk_id for clerk_id in clerk_user_ids if clerk_id}
        if not ids:
            return set()

        allowed = set()
        for owner in Users.objects.filter(clerk_user_id__in=ids):
            if self.allows_collaborator_access(owner):
                allowed.add(owner.clerk_user_id)
        return allowed

    def __entitlement_for(self, subscription, now):
        if subscription.status == SUBSCRIPTION_STATUS.ARCHIVED:
            return "archived"
        if subscription.status in (SUBSCRIPTION_STATUS.EXPIRED, SUBSCRIPTION_STATUS.CANCELED):
            return "read_only"
        if subscription.status == SUBSCRIPTION_STATUS.PAST_DUE:
            if subscription.grace_until and subscription.grace_until >= now:
                return "grace"
            return "read_only"
        if subscription.status in (SUBSCRIPTION_STATUS.TRIALING, SUBSCRIPTION_STATUS.ACTIVE):
            if subscription.period_end >= now:
                return "full"
            return "read_only"
        return "none"
