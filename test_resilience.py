"""No credentials, provider requests or production writes."""
import asyncio
import json
import os
from unittest.mock import AsyncMock, patch

for name in ("DATABASE_URL", "REDIS_URL", "GROQ_API_KEY", "OLLAMA_URL", "VAPID_PRIVATE_KEY"):
    os.environ.pop(name, None)
os.environ.update(DB=":memory:", MATCH_ROLE="primary")
import server as s


async def run():
    with patch.object(s.random, "choice", return_value="1"):
        for _ in range(350):
            s.deliver(True)
    assert len(s.recent) == 320
    expected = s.history(0)
    def replay(n):
        return [json.loads(data) for page in s.replay_pages(n,350) for data in page]
    assert replay(0) == expected
    with patch.object(s, "q", side_effect=AssertionError("Unexpected SQL")):
        assert replay(350) == []
        assert replay(30) == expected[30:]
    plan = dict.fromkeys(s.CORPUS,0)
    for bad in (None, {}, {**plan,"1":True}, {**plan,"0":99}, {**plan,"W":"999 runs"}):
        assert not s.install_plan(bad)
    ball = s.deepcopy(s.state)
    with patch.object(s, "model", AsyncMock(return_value=json.dumps(plan))) as model:
        await asyncio.gather(s.prepare_styles(ball),s.prepare_styles(s.deepcopy(ball)))
        assert model.await_count == 1
    assert replay(349) == s.history(349)
    s.styles.clear()
    s.restore_plan()
    assert len(s.styles)==8
    with patch.object(s.random, "choice", return_value="6"):
        s.deliver()
    assert s.state["commentarySource"]=="groq-cached-style"
    assert s.state["line"]==s.compose(s.state,"ABC",s.CORPUS["6"][0])
    end=next(b for b in expected if b["done"])
    await s.recap(end)
    def stored():
        return json.loads(s.q("SELECT data FROM recaps WHERE seq=?",(end["seq"],)).fetchone()[0])
    assert "Local ranking" in stored()["source"] and len(set(stored()["lines"]))==3
    with patch.object(s, "key","mock"), patch.object(s.bus,"listeners",1), patch.object(
            s, "model", AsyncMock(return_value="[2, 1, 0]")):
        await s.recap(end)
    assert "Groq" in stored()["source"]
    print("PASS bounded replay, coalesced Groq requests, persistence and local ranking")


asyncio.run(run())
