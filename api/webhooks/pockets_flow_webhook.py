# Created by Sinatra Gunda 
# Created at 1/12/2026 08:48
# Kindly contact me at @sinatragunda or treyviis@gmail.com

import hashlib
import hmac
import logging
import os
import time

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, renderer_classes
from rest_framework.renderers import JSONRenderer

from boot_infrastructure.container_bean import Container
from boot_infrastructure.exceptions.custom_exceptions import InternalServerError
from ifrs_metrics_engine.utils.payments import PocketsFlowPaymentsService
from ifrs_metrics_engine.utils.payments import PocketsFlowRequest

PF_WEBHOOK_SECRET = os.environ.get("POCKETS_FLOW_SIGNING_SECRET", "")
TOLERANCE_SECONDS = 5 * 60


logger = logging.getLogger(__name__)

#@csrf_exempt
@api_view(["POST" ,"GET"])
@renderer_classes([JSONRenderer])
def handle_pockets_flow_webhook(request):

    try:
        pockets_flow_payments_service: PocketsFlowPaymentsService = Container.pockets_flow_payments_service()
        raw_body = request.body  # raw bytes, before any JSON parsing
        header = request.headers.get("X-Pocketsflow-Signature-V2", "")
        if not __verify_signature(raw_body, header):
            raise InternalServerError("Invalid or bad payments signing secret")

        payload = request.data
        event = payload.get("type")

        logger.info("========== INCOMING REQUEST ==========")

        logger.info("Method: %s", request.method)
        logger.info("Full URL: %s", request.build_absolute_uri())
        logger.info("Path: %s", request.path)
        logger.info("Query Params: %s", dict(request.query_params))
        logger.info("GET Params: %s", dict(request.GET))
        logger.info("POST Data: %s", request.data if hasattr(request, 'data') else None)

        logger.info("======================================")


        payment_intent_id  = request.query_params.get("paymentIntentId",None)
        order_id = request.query_params.get("orderId",None)
        print("payload is ",request.data)

        print("params are ",dict(request.query_params)," and path is ",request.path,"payment intent id ", payment_intent_id ,"and order_id ", order_id ,"absolut url ", request.build_absolute_uri())

        pockets_flow_request = PocketsFlowRequest(event=event, payload=payload ,payment_intent_id = payment_intent_id ,order_id = order_id)

        pockets_flow_payments_service.execute_event(pockets_flow_request)

        return JsonResponse({"status": "ok"}, status=200)
    except Exception as e:
        print(e.with_traceback(None))
        raise e


# X-Pocketsflow-Signature-V2: t=<unix seconds>,v1=<hex HMAC-SHA256 of "t.rawBody">
def __verify_signature(raw_body: bytes, header: str) -> bool:
    parts = dict(p.split("=", 1) for p in header.split(",") if "=" in p)
    try:
        timestamp = int(parts["t"])
    except (KeyError, ValueError):
        return False
    if abs(time.time() - timestamp) > TOLERANCE_SECONDS:
        return False

    expected = hmac.new(
        PF_WEBHOOK_SECRET.encode(),
        parts["t"].encode() + b"." + raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(parts.get("v1", ""), expected)
