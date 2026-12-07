import datetime
from typing import TYPE_CHECKING

from billing.apps import BillingConfig

__all__ = ["BillingConfig" ,"subscription_scrawler"]

if TYPE_CHECKING:
    from billing.models import Subscription
    from ifrs_metrics_engine.utils.choices import SUBSCRIPTION_STATUS


# scrawls the system for subscriptions that have expired and change their status
def subscription_scrawler(self):
    print("start subscription scrawler")
    time_now = datetime.datetime.now()
    filter = {'status': SUBSCRIPTION_STATUS.ACTIVE}
    subscriptions = Subscription.objects.filter(**filter)

    for subscription in subscriptions:
        grace_until = subscription.grace_until
        is_expired = time_now > grace_until
        if is_expired:
            subscription.status = SUBSCRIPTION_STATUS.EXPIRED


def subscription_history_archiving(self):
    pass