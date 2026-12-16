# Created by Sinatra Gunda 
# Created at 18/11/2026 09:15
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import hashlib
import os
import uuid

from pathlib import Path


from boot_infrastructure.context.user_session_context import user_session_context_var, UserSession
from boot_infrastructure.exceptions.custom_exceptions import NotAuthenticated, NotAuthenticatedWithLoginRequirement
from ifrs_metrics_engine import settings


def get_clerk_secret_key():
    return os.environ.get("CLERK_SECRET_KEY")

def get_session_user(throws = True)-> UserSession:
    user_data = user_session_context_var.get()
    if not user_data:
        raise Exception("No user data found in this session")
    if not user_data.user_model and throws:
        raise NotAuthenticatedWithLoginRequirement("User session expired or not authenticated")

    return user_data

def get_session_user_model():
    return get_session_user(throws=True).user_model

def get_serialization_context():
    return {
        'created_by' : get_session_user().user_model,
    }

def generate_model_id(key):
    return f'{key}_{uuid.uuid4().hex}'

def get_resources_folder():

    base_dir = settings.BASE_DIR
    print('base dir' ,base_dir)
    return f'{base_dir}\\resources'


def enum_template(choice_enum):
    return [{
        'id': index,
        'code': val[0],
        'value': val[1]
    }
    for index, val in enumerate(choice_enum)]