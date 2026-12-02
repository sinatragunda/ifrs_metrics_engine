# Created by Sinatra Gunda 
# Created at 1/12/2026 14:09
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import os

from clerk_backend_api import Clerk
from django.core.exceptions import BadRequest
from rest_framework.decorators import api_view


@api_view(['POST'])
def logout(request):
    payload = request.data
    session_id = payload.get("session_id")
    if session_id is None:
        raise BadRequest("session_id is required")

    with Clerk(bearer_token=os.environ.get('CLERK_SECRET_KEY')) as clerk:
        clerk.sessions.revoke(session_id=session_id)