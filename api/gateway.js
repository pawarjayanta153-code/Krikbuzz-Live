import http from 'node:http'
import {WebSocketServer,WebSocket} from 'ws'

const origin=new URL(process.env.BACKEND_URL).origin
const server=http.createServer(async(req,res)=>{
 try{
  const url=new URL(req.url,'http://localhost')
  const route=url.pathname==='/api/gateway'?url.searchParams.get('route'):url.pathname.slice(5)
  if(!route || !/^[a-z0-9/-]+$/i.test(route)|| !['GET','POST'].includes(req.method))return res.writeHead(400).end()
  url.searchParams.delete('route')
  const headers={'Content-Type':'application/json'}
  if(req.headers.authorization)headers.Authorization=req.headers.authorization
  const reply=await fetch(origin+'/api/'+route+url.search,{
   method:req.method,headers,redirect:'error',signal:AbortSignal.timeout(25000),
   ...(req.method==='POST'?{body:req,duplex:'half'}:{})
  })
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
 const upstream=new WebSocket(origin.replace(/^http/,'ws')+'/ws?matchId=demo&since='+since,{handshakeTimeout:8000})
 upstream.on('message',data=>{
  if(client.bufferedAmount>2000000)return client.terminate()
  if(client.readyState===WebSocket.OPEN)client.send(data,{binary:false})
 })
 upstream.on('error',()=>client.close(1011))
 upstream.on('close',()=>client.close())
 client.on('error',()=>upstream.terminate())
 client.on('close',()=>upstream.terminate())
})
export default server
