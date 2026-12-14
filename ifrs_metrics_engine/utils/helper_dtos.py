# Created by Sinatra Gunda 
# Created at 30/11/2026 10:26
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import datetime
from dataclasses import dataclass

@dataclass
class S3File:
    file_name: str
    file_path: str


@dataclass
class ClerkUserSession:
    user_id: str
    created_at: datetime
    expire_at: datetime