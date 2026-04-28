import base64
import io
import uuid

import qrcode
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.http import JsonResponse
from django.shortcuts import render
from django.views import View
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import FileUploadSerializer


def build_session_payload(request):
    session = uuid.uuid4().hex[:8]
    host = request.get_host()
    ws_scheme = 'wss' if request.is_secure() else 'ws'
    ws_url = f"{ws_scheme}://{host}/ws/transfer/{session}/"
    upload_url = request.build_absolute_uri('/upload/')
    page_url = request.build_absolute_uri(f"/?session={session}")

    img = qrcode.make(page_url)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    data = base64.b64encode(buf.getvalue()).decode()
    data_url = f"data:image/png;base64,{data}"

    return {
        "session": session,
        "qr_code": data_url,
        "ws_url": ws_url,
        "upload_url": upload_url,
        "page_url": page_url,
    }


class CreateSessionView(View):
    def get(self, request):
        payload = build_session_payload(request)

        wants_json = request.GET.get("format") == "json" or "application/json" in request.headers.get("Accept", "")
        if wants_json:
            return JsonResponse(payload)

        return render(request, "uploader/session.html", payload)


def upload_page(request):
    session = request.GET.get("session", "")
    ws_scheme = 'wss' if request.is_secure() else 'ws'
    websocket_url = ""
    if session:
        websocket_url = f"{ws_scheme}://{request.get_host()}/ws/transfer/{session}/"

    return render(request, "uploader/upload.html", {
        "session": session,
        "websocket_url": websocket_url,
        "upload_endpoint": request.build_absolute_uri('/upload/'),
        "session_endpoint": request.build_absolute_uri('/session/'),
    })


class FileUploadView(APIView):
    def post(self, request):
        serializer = FileUploadSerializer(data=request.data)
        if serializer.is_valid():
            instance = serializer.save()
            file_url = request.build_absolute_uri(instance.file.url)
            session = request.data.get("session")
            if session:
                channel_layer = get_channel_layer()
                async_to_sync(channel_layer.group_send)(
                    f"transfer_{session}",
                    {
                        "type": "file_transfer",
                        "url": file_url,
                        "name": instance.file.name,
                        "id": instance.id,
                    },
                )
            return Response({
                "message": "File uploaded successfully",
                "id": instance.id,
                "file_url": file_url,
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)