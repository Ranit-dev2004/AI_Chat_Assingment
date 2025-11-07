# FILE: api/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('chat/', views.ChatAPIView.as_view(), name='chat'),
    
    path('chat/analyze/', views.AnalyzeView.as_view(), name='chat-analyze'),
]