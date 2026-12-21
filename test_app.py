import os, asyncio, time

os.environ["DB"] = ":memory:"
os.environ.pop("GROQ_API_KEY", None)
from aiohttp.test_utils import TestClient, TestServer
import server as s


async def check():
    async with TestClient(TestServer(s.app)) as c:
        assert (await c.get("/api/health")).status == 200
        creds = dict(email="fan@example.com", password="testing123", name="Fan")
        await c.post("/api/auth/signup", json=creds)
        token = (await (await c.post("/api/auth/login", json=creds)).json())["token"]

        async def post(path, **data):
            return await c.post(
                "/api/matches/demo/" + path,
                json=data,
                headers={"Authorization": "Bearer " + token},
            )

        assert (await post("simulate")).status == 403
        assert (await post("chat", text="idiot")).status == 422
        assert (await post("chat", text="Hello")).status == 200
        assert (await post("ask", question="Who is the top scorer?")).status == 200
        for status in (200, 409):
            assert (
                await post(
                    "predictions",
                    over=s.state["over"] + 1,
                    innings=s.state["innings"],
                    bucket="0-5",
                )
            ).status == status
        n = s.state["seq"]
        sockets = await asyncio.gather(
            *(c.ws_connect("/ws?matchId=demo&since=" + str(n)) for _ in range(50))
        )
        events = await asyncio.gather(*(w.receive_json(timeout=4) for w in sockets))
        assert all(
            x["seq"] == n + 1 and time.time() - x["timestamp"] < 1 for x in events
        )
        print("50 clients, seconds:", time.time() - events[0]["timestamp"])
        w = await c.ws_connect("/ws?matchId=demo&since=" + str(n - 2))
        assert [(await w.receive_json())["seq"] for _ in range(3)] == [n - 1, n, n + 1]
        await asyncio.gather(*(a.close() for a in sockets + [w]))
        assert [s.points(5, b) for b in s.buckets] == [10, 3, 0]


asyncio.run(check())
