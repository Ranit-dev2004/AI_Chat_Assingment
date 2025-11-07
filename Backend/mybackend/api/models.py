# FILE: api/models.py
# (This file is already correct)

from django.db import models

class ChatSession(models.Model):
    user_name = models.CharField(max_length=100)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Session #{self.id} — {self.user_name}"

class ChatMessage(models.Model):
    ROLE_CHOICES = [
        ("user", "User"),
        ("system", "AI"),
    ]
    session = models.ForeignKey(ChatSession, related_name="messages", on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.role}: {self.message[:50]}"