"""Opt-in device alerts for one hour, bounded delivery outside the score loop."""
import asyncio, base64, json, os, re, time, logging
import requests
from aiohttp import web
from pywebpush import webpush, WebPushException
from py_vapid import Vapid
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from storage import q

contact = os.getenv("VAPID_EMAIL","").strip()
secret = os.getenv("VAPID_PRIVATE_KEY", "").strip()
signer = Vapid.from_string(secret) if secret and contact else None
public = base64.urlsafe_b64encode(signer.public_key.public_bytes(
    Encoding.X962, PublicFormat.UncompressedPoint)).decode().rstrip("=") if signer else ""
q("CREATE TABLE IF NOT EXISTS wicket_devices(endpoint TEXT PRIMARY KEY, owner TEXT, info TEXT, expiry DOUBLE PRECISION)")
providers = re.compile(r"https://(?:fcm\.googleapis\.com|updates\.push\.services\.mozilla\.com|web\.push\.apple\.com|[a-z0-9-]+\.notify\.windows\.com)/[a-zA-Z0-9_:/?=.%&+~-]+")
log = logging.getLogger(__name__)


def register(email, data):
    if not signer:
        raise web.HTTPServiceUnavailable(text="Push not configured")
    endpoint = data.get("endpoint")
    if not isinstance(endpoint, str) or len(endpoint)>2048 or not providers.fullmatch(endpoint):
        raise web.HTTPBadRequest(text="Unsupported push service")
    if data.get("off") is True:
        q("DELETE FROM wicket_devices WHERE endpoint=? AND owner=?", (endpoint,email))
        return {"expires":0}
    keys = data.get("keys")
    try:
        for name, size in (("auth",16),("p256dh",65)):
            value = keys[name]
            if not re.fullmatch(r"[a-zA-Z0-9_-]{20,90}={0,2}",value):
                raise ValueError()
            raw = base64.urlsafe_b64decode(value+"==")
            if len(raw)!=size:
                raise ValueError()
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(),raw)
    except (KeyError, TypeError, ValueError):
        raise web.HTTPBadRequest(text="Invalid push keys")
    now = time.time()
    q("DELETE FROM wicket_devices WHERE expiry<=?", (now,))
    if q("SELECT count(*) FROM wicket_devices WHERE owner=? AND endpoint<>?",(email,endpoint)).fetchone()[0]>=3:
        raise web.HTTPTooManyRequests(text="Limit of three devices per fan")
    expiry = int(now)+3600
    info = json.dumps(dict(endpoint=endpoint, keys={k:keys[k] for k in ("auth","p256dh")}))
    q("INSERT INTO wicket_devices VALUES (?,?,?,?) ON CONFLICT(endpoint) DO UPDATE SET owner=excluded.owner, info=excluded.info, expiry=excluded.expiry",
      (endpoint,email,info,expiry))
    return {"expires":expiry}


class Direct(requests.Session):
    def post(self,*args,**kwargs):
        kwargs["allow_redirects"]=False
        return super().post(*args,**kwargs)


def send(info, payload):
    try:
        with Direct() as session:
            res = webpush(json.loads(info),data=payload,vapid_private_key=signer,
                vapid_claims={"sub":"mailto:"+contact},
                ttl=45,timeout=5,requests_session=session)
            return res.status_code
    except WebPushException as exc:
        return getattr(exc.response,"status_code",0)
    except Exception:
        return 0


async def notify(ball):
    payload=json.dumps({"seq":ball["seq"],"title":f"Wicket · {ball['total']}/{ball['wickets']}",
                        "body":f"{ball['bowler']} to {ball['batter']} · {ball['overs']} overs"})
    q("DELETE FROM wicket_devices WHERE expiry<=?",(time.time(),))
    rows=q("SELECT endpoint,info FROM wicket_devices").fetchall()
    for i in range(0,len(rows),5):
        batch=rows[i:i+5]
        statuses=await asyncio.gather(*(asyncio.to_thread(send,info,payload) for _,info in batch))
        for (endpoint,info),status in zip(batch,statuses):
            if status in (404,410):
                q("DELETE FROM wicket_devices WHERE endpoint=? AND info=?",(endpoint,info))
            elif not 200<=status<300:
                log.warning("Push delivery failed, status %s",status)
