# Created by Sinatra Gunda 
# Created at 30/11/2026 10:26
# Kindly contact me at @sinatragunda or treyviis@gmail.com
from dataclasses import dataclass


@dataclass
class S3File:
    file_name: str
    bucket_name: str
    file_path: str