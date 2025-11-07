# FILE: api/serializers.py

from rest_framework import serializers
from .models import ChatSession, ChatMessage

class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = ["id", "role", "message", "created_at"]

class ChatSessionSerializer(serializers.ModelSerializer):
    messages = ChatMessageSerializer(many=True, read_only=True)
    user = serializers.SerializerMethodField()

    class Meta:
        model = ChatSession
        fields = ["id", "user", "started_at", "ended_at", "is_active", "messages"]

    def get_user(self, obj):
        return {"name": obj.user_name}