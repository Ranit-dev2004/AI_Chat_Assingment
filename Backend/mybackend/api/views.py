# FILE: api/views.py

from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import ChatSession, ChatMessage
from .serializers import ChatSessionSerializer
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import numpy as np
from . import ai_warpper as wrapper 

class ChatAPIView(APIView):
    def get(self, request):
        session_id = request.query_params.get("session_id")

        if session_id:
            try:
                session = ChatSession.objects.get(id=session_id)
                serializer = ChatSessionSerializer(session)
                return Response(serializer.data, status=status.HTTP_200_OK)
            except ChatSession.DoesNotExist:
                return Response({"error": "Session not found"}, status=status.HTTP_404_NOT_FOUND)
        
        else:
            sessions = ChatSession.objects.all().order_by("-started_at")
            serializer = ChatSessionSerializer(sessions, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        user_name = request.data.get("name")
        user_message = request.data.get("message")
        session_id = request.data.get("session_id")
        action = request.data.get("action")
        if action == "end_session":
            if not session_id:
                return Response({"error": "session_id required to end chat"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                session = ChatSession.objects.get(id=session_id, is_active=True)
                session.is_active = False
                session.ended_at = timezone.now() 
                session.save()
                
                return Response({"message": f"Session {session_id} ended successfully."}, status=status.HTTP_200_OK)
            except ChatSession.DoesNotExist:
                return Response({"error": "Active session not found or already closed."}, status=status.HTTP_404_NOT_FOUND)

        if not user_message or not user_name:
            return Response(
                {"error": "Missing 'name' or 'message' in request body"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        if session_id:
            try:
                session = ChatSession.objects.get(id=session_id, is_active=True)
            except ChatSession.DoesNotExist:
                session, created = ChatSession.objects.get_or_create(
                    user_name=user_name,
                    is_active=True,
                    defaults={'user_name': user_name}
                )
        else:
            session, created = ChatSession.objects.get_or_create(
                user_name=user_name,
                is_active=True,
                defaults={'user_name': user_name}
            )

        ChatMessage.objects.create(session=session, role="user", message=user_message)
        ai_reply = wrapper.get_ai_reply(session, user_message) 
        ChatMessage.objects.create(session=session, role="system", message=ai_reply)

        return Response(
            {"reply": {"message": ai_reply, "session_id": session.id}},
            status=status.HTTP_201_CREATED
        )
class AnalyzeView(APIView):
    
    sia = SentimentIntensityAnalyzer()

    def post(self, request):
        session_id = request.data.get("session_id")
        
        if not session_id:
            return Response({"error": "session_id is required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            session = ChatSession.objects.get(id=session_id)
        except ChatSession.DoesNotExist:
            return Response({"error": "Session not found"}, status=status.HTTP_404_NOT_FOUND)

        messages = list(session.messages.all().order_by('created_at'))

        if len(messages) < 2:
            return Response({"error": "Not enough messages to analyze."}, status=status.HTTP_400_BAD_REQUEST)

        message_data = []
        previous_sentiment = 0.0

        for i, msg in enumerate(messages):
            sentiment_scores = self.sia.polarity_scores(msg.message)
            sentiment = sentiment_scores['compound'] 
            
            dependency = 0.0
            sentiment_delta = 0.0 
            
            if i > 0:
                prev_msg_text = messages[i-1].message
                
                dependency = calculate_dependency(msg.message, prev_msg_text)
                
                previous_sentiment = message_data[i-1]['sentiment']
                sentiment_delta = abs(sentiment - previous_sentiment)

            message_data.append({
                "role": msg.role,
                "text": msg.message,
                "sentiment": sentiment,
                "dependency": dependency,
                "sentiment_delta": sentiment_delta,
            })

        all_sentiments = [d['sentiment'] for d in message_data]
        all_dependencies = [d['dependency'] for d in message_data[1:]]
        all_deltas = [d['sentiment_delta'] for d in message_data[1:]]

        mean_sentiment = np.mean(all_sentiments)
        
        chaos_factor = np.mean(all_deltas) / 2.0 
        
        stability_index = 1.0 - chaos_factor
        dependency_strength = np.mean(all_dependencies)

        if mean_sentiment > 0.1:
            conversation_tone = "Positive"
        elif mean_sentiment < -0.1:
            conversation_tone = "Negative"
        else:
            conversation_tone = "Neutral"

        real_analysis_data = {
            "conversation_tone": conversation_tone,
            "mean_sentiment": round(mean_sentiment, 3),
            "dependency_strength": round(dependency_strength, 3),
            "chaos_factor": round(chaos_factor, 3),
            "stability_index": round(stability_index, 3),
            "messages": [
                {
                    "role": d['role'], 
                    "text": d['text'], 
                    "sentiment": round(d['sentiment'], 3), 
                    "dependency": round(d['dependency'], 3)
                }
                for d in message_data
            ]
        }
        
        return Response({"analysis": real_analysis_data}, status=status.HTTP_200_OK)