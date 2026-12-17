# Created by Sinatra Gunda 
# Created at 6/12/2026 05:57
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import datetime
from abc import ABC
from datetime import timedelta

from billing.models import Subscription
from ifrs_metrics_engine.utils.choices import SUBSCRIPTION_STATUS


class PaymentsService(ABC):

    def __init__(self):
        pass

    def confirm_payment(self,reference : str ,**kwargs):
        pass








