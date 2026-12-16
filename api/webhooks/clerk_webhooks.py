# Created by Sinatra Gunda 
# Created at 24/11/2026 08:29
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import json
import os
from typing import TYPE_CHECKING

from dependency_injector.wiring import inject, Provide
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view
from standardwebhooks import WebhookVerificationError
from svix import Webhook

from api.api_utils import json_response
from boot_infrastructure.container_bean import Container
from ifrs_metrics_engine.apps.users.models import UserSerializer

WEBHOOK_SECRET = os.environ.get('CLERK_SIGNING_SECRET')

@csrf_exempt
@api_view(['POST'])
def webhooks_handler(request):
    try:

        from ifrs_metrics_engine.apps.users.user_service import UserService

        user_service : UserService= Container.user_service()
        webhook = Webhook(WEBHOOK_SECRET)

        body = request.body
        webhook.verify(body,request.headers)
        event = json.loads(body)

        event_type = event['type']
        data = event['data']

        print(body)
        print(data)

        if event_type == 'user.created':
            user = user_service.create_user_webhook(data)
            serializer = UserSerializer(instance = user)
            return json_response(serializer ,status=200)
    except WebhookVerificationError as e:
        e.with_traceback()
        raise e
    except Exception as e:
        print(e)
        raise e
