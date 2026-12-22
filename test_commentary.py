"""Every outcome, including fallback and late AI responses."""
import asyncio, os, json
from unittest.mock import patch, AsyncMock
os.environ["DB"] = ":memory:"
os.environ.pop("GROQ_API_KEY", None)
os.environ.pop("OLLAMA_URL", None)
import server as s

async def test():
    for mark in "+014623W":
        with patch.object(s.random, "choice", return_value=mark):
            s.deliver(True)
        ball = s.deepcopy(s.state)
        assert s.local_phrase(ball) in ball["line"] and s.detail(ball) in ball["line"]
        original = ball["line"]
        valid = s.compose(ball, "BAC", s.CORPUS[mark][0])
        good = json.dumps(dict(order="BAC", phrase=s.CORPUS[mark][0], context="detail"))
        for reply in ["", "SIX 999", good.replace("detail","999"), good]:
            with patch.object(s, "model", AsyncMock(return_value=reply)):
                await s.comment(ball)
            assert ball["line"] == (valid if reply == good else original)
            assert s.history(ball["seq"]-1)[0]["line"] == ball["line"]
    assert "Target reached" in s.detail(dict(ball, target=1))
    gate = asyncio.Event()
    async def slow(prompt, data, **kwargs):
        await gate.wait()
        return good
    with patch.object(s, "model", slow):
        task = asyncio.create_task(s.comment(ball))
        await asyncio.sleep(0)
        s.deliver(True)
        newest = s.deepcopy(s.state)
        gate.set()
        await task
        assert s.state == newest
    print("PASS all outcomes, quota fallback, invalid output, late responses and target")

asyncio.run(test())
