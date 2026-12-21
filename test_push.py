"""No real messages, secrets or production database required."""
import asyncio, os, subprocess, sys, json
from unittest.mock import patch
os.environ["DB"]=":memory:"
os.environ.pop("GROQ_API_KEY",None)
os.environ["VAPID_PRIVATE_KEY"]=subprocess.check_output([sys.executable,"make_push_key.py"],text=True).strip()
os.environ["VAPID_EMAIL"]="ops@example.com"
import server as s
from aiohttp import web
from aiohttp.test_utils import TestServer,TestClient
from requests import Response
p=s.wicket_push

async def test():
    s.app.cleanup_ctx.clear()
    async with TestClient(TestServer(s.app)) as c:
        path="/api/matches/demo/push"
        assert (await c.post(path,json={})).status==401
        key=(await (await c.get(path+"-key")).json())["key"]
        data=dict(endpoint="https://fcm.googleapis.com/fcm/send/test",keys=dict(p256dh=key,auth="A"*22))
        r=await c.post("/api/auth/signup",json=dict(email="push@example.com",password="test-only-123",name="Tester"))
        headers={"Authorization":"Bearer "+(await r.json())["token"]}
        for _ in range(2):
            assert (await c.post(path,headers=headers,json=data)).status==200
        assert p.q("select count(*) from wicket_devices").fetchone()[0]==1
        assert (await c.post(path,headers=headers,json=dict(data,endpoint="https://example.com/bad"))).status==400
        with patch.object(s.random,"choice",return_value="W"):
            s.deliver(True)
        response=Response()
        response.status_code=201
        with patch.object(p.Direct,"post",return_value=response) as post:
            await p.notify(s.state)
            assert post.call_count==1 and post.call_args.kwargs["headers"].get("authorization")
        with patch.object(p,"send",return_value=410):
            await p.notify(s.state)
        assert not p.q("select * from wicket_devices").fetchone()
        p.register("push@example.com",data)
        assert (await c.post(path,headers=headers,json=dict(data,off=True))).status==200
        assert not p.q("select * from wicket_devices").fetchone()
        print("PASS auth, endpoint validation, deduplication, signed push, expiry and opt-out")
asyncio.run(test())
