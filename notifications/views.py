from rest_framework.decorators import api_view
from rest_framework.response import Response

from .firebase_config import *
from .fcm import send_push_notification


@api_view(["POST"])
def login(request):
    username = request.data.get("username")
    password = request.data.get("password")
    fcm_token = request.data.get("fcm_token")

    if username == "raghu" and password == "raghu":
        send_push_notification(fcm_token)

        return Response({
            "success": True,
            "message": "Notification Sent"
        })

    return Response({
        "success": False,
        "message": "Invalid Credentials"
    }, status=400)