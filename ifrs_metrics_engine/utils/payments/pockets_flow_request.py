# Created by Sinatra Gunda 
# Created at 1/12/2026 10:58
# Kindly contact me at @sinatragunda or treyviis@gmail.com
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class PocketsFlowRequest:
    event : str
    payload: dict[str, Any]
    payment_intent_id: Optional[str] = None
    order_id: Optional[str] = None