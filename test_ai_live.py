"""Opt-in test of a private local Ollama instance. Never sends data to Groq."""
import os,asyncio,time
from unittest.mock import patch
os.environ.update(DB=":memory:",GROQ_API_KEY="",REDIS_URL="",MATCH_ROLE="primary",VAPID_PRIVATE_KEY="")
from aiohttp.test_utils import TestClient,TestServer
import server as s

async def run():
    if not s.match_ai.URL:
        print("SKIP set OLLAMA_URL and OLLAMA_MODEL for this separate integration test")
        return
    s.app.cleanup_ctx.clear()
    async with TestClient(TestServer(s.app)) as client:
        for mark in "40W6+":
            with patch.object(s.random,"choice",return_value=mark):
                s.deliver(True)
            start=time.monotonic()
            await s.comment(s.deepcopy(s.state))
            assert s.state["commentarySource"]=="ollama", "Warm up the model and check inference time"
            print(round(time.monotonic()-start,2), s.state["line"])
        creds=dict(email="test@example.org",password="only-test-user",name="Test fan")
        token=(await (await client.post("/api/auth/signup",json=creds)).json())["token"]
        async def post(action,**data):
            return await client.post("/api/matches/demo/"+action,json=data,headers={"Authorization":"Bearer "+token})
        for message,expected in [("Amazing match today",200),("I hate you, you are worthless",422),
                                 ("Nice bowling today",200),("छान खेळलात",200),("बहुत अच्छा खेला",200)]:
            status=(await post("chat",text=message)).status
            print(message,status)
            assert status == expected
        for question,expected in [("Current score","11/1"),("Who is the top scorer?","Kohli"),("Predict tomorrow","can’t")]:
            result=await (await post("ask",question=question)).json()
            print(result)
            assert expected in result["answer"]
        with patch.object(s.match_ai,"URL","http://127.0.0.1:1"):
            with patch.object(s.random,"choice",return_value="1"):
                s.deliver(True)
            await s.comment(s.deepcopy(s.state))
            assert s.state["commentarySource"]=="local-bigram"
            try:
                await s.moderate("A new custom message")
            except s.web.HTTPServiceUnavailable:
                pass
            else:
                raise AssertionError("No moderation available")
            await s.moderate("Well bowled!")
        print("PASS real commentary, sample moderation, grounded questions and provider outage")

if __name__=="__main__":
    asyncio.run(run())
