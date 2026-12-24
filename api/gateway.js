import http from 'node:http'
import {WebSocketServer,WebSocket} from 'ws'

const origin=new URL(process.env.BACKEND_URL).origin
 const relay=process.env.WS_RELAY_URL
 let relayOrigin
 try {
  const parsed=new URL(relay)
  if(['https:','http:'].includes(parsed.protocol) && parsed.origin!==origin)relayOrigin=parsed.origin
 } catch { /* optional relay unavailable */ }

// Never hold a new fan behind a cold relay health check.
let checking=false, nextProbe=0, healthyUntil=0
function probeRelay(){
 if(!relayOrigin || checking || Date.now()<nextProbe)return
 checking=true
 nextProbe=Date.now()+5000
 fetch(relayOrigin+'/api/health',{redirect:'error',signal:AbortSignal.timeout(900)})
  .then(async r=>{
   healthyUntil=r.ok && (await r.json()).status==='ok' ? Date.now()+20000 : 0
  })
  .catch(()=>{healthyUntil=0})
  .finally(()=>{checking=false})
}
const server=http.createServer(async(req,res)=>{
 try{
  const url=new URL(req.url,'http://localhost')
  if(req.method==='GET' && ['/','/sw.js','/icon.svg','/manifest.webmanifest'].includes(url.pathname)){
   const asset=await fetch(origin+url.pathname,{redirect:'error',signal:AbortSignal.timeout(15000)})
   res.writeHead(asset.status,{'Content-Type':asset.headers.get('content-type')||'text/plain','Cache-Control':'no-cache'})
   res.end(Buffer.from(await asset.arrayBuffer()))
   return
  }
  const route=url.pathname==='/api/gateway'?url.searchParams.get('route'):url.pathname.slice(5)
  if(!route || !/^[a-z0-9/-]+$/i.test(route)|| !['GET','POST'].includes(req.method))return res.writeHead(400).end()
  url.searchParams.delete('route')
  if(route==='health'||route==='matches')probeRelay()
  const headers={'Content-Type':'application/json'}
  if(req.headers.authorization)headers.Authorization=req.headers.authorization
  const request=()=>fetch(origin+'/api/'+route+url.search,{
   method:req.method,headers,redirect:'error',signal:AbortSignal.timeout(25000),
   ...(req.method==='POST'?{body:req,duplex:'half'}:{})
  })
  let reply
  const stop=Date.now()+18000
  for(let i=0; ;i++){
   try { reply=await request() }
   catch(err){ if(req.method!=='GET'||Date.now()>=stop||i>=4) throw err }
   if(req.method!=='GET'||(reply && ![502,503,504].includes(reply.status))||Date.now()>=stop||i>=4) break
   await reply?.body?.cancel()
   reply=undefined
   await new Promise(resolve=>setTimeout(resolve,500*2**i+Math.random()*300))
  }
  res.writeHead(reply.status,{'Content-Type':reply.headers.get('content-type')||'application/json','Cache-Control':'no-store'})
  for await(const chunk of reply.body)res.write(chunk)
  res.end()
 }catch{if(!res.headersSent)res.writeHead(502);res.end()}
})
const sockets=new WebSocketServer({server,maxPayload:8192})
sockets.on('connection',(client,req)=>{
 const params=new URL(req.url,'http://localhost').searchParams
 if(params.get('matchId')!=='demo')return client.close(1008)
 const since=params.get('since')||'0'
 if(!/^\d{1,19}$/.test(since))return client.close(1008)
 probeRelay()
 const useRelay=relayOrigin && Date.now()<healthyUntil && Math.random()<0.5
 let cursor=since, upstream, retries=0, reconnect
 function attach(host, secondary){
  const url=new URL('/ws',host)
  url.protocol=url.protocol==='https:'?'wss:':'ws:'
  url.search=new URLSearchParams({matchId:'demo',since:cursor})
  const socket=upstream=new WebSocket(url,{handshakeTimeout:secondary?550:10000})
  let timer
  function watch(){
   clearTimeout(timer)
   timer=setTimeout(()=>socket.terminate(),secondary?4000:6500)
  }
  socket.on('open',watch)
  socket.on('message',data=>{
   if(client.bufferedAmount>2000000)return client.terminate()
   if(client.readyState!==WebSocket.OPEN)return
   try {
    const event=JSON.parse(data.toString())
    if(event.type==='ball'){
     if(event.seq<=Number(cursor))return
     if(event.seq!==Number(cursor)+1)return socket.terminate()
     cursor=String(event.seq)
     retries=0
     watch()
    }
    client.send(data,{binary:false})
   } catch { socket.terminate() }
  })
  socket.on('error',()=>socket.terminate())
  socket.on('close',()=>{
   clearTimeout(timer)
   if(client.readyState!==WebSocket.OPEN)return
   if(secondary){healthyUntil=0;attach(origin,false)}
   else if(retries<2){
    const next=++retries
    reconnect=setTimeout(()=>{
     if(client.readyState!==WebSocket.OPEN)return
     const viaRelay=Boolean(relayOrigin && Date.now()<healthyUntil && next===1)
     attach(viaRelay?relayOrigin:origin,viaRelay)
    },100*next+Math.random()*150)
   }else client.close(1011)
  })
 }
 client.on('error',()=>upstream?.terminate())
 client.on('close',()=>{clearTimeout(reconnect);upstream?.terminate()})
 attach(useRelay?relayOrigin:origin,Boolean(useRelay))
})
export default server
