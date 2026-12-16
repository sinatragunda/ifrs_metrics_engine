import uuid
from typing import TYPE_CHECKING

from django.core.validators import RegexValidator
from django.db import models
from rest_framework import serializers


from ifrs_metrics_engine.utils import BaseEntity
from ifrs_metrics_engine.utils.choices import USER_TYPE


# Create your models here.

class Users(BaseEntity):
    clerk_user_id = models.CharField(unique=True, max_length=36 ,null=False)
    display_name = models.CharField(max_length=100)
    email = models.EmailField(max_length=100 ,null=False ,unique=True)
    user_type = models.CharField(max_length=10 ,null=True,choices=USER_TYPE.choices)
    username = models.CharField(max_length=100 ,null=False ,unique=True,validators = [
        RegexValidator(
            regex=r'^\S+$',
            message='Username cannot contain spaces.'
        )]
    )

    class Meta:
        db_table = 'users'

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = Users
        fields = '__all__'

class UserAccountDetailsSerializer(serializers.Serializer):

    def to_representation(self, instance):

        from billing.models import ActiveSubscriptionStatusSerializer

        context = self.context
        return {
            'userDetails': UserSerializer(instance=context.get('user_details')).data,
            'subscriptionDetails': ActiveSubscriptionStatusSerializer(instance=context.get('subscription_details')).data
        }