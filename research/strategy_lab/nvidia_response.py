"""Strict but format-tolerant parser for NVIDIA OpenAI-compatible chat replies.

Only the final assistant content is considered. Reasoning traces, tool calls,
untrusted external code and free-form answers are never executed or accepted.
"""
import json
import re

def _candidate_json(text):
    if not isinstance(text,str) or len(text)>65536:
        raise ValueError("Missing or oversized assistant content")
    value=text.strip()
    if value.startswith("```"):
        match=re.fullmatch(r"```(?:json)?\s*([\s\S]*?)\s*```",value,re.I)
        if not match:raise ValueError("Malformed fenced response")
        value=match.group(1)
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        # Some NVIDIA reasoning-capable models put non-executable prose
        # before their final JSON. Accept only one unambiguous JSON object.
        decoder=json.JSONDecoder()
        candidates=[]
        for index,ch in enumerate(value):
            if ch!="{":continue
            try:
                obj,end=decoder.raw_decode(value,index)
            except json.JSONDecodeError:
                continue
            if isinstance(obj,dict) and set(obj)=={"candidate","hypothesis","reason"}:
                candidates.append((obj,index,end))
                if len(candidates)>1:break
        if len(candidates)!=1:
            raise ValueError("No unique schema-matching JSON object")
        return candidates[0][0]

def parse_nvidia_choice(body,key):
    if not isinstance(body,dict):
        raise ValueError("Invalid chat response envelope")
    choices=body.get("choices")
    if not isinstance(choices,list) or not choices or not isinstance(choices[0],dict):
        raise ValueError("Chat response missing choices")
    choice=choices[0]
    message=choice.get("message")
    if not isinstance(message,dict) or message.get("tool_calls"):
        raise ValueError("Invalid final assistant message")
    content=message.get("content")
    if isinstance(content,list):
        if not content or any(not isinstance(part,dict) or
            part.get("type") not in ("text","output_text") or
            not isinstance(part.get("text"),str) for part in content):
            raise ValueError("Unsafe mixed assistant content")
        content="\n".join(part["text"] for part in content)
    if not isinstance(content,str) or not content.strip() or key in content:
        raise ValueError("Empty or unsafe assistant content")
    obj=_candidate_json(content)
    if not isinstance(obj,dict) or set(obj)!={"candidate","hypothesis","reason"}:
        raise ValueError("Unexpected model proposal schema")
    return obj
