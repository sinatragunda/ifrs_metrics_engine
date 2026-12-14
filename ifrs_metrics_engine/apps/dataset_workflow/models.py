from operator import index

from django.db import models
from rest_framework import serializers

from ifrs_metrics_engine.utils.choices import SCHEDULING_OPTIONS ,WORFKLOW_PRESENTATION_OPTIONS
from ifrs_metrics_engine.utils.context_util import enum_template


# Create your models here.

class DatasetWorkflowTemplateSerializer(serializers.Serializer):

    schedulingOptions = serializers.SerializerMethodField()
    presentationOptions = serializers.SerializerMethodField()

    def get_schedulingOptions(self, obj):
        return enum_template(SCHEDULING_OPTIONS.choices)

    def get_presentationOptions(self, obj):
        return enum_template(WORFKLOW_PRESENTATION_OPTIONS.choices)