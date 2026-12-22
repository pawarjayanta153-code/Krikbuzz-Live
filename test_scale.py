"""Isolated integration test. Requires redis-server on PATH and node + npm ci."""
import asyncio, os, sys, time, socket, subprocess, tempfile, shutil
from pathlib import Path
import aiohttp

def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        return s.getsockname()[1]


async def test(folder, children, database=None):
    ports = set()
    while len(ports)<4:
        ports.add(port())
    r,p,w,g = ports
    env = {k:v for k,v in os.environ.items() if k not in (
        "DATABASE_URL","GROQ_API_KEY","VAPID_PRIVATE_KEY","OLLAMA_URL","VAPID_EMAIL")}
    env.update(DB=str(Path(folder)/"test.db"),REDIS_URL=f"redis://127.0.0.1:{r}",
               BACKEND_URL=f"http://127.0.0.1:{p}",WS_RELAY_URL=f"http://127.0.0.1:{w}",
               MATCH_CHANNEL="test-"+str(r))
    if database:
        env["DATABASE_URL"]=database
    def spawn(*args, **settings):
        child=subprocess.Popen(args,env={**env,**settings},stdout=subprocess.DEVNULL)
        children.append(child)
        return child
    exe = shutil.which("redis-server")
    if not exe:
        raise RuntimeError("Install redis-server, or use WSL with Redis installed.")
    redis=spawn(exe,"--bind","127.0.0.1","--port",str(r),"--dir",folder,"--save","")
    async with aiohttp.ClientSession() as c:
        async def wait(n):
            for _ in range(100):
                try:
                    async with c.get(f"http://127.0.0.1:{n}/api/health",timeout=2) as res:
                        if res.status==200: return
                except (aiohttp.ClientError, asyncio.TimeoutError): pass
                await asyncio.sleep(.15)
            raise RuntimeError(f"Startup failed {n}")
        async def connect(n,seq):
            return await c.ws_connect(f"http://127.0.0.1:{n}/ws?matchId=demo&since={seq}")
        async def receive(ws, kind="ball"):
            while True:
                event=await ws.receive_json(timeout=9)
                if event["type"]==kind: return event
        spawn(sys.executable,"server.py",PORT=str(p),MATCH_ROLE="primary")
        await wait(p)
        spawn(sys.executable,"server.py",PORT=str(w),MATCH_ROLE="relay")
        await wait(w)
        spawn("node","--input-type=module","-e",
              f"import s from './api/gateway.js';s.listen({g},'127.0.0.1')",MATCH_ROLE="primary")
        await wait(g)
        base=f"http://127.0.0.1:{g}/api/"
        async with c.get(base+"matches") as res:
            seq=(await res.json())["matches"][0]["score"]["seq"]
        clients=await asyncio.gather(*(connect(n,seq) for n in [p]*25+[w]*25))
        routed=await asyncio.gather(*(connect(g,seq) for _ in range(8)))
        all_ws=clients+routed
        async def compare(n):
            balls=await asyncio.gather(*(receive(ws) for ws in all_ws))
            assert all(b["seq"]==n and b==balls[0] for b in balls)
            lag=time.time()-balls[0]["timestamp"]
            print("same delivery",n,"max seconds",round(lag,3),flush=True)
            assert lag<1
        for _ in range(3):
            seq+=1
            await compare(seq)
        async with c.post(base+"auth/signup",json=dict(name="Demo",email="scale@example.org",password="testing123")) as res:
            token=(await res.json())["token"]
        async with c.post(base+"matches/demo/chat",json={"text":"Great shot!"},
                          headers={"Authorization":"Bearer "+token}) as res:
            assert res.status==200
        chat=await asyncio.gather(*(receive(ws,"chat") for ws in all_ws))
        assert all(m["text"]=="Great shot!" for m in chat)
        print("PASS 25 primary + 25 relay + 8 gateway, identical scores and chat")
        await clients[-1].close()
        check=await connect(w,seq-2)
        assert [(await receive(check))["seq"] for _ in range(2)]==[seq-1,seq]
        await check.close()
        redis.terminate()
        await asyncio.to_thread(redis.wait,5)
        for _ in range(2):
            seq+=1
            events=await asyncio.gather(*(receive(ws) for ws in routed))
            assert all(b["seq"]==seq for b in events)
        print("PASS Redis shutdown, gateway continuity and relay replay")
        await asyncio.gather(*(ws.close() for ws in all_ws))


def main(database=None):
    with tempfile.TemporaryDirectory() as folder:
        children=[]
        try:
            asyncio.run(test(folder,children,database))
        finally:
            for child in reversed(children):
                if child.poll() is None: child.terminate()
            for child in children:
                try: child.wait(4)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()

if __name__ == "__main__":
    main()
