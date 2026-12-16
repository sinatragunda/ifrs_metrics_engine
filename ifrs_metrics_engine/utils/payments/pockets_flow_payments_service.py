# Created by Sinatra Gunda
# Created at 1/12/2026 10:31
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import json
import os
from datetime import timedelta
from decimal import Decimal

from dependency_injector.wiring import Provide
from django.utils import timezone


from billing.models import (
    Plan,
    PlanSerializer,
    Subscription,
    SubscriptionSerializer,
    InvoiceSerializer,
    InvoiceLineSerializer,
    PaymentSerializer,
)
from boot_infrastructure.exceptions.custom_exceptions import BadRequestException
from ifrs_metrics_engine.apps.users.models import Users
from ifrs_metrics_engine.apps.users.user_service import UserService
from ifrs_metrics_engine.utils.annotations import atomic_op
from ifrs_metrics_engine.utils.choices import (
    INVOICE_STATUS,
    PAYMENT_STATUS,
    PLAN_TYPE,
    SUBSCRIPTION_STATUS,
)
from ifrs_metrics_engine.utils.context_util import generate_model_id, get_serialization_context
from ifrs_metrics_engine.utils.payments.pockets_flow_request import PocketsFlowRequest

ACTIVE_SUBSCRIPTION_STATUSES = (
    SUBSCRIPTION_STATUS.TRIALING,
    SUBSCRIPTION_STATUS.ACTIVE,
    SUBSCRIPTION_STATUS.PAST_DUE,
)

GRACE_DAYS = float(os.environ['GRACE_DAYS'])  or 1.0

class PocketsFlowPaymentsService:

    def __init__(self, user_service: UserService = Provide["user_service"]) -> None:
        self.user_service = user_service

    def execute_event(self, pockets_flow_request: PocketsFlowRequest):
        if pockets_flow_request is None:
            raise BadRequestException("Payment verification failed ,invalid pockets flow request")

        event_type = pockets_flow_request.event
        match event_type:
            case "payment_intent.succeeded":
                self.__payment_intent_succeeded(pockets_flow_request)
            case _:
                print(event_type)

    @atomic_op
    def __payment_intent_succeeded(self, pockets_flow_request: PocketsFlowRequest):
        payload = pockets_flow_request.payload or {}
        metadata = payload.get("metadata") or {}
        subcription_data = payload.get("subscription") or {}

        print("payload",payload)
        print("metadata" ,metadata)

        event_id = payload.get("id")
        checkout_id = metadata.get("checkoutId") or payload.get("id")
        customer_email = metadata.get("customerEmail")
        items = json.loads(metadata.get("items") or [])
        total_amount = Decimal(str(metadata.get("totalAmount") or metadata.get("amount") or 0))
        tax_amount = Decimal(str(metadata.get("tax") or payload.get("tax") or 0))
        currency = (metadata.get("currency") or payload.get("currency") or "USD").upper()
        payment_method = payload.get("payment_method") or metadata.get("paymentMethod") or "pockets_flow"
        provider_ref = str(payload.get("id") or checkout_id or "")
        external_subscription_id = subcription_data.get("id")

        if not customer_email:
            raise BadRequestException("Payment metadata is missing customerEmail")

        user = self.user_service.find_user_by_email(customer_email)
        time_now = timezone.now()

        if not items:
            print("No items found ,save something")
            items = [{
                "name": metadata.get("planName") or "Paid Plan",
                "price": total_amount,
                "type": PLAN_TYPE.PAID,
                "durationDays": metadata.get("durationDays") or 30,
                "limits": metadata.get("limits") or {},
                "quantity": 1,
                "taxId": metadata.get("taxId"),
            }]

        invoice_serializer = InvoiceSerializer(data={
            "checkout_id": checkout_id or generate_model_id("checkout"),
            "number": generate_model_id("inv"),
            "amount": total_amount,
            "tax": tax_amount,
            "currency": currency,
            "status": INVOICE_STATUS.PAID,
            "issued_on": time_now.today(),
            "due_on": time_now.date(),
            "order_id": pockets_flow_request.order_id
        })
        invoice_serializer.is_valid(raise_exception=True)
        invoice = invoice_serializer.save(created_by=user)

        plans = []
        subscriptions = []
        lines = []

        for item in items:
            print(type(item))
            print(repr(item))
            plan = self.__get_or_create_plan(item ,user=user)
            period_start = self.__resolve_period_start(user=user, plan=plan, now=time_now)
            period_end = period_start + timedelta(days=plan.duration_days)
            grace_until  = period_end + timedelta(days=GRACE_DAYS)

            subscription_serializer = SubscriptionSerializer(data={
                "owner_user": user.id,
                "plan": plan.id,
                "event_id": event_id,
                "status": SUBSCRIPTION_STATUS.ACTIVE,
                "period_start": period_start,
                "period_end": period_end,
                "grace_until": grace_until,
                "canceled_at": None,
                'external_subscription_id': external_subscription_id,
            })

            subscription_serializer.is_valid(raise_exception=True)
            subscription = subscription_serializer.save(created_by=user)

            unit_price = item.get("price")
            if unit_price is None:
                unit_price = item.get("amount") or item.get("unitPrice") or 0
            quantity = item.get("quantity") or 1

            line_serializer = InvoiceLineSerializer(data={
                "invoice": invoice.id,
                "description": item.get("description") or plan.name,
                "quantity": quantity,
                "unit_price": Decimal(str(unit_price)),
                "tax_id": item.get("taxId") or item.get("tax_id"),
                "subscription": subscription.id,
            })
            line_serializer.is_valid(raise_exception=True)
            line = line_serializer.save(created_by=user)

            plans.append(plan)
            subscriptions.append(subscription)
            lines.append(line)

        payment_serializer = PaymentSerializer(data={
            "invoice": invoice.id,
            "amount": total_amount,
            "status": PAYMENT_STATUS.SUCCEEDED,
            "method": payment_method,
            "provider_ref": provider_ref,
            "failure_reason": None,
            "attempted_at": time_now,
            "payment_intent_id": pockets_flow_request.payment_intent_id
        })
        payment_serializer.is_valid(raise_exception=True)
        payment = payment_serializer.save(created_by=user)

        return {
            "plans": plans,
            "subscriptions": subscriptions,
            "invoice": invoice,
            "lines": lines,
            "payment": payment,
        }

    def __get_or_create_plan(self, item: dict ,user : Users) -> Plan:

        name = item.get("name") or item.get("planName") or item.get("title") or item.get("id")
        if not name:
            raise BadRequestException("Payment item is missing plan name")

        plan_type = item.get("type") or item.get("planType") or PLAN_TYPE.PAID
        if plan_type not in PLAN_TYPE.values:
            plan_type = PLAN_TYPE.PAID

        existing = Plan.objects.filter(name=name, type=plan_type).first()
        if existing is not None:
            return existing

        duration_days = item.get("durationDays") or item.get("duration_days") or 30
        limits = item.get("limits") or {}

        plan_serializer = PlanSerializer(data={
            "name": name,
            "type": plan_type,
            "duration_days": int(duration_days),
            "limits": limits,
        })
        plan_serializer.is_valid(raise_exception=True)
        return plan_serializer.save(created_by = user)

    def __resolve_period_start(self, user, plan: Plan, now):
        current_subscription = (
            Subscription.objects.filter(
                owner_user=user,
                plan__name=plan.name,
                plan__type=plan.type,
                status__in=ACTIVE_SUBSCRIPTION_STATUSES,
                period_end__gte=now,
            )
            .order_by("-period_end", "-id")
            .first()
        )

        if current_subscription:
            return current_subscription.period_end

        return now
