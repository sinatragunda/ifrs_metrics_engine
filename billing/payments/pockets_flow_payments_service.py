# Created by Sinatra Gunda 
# Created at 17/12/2026 02:01
# Kindly contact me at @sinatragunda or treyviis@gmail.com
from abc import ABC

from billing.models import Payment, Subscription
from billing.payments.payments_service import PaymentsService

class PocketsFlowPaymentsService(PaymentsService):

    # The reference we are provided with here is a subscription id .We get subscription id first then get invoice the update all other details
    def confirm_payment(self, reference: str ,**kwargs : dict):
        subscription = Subscription.objects.get(external_subscription_id=kwargs["subscription_id"])
        event_id  = subscription.event_id
        payment = Payment.objects.get(provider_ref=event_id)
        invoice  = payment.invoice

        order_id = kwargs["order_id"]
        payment_intent_id = kwargs["payment_intent_id"]

        invoice.order_id = order_id
        invoice.save()

        payment.payment_intent_id = payment_intent_id
        payment.save()

        return {
            "amount" : invoice.amount,
            "currency": invoice.currency,
        }