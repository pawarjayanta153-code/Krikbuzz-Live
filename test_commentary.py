import asyncio, os
from unittest.mock import patch, AsyncMock
os.environ["DB"] = ":memory:"
os.environ.pop("GROQ_API_KEY", None)
import server as s

async def test():
    for mark in "+014623W":
        with patch.object(s.random, "choice", return_value=mark):
            s.deliver(True)
        ball = s.state.copy()
        assert ball["result"] in ball["line"] and s.detail(ball) in ball["line"]
        for reply in ["", "SIX 999", "BAC"]:
            with patch.object(s, "model", AsyncMock(return_value=reply)):
                await s.comment(ball)
            assert "999" not in ball["line"]
            assert ball["line"] == s.compose(ball, "BAC" if reply == "BAC" else "ABC")
    assert "Target reached" in s.detail(dict(ball, target=1))
    print("PASS all outcomes, quota fallback, invalid output and target")

asyncio.run(test())
