# Created by Sinatra Gunda 
# Created at 16/12/2026 02:29
# Kindly contact me at @sinatragunda or treyviis@gmail.com

from dependency_injector.wiring import Provide, inject


from billing.billing_service import BillingService
from ifrs_metrics_engine.apps.users.models import UserAccountDetailsSerializer
from ifrs_metrics_engine.utils.context_util import get_session_user_model


class AccountService:

    @inject
    def __init__(self ,billing_service : BillingService = Provide['billing_service']) -> None:
        self.billing_service = billing_service

    def user_account_details(self):
        user_model = get_session_user_model()
        subscription = self.billing_service.get_active_subscription_status()

        context = {
            'user_details': user_model,
            'subscription_details': subscription,
        }
        return UserAccountDetailsSerializer(context=context ,instance={})
