# consumer.py
import json
from channels.generic.websocket import AsyncWebsocketConsumer


class TransferConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.session = self.scope['url_route']['kwargs']['session']
        self.room = f"transfer_{self.session}"

        await self.channel_layer.group_add(self.room, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        if text_data is None:
            return
        data = json.loads(text_data)

        if data.get("type") == "file":
            await self.channel_layer.group_send(
                self.room,
                {
                    "type": "file_transfer",
                    "url": data.get("url")
                }
            )

    async def file_transfer(self, event):
        await self.send(text_data=json.dumps(event))