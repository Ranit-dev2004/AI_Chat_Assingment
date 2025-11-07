import os
import re 
from openai import OpenAI
from typing import List, Dict
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer

client = OpenAI(
    api_key="sk-lmstudio-local",
    base_url="http://192.168.56.1:1234/v1",
)

SYSTEM_PROMPT = "You are a helpful and concise chat assistant. Keep your responses brief unless asked otherwise."
MAX_MESSAGES_FOR_CONTEXT = 10
TOP_K = 5

def semantic_search(query: str, messages: List, top_k: int = TOP_K) -> List:
    """
    Returns the top_k messages from 'messages' that are most semantically similar to 'query'.
    Uses simple TF-IDF + cosine similarity.
    """
    if not messages:
        return []

    corpus = [msg.message for msg in messages]
    vectorizer = TfidfVectorizer().fit(corpus + [query])
    vectors = vectorizer.transform(corpus + [query]).toarray()

    query_vec = vectors[-1].reshape(1, -1)
    corpus_vecs = vectors[:-1]

    sims = cosine_similarity(query_vec, corpus_vecs)[0]
    top_indices = sims.argsort()[::-1][:top_k]

    return [messages[i] for i in top_indices if sims[i] > 0.0]
def get_conversation_history(session, semantic_query: str = None) -> List[Dict[str, str]]:
    """
    Retrieves and formats previous messages.
    If semantic_query is provided, only returns the top relevant messages.
    """
    from .models import ChatMessage 
    
    messages = list(session.messages.order_by("-created_at")[:MAX_MESSAGES_FOR_CONTEXT])
    messages = messages[::-1] 

    if semantic_query:
        messages = semantic_search(semantic_query, messages)

    history = []
    for msg in messages:
        role = "assistant" if msg.role == "system" else "user"
        history.append({"role": role, "content": msg.message})

    return history

def clean_model_response(response_text: str) -> str:
    """
    Strips <think>...</think> blocks from the model's response.
    """
    cleaned_text = re.sub(r'<think>.*?</think>', '', response_text, flags=re.DOTALL)
    
    return cleaned_text.strip()

def get_ai_reply(session, new_user_message: str) -> str:
    """
    Generates a reply using LM Studio local model with semantic search context.
    """
    relevant_history = get_conversation_history(session, semantic_query=new_user_message)

    relevant_history.append({"role": "user", "content": new_user_message})

    messages_payload = [{"role": "system", "content": SYSTEM_PROMPT}] + relevant_history

    LMSTUDIO_MODEL_NAME = "qwen/qwen3-8b"

    try:
        completion = client.chat.completions.create(
            model=LMSTUDIO_MODEL_NAME,
            messages=messages_payload,
            temperature=0.7,
        )

        if (completion and
            completion.choices and
            len(completion.choices) > 0 and
            completion.choices[0].message and
            completion.choices[0].message.content):

            raw_response = completion.choices[0].message.content
            cleaned_response = clean_model_response(raw_response)
            return cleaned_response

        print("LM Studio returned a response object, but no message content was found.")
        return "The AI generated an empty response. Please check your LM Studio model's output."

    except Exception as e:
        print(f"LM Studio API Error: {e}")
        return "Sorry, I'm having trouble connecting to the local Qwen model. Is LM Studio running?"
