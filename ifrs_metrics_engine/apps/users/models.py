import uuid

from django.core.validators import RegexValidator
from django.db import models
from rest_framework import serializers

from ifrs_metrics_engine.utils import BaseEntity

# Create your models here.

class Users(BaseEntity):
    clerk_user_id = models.CharField(editable=False, unique=True, max_length=36 ,null=False)
    display_name = models.CharField(max_length=100)
    email = models.EmailField(max_length=100 ,null=False ,unique=True)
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