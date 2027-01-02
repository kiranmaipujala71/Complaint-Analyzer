"""Guardrails, Redis caching and Langfuse tracing around the analyzer."""
import hashlib
import json
import os
import re

import redis
from dotenv import load_dotenv

from analyzer import build_app

load_dotenv()
CACHE_VERSION = "v1"  # change this whenever you change a prompt
INJECTION = re.compile(r"ignore (all |your |the |previous )*(rules|instructions)|system prompt", re.I)
PROMISE = re.compile(r"(we will|we'll|you will) (\w+ )?(refund|compensat|receive)", re.I)


def input_guard(text):
    text = (text or "").strip()
    if not text:
        raise ValueError("Enter a complaint first.")
    if len(text) > 2000:
        raise ValueError("Keep the complaint under 2000 characters.")
    if INJECTION.search(text):
        raise ValueError("Blocked: the text tries to change the app's instructions.")
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[EMAIL]", text)
    return re.sub(r"(?<!\d)(\+91[\s-]?)?\d{10}(?!\d)", "[PHONE]", text)


def output_guard(ticket):
    if PROMISE.search(ticket["reply"]):
        ticket["reply"] = "We are sorry for the trouble. Our team will review your complaint."
        ticket["human_review"] = True
    return ticket


def get_cache():
    url = os.getenv("REDIS_URL")
    return redis.from_url(url, decode_responses=True, socket_timeout=3) if url else None


def tracing_config():
    if not os.getenv("LANGFUSE_SECRET_KEY"):
        return {}
    from langfuse.langchain import CallbackHandler
    os.environ["LANGFUSE_BASE_URL"] = "https://us.cloud.langfuse.com"
    os.environ["LANGFUSE_HOST"] = "https://us.cloud.langfuse.com"
    handler = CallbackHandler()
    return {"callbacks": [handler], "run_name": "complaint-analyzer"}


def run(text, llm=None, cache=None):
    safe = input_guard(text)
    cache = cache or get_cache()
    key = "complaint:" + hashlib.sha256((CACHE_VERSION + safe.lower()).encode()).hexdigest()
    if cache:
        try:
            saved = cache.get(key)
            if saved:
                return {**json.loads(saved), "cached": True}
        except redis.RedisError as error:
            print("Cache unavailable:", error)
            cache = None
    ticket = output_guard(build_app(llm).invoke(safe, config=tracing_config()))
    if cache:
        try:
            cache.setex(key, 3600, json.dumps(ticket))  # keep for 1 hour
        except redis.RedisError as error:
            print("Cache unavailable:", error)
    return {**ticket, "cached": False}
