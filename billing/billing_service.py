# Created by Sinatra Gunda
# Created at 01/12/2026 12:45
# Kindly contact me at @sinatragunda or treyviis@gmail.com
from django.db.models import Prefetch
from django.utils import timezone
from rest_framework.exceptions import NotFound

from billing.models import Invoice, InvoiceLine, Payment, Subscription
from ifrs_metrics_engine.utils.choices import SUBSCRIPTION_STATUS
from ifrs_metrics_engine.utils.context_util import get_session_user

ACTIVE_SUBSCRIPTION_STATUSES = (
    SUBSCRIPTION_STATUS.TRIALING,
    SUBSCRIPTION_STATUS.ACTIVE,
    SUBSCRIPTION_STATUS.PAST_DUE,
)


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
            Invoice.objects.filter(id=invoice_id, lines__subscription__owner_user=owner)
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

    def get_active_subscription(self, user=None):
        owner = user or get_session_user().user_model
        now = timezone.now()

        subscription = (
            Subscription.objects.filter(
                owner_user=owner,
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
            Subscription.objects.filter(owner_user=owner)
            .select_related("plan")
            .order_by("-period_end", "-id")
            .first()
        )

    def get_active_subscription_status(self, user=None):
        subscription = self.get_active_subscription(user=user)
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

        return {
            "hasActiveSubscription": is_active,
            "status": subscription.status,
            "entitlement": self.__entitlement_for(subscription, now),
            "subscription": subscription,
        }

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
