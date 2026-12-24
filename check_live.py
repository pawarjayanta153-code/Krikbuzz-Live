"""Read-only contract test. Run with a synchronized system clock."""
import asyncio
import argparse
import time
from aiohttp import ClientSession


async def check(url, count=12):
    async with ClientSession(trust_env=True,raise_for_status=True) as c:
        async def get(path):
            async with c.get(url + path) as response:
                return await response.json()

        async def connect(seq):
            return await c.ws_connect(url.replace('http', 'ws', 1)
                                      + f'/ws?matchId=demo&since={seq}')

        async def ball(ws):
            while True:
                event = await ws.receive_json(timeout=8)
                if event.get('type') == 'ball':
                    return event, time.time()

        assert (await get('/api/health'))['status'] == 'ok'
        score = next(m['score'] for m in (await get('/api/matches'))['matches']
                     if m['id'] == 'demo')
        n = score['seq']
        sockets = await asyncio.gather(*(connect(n) for _ in range(50)))
        ready = time.time()
        start = n
        delays = []
        fields = ('seq','game','innings','overs','total','wickets','mark','timestamp')
        try:
            async def read_client(ws):
                seen=[]
                expected = start + 1
                while len(seen)<count:
                    event,t=await ball(ws)
                    assert type(event["seq"]) is int and event["seq"] == expected, (expected,event["seq"])
                    expected += 1
                    if event["timestamp"]>=ready:
                        seen.append((tuple(event[k] for k in fields),t-event["timestamp"]))
                return seen
            rows=await asyncio.gather(*(read_client(ws) for ws in sockets),return_exceptions=True)
            good=[x for x in rows if isinstance(x,list)]
            for i,row in enumerate(rows):
                if isinstance(row,Exception):
                    print("Client",i+1,"failed",type(row).__name__)
            print("Complete clients",len(good),"errors",[type(x).__name__ for x in rows if isinstance(x,Exception)])
            assert len(good)==50
            for batch in zip(*good):
                assert len(set(item[0] for item in batch))==1
                seq=batch[0][0][0]
                if delays: assert seq==n+1
                n=seq
                print("Ball",seq,"max seconds",round(max(t for _,t in batch), 4))
                delays.extend(x[1] for x in batch)
            print("Deliveries",len(delays),"max",max(delays),"late",sum(t>=1 for t in delays))
            stamps = [event[-1] for event,_ in good[0]]
            gap = max(b-a for a,b in zip(stamps,stamps[1:]))
            print("Longest ball interval",gap)
            await sockets[0].close()
            missed = []
            for _ in range(2):
                event, _ = await asyncio.wait_for(ball(sockets[1]), 10)
                missed.append(event['seq'])
            assert missed == [n+1, n+2]
            sockets[0] = await connect(n)
            replay = [(await ball(sockets[0]))[0]['seq'] for _ in missed]
            stored = (await get(f'/api/matches/demo/balls?since={n}'))['balls']
            assert replay == missed == [item['seq'] for item in stored[:2]]
            assert (await ball(sockets[0]))[0]['seq'] == n+3
            print('PASS HTTP and WebSocket replay before next ball')
            assert gap <= 3, "Simulator interval exceeded 3 seconds"
            assert all(0 <= lag < 1 for lag in delays), 'Latency target missed or clocks differ'
            print(f'PASS 50 clients, {count} live balls under one second')
        finally:
            await asyncio.gather(*(w.close() for w in sockets))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--balls", type=int, default=12, help="Live deliveries per client (2 to 120)")
    args = parser.parse_args()
    if not 2 <= args.balls <= 120:
        parser.error("--balls must be between 2 and 120")
    if not __debug__:
        parser.error("Run without -O so verification assertions are active")
    asyncio.run(check(args.url.rstrip('/'), args.balls))
