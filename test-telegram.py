"""Run in the API container with stdin. All database writes roll back."""
import contextlib, time, urllib.parse, hmac, hashlib, os, json, secrets
from fastapi import Request, HTTPException
import main as m

token=secrets.token_urlsafe(30)
secret=secrets.token_urlsafe(36)
os.environ.update(BOT_TOKEN=token,BOT_API_SECRET=secret)

def request(**headers):
    return Request(dict(type='http',headers=[(k.replace('_','-').encode(),v.encode()) for k,v in headers.items()]))

def launch(uid,age=0):
    fields={'auth_date':str(int(time.time())-age),'user':json.dumps({'id':uid})}
    check='\n'.join(f'{k}={v}' for k,v in sorted(fields.items()))
    key=hmac.new(b'WebAppData', token.encode(), hashlib.sha256).digest()
    fields['hash']=hmac.new(key,check.encode(),hashlib.sha256).hexdigest()
    return request(x_telegram_init_data=urllib.parse.urlencode(fields))

def denied(fn):
    try:fn()
    except HTTPException as e:
        assert e.status_code in (401,403,409)
        return
    raise AssertionError('Expected access denied')

with m.db() as conn, conn.transaction(force_rollback=True):
    m.db=lambda:contextlib.nullcontext(conn)
    conn.execute('CREATE TEMP TABLE telegram_outbox (LIKE public.telegram_outbox INCLUDING ALL) ON COMMIT DROP')
    bot=request(x_bot_secret=secret)
    team,mentor=secrets.randbits(50),secrets.randbits(50)
    a,b=launch(team),launch(mentor)
    denied(lambda:m.data(launch(team,7260)))
    denied(lambda:m.data(request(x_telegram_id=str(team))))
    denied(lambda:m.claim(request()))
    denied(lambda:m.data(request(x_telegram_init_data='user=123&hash=invalid')))
    m.link(m.TelegramLink(name='Demo startup',kind='startup',contact='@demo'),a)
    m.link(m.TelegramLink(name='Demo expert',kind='expert'),b)
    m.profile(m.Profile(name='Demo expert',bio='Опыт внедрения на заводе',tags=['Пилоты'],role='Инженер',contact='@mentor'),b)
    expert=m.data(b)['profiles'][0]
    assert expert['state']=='pending'
    eid=expert['id']
    denied(lambda:m.moderate(eid,'approved',b))
    conn.execute("UPDATE experts SET state='approved' WHERE id=%s",(eid,))
    ba=request(x_bot_secret=secret,x_telegram_id=str(team))
    bb=request(x_bot_secret=secret,x_telegram_id=str(mentor))
    assert m.data(ba)['user']['id']==m.data(a)['user']['id']
    i=m.invite(m.Invite(expert=eid,task='Пилот'),ba)['id']
    assert m.data(b)['invites'][0]['contact'] is None
    alert=m.claim(bot)[0]
    assert alert['chat_id']==mentor and alert['status']=='pending'
    assert not m.claim(bot)
    m.ack(alert['id'],bot)
    m.change(i,m.Change(status='accepted'),bb)
    assert m.claim(bot)[0]['chat_id']==team
    assert m.data(a)['invites'][0]['contact']=='@mentor'
    assert m.data(b)['invites'][0]['contact']=='@demo'
    m.change(i,m.Change(status='done',result='test'),a)
    assert m.claim(bot)[0]['status']=='done'
    ident=conn.execute("insert into accounts(kind,name) values('startup','Local') returning id").fetchone()['id']
    web=Request(dict(type='http',headers=[(b'cookie',b'em=local-test')]))
    conn.execute("insert into sessions values(%s,%s,now()+interval '1 minute')",(m.digest(web),ident))
    code=m.Code(**m.pairing_code(web))
    local=request(x_bot_secret=secret,x_telegram_id=str(secrets.randbits(50)))
    denied(lambda:m.pair(code,web))
    assert m.pair(code,local)['name']=='Local'
    assert m.data(local)['user']['id']==ident
    denied(lambda:m.pair(code,local))
    print('Telegram integration OK')
