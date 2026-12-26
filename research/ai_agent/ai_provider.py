"""Secure configuration for an OpenAI-compatible NVIDIA chat-completions API.

Endpoint and model are configured via GitHub repository variables. API credentials
are passed exclusively through NVIDIA_API_KEY (GitHub Secret). No redirects.
"""
import os
from urllib.parse import urlsplit,urlunsplit

def chat_endpoint(endpoint):
    if not isinstance(endpoint,str) or not endpoint.strip():
        raise ValueError("NVIDIA_API_ENDPOINT is required")
    value=endpoint.strip()
    parts=urlsplit(value)
    if (parts.scheme!="https" or not parts.hostname or
        parts.username is not None or parts.password is not None or
        parts.query or parts.fragment or parts.port is not None and not 1<=parts.port<=65535):
        raise ValueError("NVIDIA_API_ENDPOINT must be an HTTPS URL without credentials, query, or fragment")
    path=parts.path.rstrip("/")
    if not path.endswith("/chat/completions"):
        path+="/chat/completions"
    if "//" in path or len(value)>2048 or len(path)>1024:
        raise ValueError("Invalid NVIDIA_API_ENDPOINT path")
    return urlunsplit(("https",parts.netloc,path,"",""))

def ai_model(model):
    if not isinstance(model,str) or not model.strip() or len(model)>128:
        raise ValueError("NVIDIA_API_MODEL is required (max 128 characters)")
    value=model.strip()
    if any(not(c.isalnum() or c in "._:/-") for c in value):
        raise ValueError("Invalid NVIDIA_API_MODEL")
    return value

def settings(environ=None):
    env=os.environ if environ is None else environ
    key=env.get("NVIDIA_API_KEY","")
    if not isinstance(key,str) or not key or key!=key.strip():
        raise ValueError("NVIDIA_API_KEY is required")
    return chat_endpoint(env.get("NVIDIA_API_ENDPOINT","")),ai_model(env.get("NVIDIA_API_MODEL","")),key

class NoRedirect(__import__("urllib.request",fromlist=["HTTPRedirectHandler"]).HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None
