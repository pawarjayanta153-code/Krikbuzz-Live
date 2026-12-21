import asyncio, os
from unittest.mock import patch, AsyncMock
os.environ["DB"] = ":memory:"
os.environ.pop("GROQ_API_KEY", None)
from aiohttp.test_utils import TestClient, TestServer
import server as s

async def run():
    s.app.cleanup_ctx.clear()
    with patch.object(s.random, "choice", return_value="W"):
        for _ in range(10):
            s.deliver(True)
    async with TestClient(TestServer(s.app)) as client:
        creds = dict(email="demo@example.org", password="local_only_123", name="Demo")
        user = await (await client.post("/api/auth/signup", json=creds)).json()
        async def send(action, **data):
            return await client.post("/api/matches/demo/"+action, json=data,
                                     headers={"Authorization":"Bearer "+user["token"]})
        pick = dict(innings=2, over=1, bucket="0-5")
        assert (await send("predictions", **pick)).status == 200
        assert (await send("predictions", **pick)).status == 409
        with patch.object(s.random, "choice", return_value="0"):
            s.deliver(True)
            assert (await send("predictions", **pick)).status == 409
            for _ in range(5):
                s.deliver(True)
        assert s.q("SELECT points FROM bets").fetchone()[0] == 10
        with patch.object(s.random,"choice",return_value="1"):
            s.deliver(True)
        assert s.next_pick(s.state) == (2,1,1)
        pick.update(innings=1)
        assert (await send("predictions",game=1,**pick)).status == 409
        assert (await send("predictions",game=2,**pick)).status == 200
        with patch.object(s,"key","test"), patch.object(s,"model",AsyncMock(return_value="")) as ai:
            assert (await send("chat",text="Great shot!")).status == 200
            ai.assert_not_awaited()
            assert (await send("chat",text="needs moderation")).status == 503
            ai.return_value="SAFE"
            for _ in range(2):
                assert (await send("chat",text="Hi everyone")).status == 200
            assert ai.await_count == 2
            ai.return_value="BLOCK"
            assert (await send("chat",text="moderation test")).status == 422
            assert (await send("chat",text="Great shot!")).status == 429
            ai.return_value="score"
            assert "can’t" in (await (await send("ask", question="Predict tomorrow's score")).json())["answer"]
        for _ in range(9):
            s.limit_auth(creds["email"])
        assert (await client.post("/api/auth/login",json=creds)).status == 429
    print("PASS first overs, rollover, scoring, moderation outage, cache, limits and refusal")

asyncio.run(run())
