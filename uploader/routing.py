from django.urls import re_path
from .consumer import TransferConsumer

websocket_urlpatterns = [
    re_path(r"ws/transfer/(?P<session>[^/]+)/$", TransferConsumer.as_asgi()),
]
