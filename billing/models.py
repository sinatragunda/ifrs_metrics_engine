from django.db import models
from rest_framework import serializers

from ifrs_metrics_engine.utils import BaseEntity
from ifrs_metrics_engine.utils.choices import (
    INVOICE_STATUS,
    PAYMENT_STATUS,
    PLAN_TYPE,
    SUBSCRIPTION_STATUS,
)
from ifrs_metrics_engine.utils.context_util import generate_model_id


# Kept for historical migration 0002 compatibility.
def default_checkout_id():
    return generate_model_id("checkout")


class Plan(BaseEntity):
    name = models.CharField(max_length=255, null=False)
    type = models.CharField(max_length=32, choices=PLAN_TYPE.choices, null=False)
    duration_days = models.IntegerField(null=False)
    limits = models.JSONField(default=dict)

    class Meta:
        db_table = "plan"
        constraints = [
            models.UniqueConstraint(fields=["name", "type"], name="unique_plan_name_type"),
        ]

    def __str__(self):
        return f"{self.name} ({self.type})"


class Subscription(BaseEntity):
    owner_user = models.ForeignKey(
        "users.Users",
        on_delete=models.PROTECT,
        related_name="subscriptions",
    )
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    status = models.CharField(
        max_length=32,
        choices=SUBSCRIPTION_STATUS.choices,
        default=SUBSCRIPTION_STATUS.TRIALING,
        null=False,
    )

    external_subscription_id = models.CharField(null=True, max_length=100)
    event_id = models.CharField(null=True, max_length=100)
    period_start = models.DateTimeField(null=False)
    period_end = models.DateTimeField(null=False)
    grace_until = models.DateTimeField(null=True, blank=True)
    canceled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "subscription"

    def __str__(self):
        return f"subscription {self.id} ({self.status})"


class Invoice(BaseEntity):
    checkout_id = models.CharField(max_length=64, unique=True, null=False, default=default_checkout_id)
    number = models.CharField(max_length=64, unique=True, null=False)
    amount = models.DecimalField(max_digits=12, decimal_places=2, null=False)
    tax = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, null=False)
    status = models.CharField(
        max_length=32,
        choices=INVOICE_STATUS.choices,
        default=INVOICE_STATUS.DRAFT,
        null=False,
    )
    order_id = models.CharField(null=True, max_length=64)
    issued_on = models.DateTimeField(null=False)
    due_on = models.DateField(null=False)

    class Meta:
        db_table = "invoice"

    def __str__(self):
        return self.number


class InvoiceLine(BaseEntity):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="lines")
    description = models.CharField(max_length=255, null=False)
    quantity = models.DecimalField(max_digits=12, decimal_places=4, null=False)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, null=False)
    tax_id = models.CharField(max_length=64, null=True, blank=True)
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.PROTECT,
        related_name="invoice_lines",
    )

    class Meta:
        db_table = "invoice_line"

    def __str__(self):
        return self.description


class Payment(BaseEntity):
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2, null=False)
    status = models.CharField(
        max_length=32,
        choices=PAYMENT_STATUS.choices,
        default=PAYMENT_STATUS.PENDING,
        null=False,
    )
    payment_intent_id = models.CharField(
        max_length=64,
        null=True,
    )
    method = models.CharField(max_length=64, null=False)
    provider_ref = models.CharField(max_length=255, null=True, blank=True)
    failure_reason = models.CharField(max_length=512, null=True, blank=True)
    attempted_at = models.DateTimeField(null=False)

    class Meta:
        db_table = "payment"

    def __str__(self):
        return f"payment {self.id} ({self.status})"


class UsageEvent(BaseEntity):
    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name="usage_events")
    user = models.ForeignKey("users.Users", on_delete=models.PROTECT, related_name="usage_events")
    metric = models.CharField(max_length=128, null=False)
    quantity = models.DecimalField(max_digits=20, decimal_places=4, null=False)
    at = models.DateTimeField(null=False)

    class Meta:
        db_table = "usage_event"

    def __str__(self):
        return f"{self.metric}={self.quantity}"


class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = "__all__"


class SubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscription
        fields = "__all__"


class InvoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invoice
        fields = "__all__"


class InvoiceLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceLine
        fields = "__all__"


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = "__all__"


class UsageEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = UsageEvent
        fields = "__all__"


class BillingHistorySerializer(serializers.ModelSerializer):
    invoiceNumber = serializers.CharField(source="number", read_only=True)
    checkoutId = serializers.CharField(source="checkout_id", read_only=True)
    issuedOn = serializers.DateTimeField(source="issued_on", read_only=True)
    dueOn = serializers.DateField(source="due_on", read_only=True)
    planName = serializers.SerializerMethodField()
    planType = serializers.SerializerMethodField()
    subscriptionStatus = serializers.SerializerMethodField()
    paymentStatus = serializers.SerializerMethodField()
    paidAt = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = [
            "id",
            "invoiceNumber",
            "checkoutId",
            "amount",
            "tax",
            "currency",
            "status",
            "issuedOn",
            "dueOn",
            "planName",
            "planType",
            "subscriptionStatus",
            "paymentStatus",
            "paidAt",
        ]

    def _primary_line(self, obj):
        lines = list(obj.lines.all())
        return lines[0] if lines else None

    def _latest_payment(self, obj):
        payments = list(obj.payments.all())
        return payments[0] if payments else None

    def get_planName(self, obj):
        line = self._primary_line(obj)
        return line.subscription.plan.name if line else None

    def get_planType(self, obj):
        line = self._primary_line(obj)
        return line.subscription.plan.type if line else None

    def get_subscriptionStatus(self, obj):
        line = self._primary_line(obj)
        return line.subscription.status if line else None

    def get_paymentStatus(self, obj):
        payment = self._latest_payment(obj)
        return payment.status if payment else None

    def get_paidAt(self, obj):
        payment = self._latest_payment(obj)
        return payment.attempted_at if payment else None


class BillingDetailSerializer(serializers.ModelSerializer):
    invoiceNumber = serializers.CharField(source="number", read_only=True)
    checkoutId = serializers.CharField(source="checkout_id", read_only=True)
    issuedOn = serializers.DateTimeField(source="issued_on", read_only=True)
    dueOn = serializers.DateField(source="due_on", read_only=True)
    invoice = serializers.SerializerMethodField()
    lines = serializers.SerializerMethodField()
    subscriptions = serializers.SerializerMethodField()
    plans = serializers.SerializerMethodField()
    payments = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = [
            "id",
            "invoiceNumber",
            "checkoutId",
            "amount",
            "tax",
            "currency",
            "status",
            "issuedOn",
            "dueOn",
            "invoice",
            "lines",
            "subscriptions",
            "plans",
            "payments",
        ]

    def get_invoice(self, obj):
        return InvoiceSerializer(obj).data

    def get_lines(self, obj):
        return InvoiceLineSerializer(obj.lines.all(), many=True).data

    def get_subscriptions(self, obj):
        subscriptions = [line.subscription for line in obj.lines.all()]
        return SubscriptionSerializer(subscriptions, many=True).data

    def get_plans(self, obj):
        plans = [line.subscription.plan for line in obj.lines.all()]
        return PlanSerializer(plans, many=True).data

    def get_payments(self, obj):
        return PaymentSerializer(obj.payments.all().order_by("-attempted_at"), many=True).data


class ActiveSubscriptionStatusSerializer(serializers.Serializer):

    hasActiveSubscription = serializers.BooleanField()
    status = serializers.CharField(allow_null=True)
    entitlement = serializers.CharField()
    planName = serializers.SerializerMethodField()
    planType = serializers.SerializerMethodField()
    periodStart = serializers.SerializerMethodField()
    periodEnd = serializers.SerializerMethodField()
    graceUntil = serializers.SerializerMethodField()
    subscription = serializers.SerializerMethodField()
    plan = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()

    def get_permissions(self, obj):
        return obj.get("permissions")

    def get_planName(self, obj):
        subscription = obj.get("subscription")
        return subscription.plan.name if subscription else None

    def get_planType(self, obj):
        subscription = obj.get("subscription")
        return subscription.plan.type if subscription else None

    def get_periodStart(self, obj):
        subscription = obj.get("subscription")
        return subscription.period_start if subscription else None

    def get_periodEnd(self, obj):
        subscription = obj.get("subscription")
        return subscription.period_end if subscription else None

    def get_graceUntil(self, obj):
        subscription = obj.get("subscription")
        return subscription.grace_until if subscription else None

    def get_subscription(self, obj):
        subscription = obj.get("subscription")
        return SubscriptionSerializer(subscription).data if subscription else None

    def get_plan(self, obj):
        subscription = obj.get("subscription")
        return PlanSerializer(subscription.plan).data if subscription else None
