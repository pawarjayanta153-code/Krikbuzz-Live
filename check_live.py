"""Run against your own deployed service. No login or writes."""
import asyncio, sys, time
from aiohttp import ClientSession

async def check(url):
    async with ClientSession(raise_for_status=True) as c:
        async def get(path):
            async with c.get(url+path) as r:
                return await r.json()
        assert (await get('/api/health'))['status']=='ok'
        matches=(await get('/api/matches'))['matches']
        n=next(m['score']['seq'] for m in matches if m['id']=='demo')
        async def connect(seq):
            return await c.ws_connect(url.replace('http','ws',1)+f'/ws?matchId=demo&since={seq}')
        async def ball(ws):
            while True:
                event=await ws.receive_json(timeout=8)
                if event.get('type')=='ball':
                    return event
        sockets=await asyncio.gather(*(connect(n) for _ in range(50)))
        try:
            for i in range(1,4):
                events=await asyncio.gather(*(ball(w) for w in sockets))
                assert all(e['seq']==n+i for e in events)
                lag=time.time()-events[0]['timestamp']
                print(f"50 clients received seq {n+i}. Estimated max delay {lag:.3f}s")
                if not 0<=lag<1:
                    print("Check clock synchronization and delivery latency.")
                if i==1:
                    await sockets[0].close()
                    sockets[0]=await connect(n-1)
                    assert [(await ball(sockets[0]))['seq'] for _ in range(2)]==[n,n+1]
            print('PASS sequence and reconnect replay')
        finally:
            await asyncio.gather(*(w.close() for w in sockets))

if __name__=='__main__':
    asyncio.run(check(sys.argv[1].rstrip('/')))
