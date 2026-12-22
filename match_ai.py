"""Optional private Ollama. No API tokens, user identity or database access."""
import os
import asyncio
import json
import time
from aiohttp import ClientSession

URL = os.getenv("OLLAMA_URL", "").strip().rstrip("/")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
pause_until = 0
slots = asyncio.Semaphore(3)


async def generate(task, facts, fields, timeout=5.0):
    global pause_until
    if not URL or time.monotonic() < pause_until or slots.locked():
        return None
    schema = dict(type="object", additionalProperties=False, required=list(fields),
                  properties={k: dict(type="string", enum=v) for k,v in fields.items()})
    try:
        async with slots, ClientSession() as session:
            async with session.post(URL+"/api/generate", allow_redirects=False,
                    json=dict(model=MODEL, stream=False, format=schema, system=task,
                              prompt=json.dumps(facts, ensure_ascii=False),
                              options=dict(temperature=0, num_predict=72, num_thread=2)),
                    timeout=timeout) as res:
                res.raise_for_status()
                data = json.loads((await res.json())["response"])
                if (isinstance(data,dict) and data.keys()==fields.keys()
                        and all(data[k] in choices for k, choices in fields.items())):
                    return data
    except Exception:
        pause_until = time.monotonic()+5
    return None
