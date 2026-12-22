"""One authoritative simulator, optional Redis fan-out to read-only WS relays."""
import asyncio
import json
import logging
import os
import time
from contextlib import suppress

URL = os.getenv("REDIS_URL", "").strip()
CHANNEL = os.getenv("MATCH_CHANNEL", "krikbuzz:demo:v1")
RELAY = os.getenv("MATCH_ROLE", "primary") == "relay"
if os.getenv("MATCH_ROLE", "primary") not in ("primary", "relay"):
    raise RuntimeError("MATCH_ROLE must be primary or relay")
if RELAY and not URL:
    raise RuntimeError("Set REDIS_URL on a relay")

outbound = asyncio.Queue(256)
last_ball = 0.0
listeners = 0


def ready():
    return not RELAY or time.monotonic() - last_ball < 7


def publish(payload):
    if URL and not RELAY:
        if outbound.full():
            outbound.get_nowait()
        outbound.put_nowait(payload)


async def produce(redis):
    global listeners
    while True:
        data = await outbound.get()
        listeners = await redis.publish(CHANNEL, data)


async def consume(redis, receive, sync):
    global last_ball
    async with redis.pubsub() as pub:
        await pub.subscribe(CHANNEL)
        async for event in pub.listen():
            if event["type"] == "subscribe":
                # Subscribe first. Deduplicate messages queued during catch-up.
                last_ball = sync()
            elif event["type"] == "message":
                payload = json.loads(event["data"])
                if receive(payload):
                    last_ball = time.monotonic()


async def run(receive, sync, disconnect):
    from redis.asyncio import Redis
    global last_ball, listeners
    while True:
        try:
            async with Redis.from_url(URL, socket_connect_timeout=2,
                                      socket_timeout=6, health_check_interval=10) as client:
                if RELAY:
                    await consume(client, receive, sync)
                else:
                    await produce(client)
        except Exception as error:
            logging.warning("Redis link interrupted (%s)", type(error).__name__)
        last_ball = 0
        listeners = 0
        if RELAY:
            await disconnect()
        await asyncio.sleep(1)


async def lifecycle(app, receive, sync, disconnect):
    if not URL:
        yield
        return
    task = asyncio.create_task(run(receive, sync, disconnect))
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
