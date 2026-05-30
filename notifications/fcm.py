from firebase_admin import messaging

def send_push_notification(token):
    message = messaging.Message(
        notification=messaging.Notification(
            title="Registration Successful",
            body="You have successfully registered for the event."
        ),
        token=token,
    )

    response = messaging.send(message)
    return response