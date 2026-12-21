"""Read-only contract test. Run with a synchronized system clock."""
import asyncio
import sys
import time
from aiohttp import ClientSession


async def check(url):
    async with ClientSession(raise_for_status=True) as c:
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
        live = 0
        delays = []
        fields = ('seq','game','innings','overs','total','wickets','mark','timestamp')
        try:
            for _ in range(60):
                events = await asyncio.wait_for(
                    asyncio.gather(*(ball(ws) for ws in sockets)), timeout=10)
                n += 1
                first = events[0][0]
                assert first['seq'] == n and type(first['seq']) is int
                assert all(all(event[k] == first[k] for k in fields) for event, _ in events)
                if first['timestamp'] < ready:
                    print(f'Initial replay {n}')
                    continue
                live += 1
                lag = max(t - event['timestamp'] for event, t in events)
                delays.append(lag)
                print(f'{n} | 50 identical scores | max delay {lag:.3f}s')
                if live == 7:
                    break
            assert live == 7, 'No full live sample. Check clock sync and startup delay.'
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
            assert all(0 <= lag < 1 for lag in delays), 'Latency target missed or clocks differ'
            print('PASS 50 clients, seven live balls under one second')
        finally:
            await asyncio.gather(*(w.close() for w in sockets))


if __name__ == '__main__':
    asyncio.run(check(sys.argv[1].rstrip('/')))
