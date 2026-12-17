from dependency_injector.wiring import Provide, inject
from django.http import JsonResponse
from rest_framework import status
from rest_framework.decorators import api_view

from api.api_utils import json_response
from billing.billing_service import BillingService

from billing.models import (
    BillingHistorySerializer,
    BillingDetailSerializer,
    ActiveSubscriptionStatusSerializer, PaymentSerializer,
)

from billing.payments.payments_service import PaymentsService


@api_view(["POST"])
@inject
def confirm_payment(request, reference_id : str ,payments_service: PaymentsService = Provide["payments_service"]) :
    payload = dict(request.data)
    response = payments_service.confirm_payment(reference_id , **payload)
    return JsonResponse(response, status=status.HTTP_200_OK)


@api_view(["GET"])
@inject
def billing_history(request ,billing_service: BillingService = Provide["billing_service"]):
    invoices = billing_service.get_billing_history()
    serializer = BillingHistorySerializer(invoices, many=True)
    return json_response(serializer, status=status.HTTP_200_OK)


@api_view(["GET"])
@inject
def billing_detail(request ,invoice_id, billing_service: BillingService = Provide["billing_service"]):
    invoice = billing_service.get_billing_detail(invoice_id)
    serializer = BillingDetailSerializer(invoice, many=False)
    return json_response(serializer, status=status.HTTP_200_OK)


@api_view(["GET"])
@inject
def get_payment_details(request, payment_intent_id, billing_service: BillingService = Provide["billing_service"]):
    payment = billing_service.get_payment_details(payment_intent_id)
    serializer = PaymentSerializer(instance=payment, many=False)
    return json_response(serializer ,status=status.HTTP_200_OK)


@api_view(["GET"])
@inject
def active_subscription_status(request, billing_service: BillingService = Provide["billing_service"]):
    status_payload = billing_service.get_active_subscription_status()
    serializer = ActiveSubscriptionStatusSerializer(status_payload)
    return json_response(serializer, status=status.HTTP_200_OK)
