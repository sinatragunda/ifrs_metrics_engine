# Created by Sinatra Gunda 
# Created at 12/12/2026 08:44
# Kindly contact me at @sinatragunda or treyviis@gmail.com
from clerk_backend_api import User
from dependency_injector.wiring import Provide, inject

from ifrs_metrics_engine.apps.users.user_service import UserService
from ifrs_metrics_engine.utils.helper_dtos import ClerkUserSession


class SessionAuditService:

    @inject
    def __init__(self ,user_service : UserService = Provide['user_service']):
        self.user_service = user_service

    def log_session(self ,clerk_user_session : ClerkUserSession):
        user =  self.user_service.find_user_by_clerk_id(clerk_user_session.user_id)

