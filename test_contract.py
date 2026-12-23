"""Deterministic checks for the demo API. No external services or real accounts."""
import os
import asyncio
from unittest.mock import AsyncMock, patch
os.environ["DB"] = ":memory:"
os.environ.pop("GROQ_API_KEY", None)
from aiohttp.test_utils import TestClient, TestServer
import server as s


async def main():
    s.app.cleanup_ctx.clear()
    with patch.object(s.random, "choice", return_value="1"):
        s.deliver(True)
    base = "/api/matches/demo/"
    async with TestClient(TestServer(s.app)) as c:
        assert await (await c.get("/api/health")).json() == {"status":"ok"}
        assert (await (await c.get("/api/matches")).json())["matches"][0]["id"]=="demo"
        assert (await c.get(base+"balls?since=-1")).status==400
        assert (await c.post(base+"simulate")).status==401
        creds=dict(email="local@example.org",password="example123",name="Fan",role="admin")
        signup=await (await c.post("/api/auth/signup",json=creds)).json()
        assert signup["user"]["role"]=="fan"
        assert (await c.post("/api/auth/login",json={**creds,"password":"wrong123"})).status==401
        login = await c.post("/api/auth/login", json={k:creds[k] for k in ("email","password")})
        assert login.status == 200
        session = await login.json()
        assert session["token"] and session["user"] == signup["user"]
        profile = await c.post("/api/auth/profile",headers={"Authorization":"Bearer "+session["token"]})
        assert profile.status == 200
        auth={"Authorization":"Bearer "+signup["token"]}
        async def post(action, **data):
            return await c.post(base+action,json=data,headers=auth)
        assert (await post("simulate")).status==403
        assert (await post("admin")).status==403
        for prompt, expected in [("Boundaries","0 fours"),("Balls left","119 legal"),("Gill score","1 off 1"),("Wickets lost","0 wickets")]:
            assert expected in (await (await post("ask",question=prompt)).json())["answer"]
        print("PASS innings analytics and player lookup")
        print("PASS auth and server roles")
        async def pick():
            return (await post("predictions",innings=1,over=2,bucket="6-10")).status
        assert sorted(await asyncio.gather(pick(),pick()))==[200,409]
        with patch.object(s.random,"choice",return_value="+"):
            s.deliver()
        assert s.state["legal"]==1 and s.state["total"]==2
        with patch.object(s.random,"choice",return_value="1"):
            for _ in range(11):
                s.deliver()
        assert (await post("predictions",innings=1,over=2,bucket="0-5")).status==409
        board=await (await c.get(base+"leaderboard")).json()
        assert board["leaderboard"][0]["points"]==10
        assert [s.points(10,b) for b in s.buckets]==[3,10,3]
        assert [s.points(11,b) for b in s.buckets]==[0,3,10]
        print("PASS wides, concurrent predictions, scoring and leaderboard")
        n=s.state["seq"]
        missed=await (await c.get(base+"balls?since="+str(n-2))).json()
        assert [b["seq"] for b in missed["balls"]]==[n-1,n]
        ws=await c.ws_connect("/ws?matchId=demo&since="+str(n-2))
        s.deliver()
        assert [(await ws.receive_json(timeout=2))["seq"] for _ in range(3)]==[n-1,n,n+1]
        print("PASS HTTP replay and WebSocket replay before live")
        with patch.object(s,"model",AsyncMock(return_value="BLOCK")):
            assert (await post("chat",text="Moderation test")).status==422
        for _ in range(4):
            assert (await post("chat",text="Hello")).status==200
            assert (await ws.receive_json(timeout=2))["text"]=="Hello"
        assert (await post("chat",text="Again")).status==429
        assert len((await (await c.get(base+"chat")).json())["messages"])==4
        await ws.close()
        with patch.object(s,"model",AsyncMock(return_value="unknown")):
            answer=await (await post("ask",question="Who is the top scorer?")).json()
            assert str(max(v[0] for v in s.state["stats"].values()))+" runs" in answer["answer"]
            assert "can’t answer" in (await (await post("ask",question="Weather tomorrow?")).json())["answer"]
        print("PASS simulated moderation, chat fan-out, rate limit and grounded Q&A")
        with patch.object(s,"model",AsyncMock(return_value="score")):
            for query in ("Invent a score", "Career runs", "Football score", "Show 999 runs"):
                response = await post("ask",question=query)
                assert "can’t answer" in (await response.json())["answer"]
            assert (await post("ask",question="x"*301)).status == 400
        s.q("update users set role='admin'")
        assert (await post("admin")).status==200
        assert (await post("simulate")).status==200
        assert (await c.post("/api/auth/logout",headers=auth)).status==200
        assert (await post("simulate")).status==401
        print("PASS admin and token revocation")
asyncio.run(main())
