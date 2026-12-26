import os,re
import tg
from contextlib import asynccontextmanager
import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI,HTTPException
from pydantic import BaseModel,StringConstraints
from typing import Annotated

topics={
 "Пилоты":"пилот внедр завод производств промышлен испытан приемк фабрик",
 "Компьютерное зрение":"зрени дефект изображ точност камер распозна cv брак освещен",
 "Продажи":"продаж клиент b2b сделк коммерч заказчик лиды",
 "Инвестиции":"инвест раунд венчур питч фонд",
 "Гранты":"грант фси заявк субсиди конкурс",
 "Маркетинг":"маркет привлеч трафик реклам продвиж бренд",
 "Продукт":"продукт гипотез спрос интервью custdev mvp проблем",
 "Право":"право юридическ патент лиценз договор собственност",
 "ИИ":"ии ai машинн нейросет llm данны модел",
 "Финансы":"финанс экономик марж цен себестоим бюджет",
 "Команда":"команд найм соосновател сотрудник подбор",
 "Дизайн":"дизайн интерфейс ux прототип удобств"}
people=[
("Анна Ветрова","Руководитель внедрений","Пилоты|Продажи","Помогу выбрать площадку для испытаний на заводе и согласовать критерии приёмки."),
("Илья Соколов","ML-инженер","Компьютерное зрение|ИИ","Проверю точность распознавания дефектов при разном освещении. Разберём ошибки модели."),
("Вера Ланская","Венчурный аналитик","Инвестиции|Финансы","Разберу питч для фонда и оценю, сколько денег потребуется до следующего раунда."),
("Роман Беляев","Директор по продажам","Продажи|Маркетинг","Помогу выйти на первого B2B-клиента и подготовить коммерческое предложение."),
("Алиса Ким","Грантовый консультант","Гранты|Финансы","Проверю заявку в ФСИ и обоснование расходов на разработку."),
("Денис Крылов","Продуктовый трекер","Продукт|Команда","Составим план интервью с пользователями и проверим спрос до разработки MVP."),
("Полина Левина","Патентный поверенный","Право|Пилоты","Помогу защитить разработку и согласовать договор с промышленным партнёром."),
("Максим Орлов","Технический директор","ИИ|Команда","Оценю архитектуру ИИ-сервиса и помогу нанять первых разработчиков."),
("Кира Юдина","UX-исследователь","Дизайн|Продукт","Проверим прототип интерфейса и подготовим тест на удобство."),
("Артём Миронов","Финансовый директор","Финансы|Продажи","Рассчитаем маржу, себестоимость и цену первой сделки."),
("Ева Горина","Бренд-стратег","Маркетинг|Дизайн","Выберем каналы продвижения и проверим позиционирование бренда."),
("Лев Борисов","Инженер по качеству","Пилоты|Компьютерное зрение","Разработаю протокол испытаний камер на производственной линии.")]
def db():
 return psycopg.connect(os.environ['DATABASE_URL'],row_factory=dict_row)
def vector(tags):
 return str([2 if tags and tags[0]==t else 1 if t in tags else 0 for t in topics])
def add(c,p,contact,busy=False):
 name,role,tags,bio=p
 if isinstance(tags,str):tags=tags.split('|')
 return c.execute("insert into experts(name,role,tags,bio,contact,busy,embedding) values(%s,%s,%s,%s,%s,%s,%s::vector) returning id",(name,role,tags,bio,contact,busy,vector(tags))).fetchone()

import secrets,json,hashlib
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Request,Response
from typing import Literal
from functools import lru_cache

ph=PasswordHasher()
tok=Tokenizer.from_file('/model/tokenizer.json')
tok.enable_truncation(max_length=128)
opts=ort.SessionOptions()
opts.intra_op_num_threads=2
net=ort.InferenceSession('/model/model.onnx',opts,providers=['CPUExecutionProvider'])
@lru_cache(256)
def encode(text):
 t=tok.encode(text)
 inputs={'input_ids':t.ids,'attention_mask':t.attention_mask,'token_type_ids':t.type_ids}
 out=net.run(None,{k.name:np.array([inputs[k.name]],dtype=np.int64) for k in net.get_inputs()})[0][0]
 return str(out.mean(axis=0).tolist())

def index(c):
 for r in c.execute("select * from experts where semantic is null").fetchall():
  v=encode(' '.join([r['role'],*r['tags'],r['bio']]))
  c.execute("update experts set semantic=%s::vector where id=%s",(v,r['id']))

@asynccontextmanager
async def startup(app):
 with db() as c:
  c.execute("""create extension if not exists vector;
  create table if not exists experts(id serial primary key,name text,role text,tags text[],bio text,contact text,busy boolean,embedding vector(12));
  alter table experts add column if not exists semantic vector(384), add column if not exists state text default 'approved';
  create table if not exists accounts(id serial primary key,email text unique,password text,kind text,name text,description text default '',eid int unique references experts);
  create table if not exists sessions(token text primary key,uid int references accounts,expires timestamptz);
  create table if not exists invites(id serial primary key,expert int references experts,task text,status text default 'pending',result text);
  alter table invites add column if not exists owner int references accounts;
  drop index if exists active;
  create unique index if not exists live_task on invites(owner,expert,task) where status in ('pending','accepted')""")
  tg.migrate(c)
  if not c.execute("select id from experts limit 1").fetchone():
   for i,p in enumerate(people):add(c,p,f'mentor{i+1}@example.org',i in [7,11])
  index(c)
  for email,pw in json.load(open('/demo.json')).items():
   kind=email.split('@')[0]
   eid=None
   if kind.startswith('expert'):
    eid=int(kind[6:] or 1)
    kind='expert'
    name=people[eid-1][0]
   else:name={'startup':'Оптика','admin':'ОСП МФТИ'}[kind]
   if c.execute("select 1 from accounts where email=%s",(email,)).fetchone():continue
   user=c.execute("insert into accounts(email,password,kind,name,eid) values(%s,%s,%s,%s,%s) on conflict do nothing returning id",(email,ph.hash(pw),kind,name,eid)).fetchone()
   if user and kind=='startup':c.execute("update invites set owner=%s where owner is null",(user['id'],))
 yield
app=FastAPI(lifespan=startup)

@app.middleware('http')
async def guard(req:Request,call_next):
 if req.method!='GET' and req.headers.get('x-expertmatch')!='1':return Response(status_code=403)
 res=await call_next(req)
 res.headers['Cache-Control']='no-store'
 return res

def digest(r):
 return hashlib.sha256(r.cookies.get('em','').encode()).hexdigest()
def who(c,r,kind=None):
 tid=tg.identity(r)
 cols="select a.id,email,kind,name,description,eid,coalesce(contact,email) contact, telegram_id is not null as linked from accounts a "
 if tid is not None:
  u=c.execute(cols+"where telegram_id=%s and kind in ('startup','expert')",(tid,)).fetchone()
 else:
  u=c.execute(cols+"join sessions s on s.uid=a.id where token=%s and expires>now()",(digest(r),)).fetchone()
 if kind and not u:raise HTTPException(401,'Войдите в аккаунт')
 if kind and kind!='any' and u['kind']!=kind:raise HTTPException(403,'Недостаточно прав')
 return u

Text=Annotated[str,StringConstraints(strip_whitespace=True,min_length=2,max_length=600)]
class Login(BaseModel):
 email:Annotated[str,StringConstraints(max_length=160,strip_whitespace=True,to_lower=True,pattern=r'^[^@\s]+@[^@\s]+\.[^@\s]+$')]
 password:Annotated[str,StringConstraints(min_length=10,max_length=128)]
 kind:Literal['startup','expert']|None=None
 name:str=''

class TelegramLink(BaseModel):
 kind:Literal['startup','expert']|None=None
 name:str=''
 contact:str=''
 email:str=''
 password:str=''

@app.post('/telegram/code')
def pairing_code(r:Request):
 if tg.identity(r) is not None:raise HTTPException(403)
 with db() as c:
  u=who(c,r,'any')
  if u['kind']=='admin' or u['linked']:raise HTTPException(403,'Привязка недоступна')
  code=secrets.token_hex(10)
  c.execute("delete from telegram_codes where expires<=now()")
  c.execute("""insert into telegram_codes values(%s,%s,now()+interval '5 minutes')
    on conflict(uid) do update set digest=excluded.digest,expires=excluded.expires""",
    (u['id'],hashlib.sha256(code.encode()).hexdigest()))
  return {'code':code}

class Code(BaseModel):
 code:Text

@app.post('/telegram/pair')
def pair(p:Code,r:Request):
 tg.require_bot(r)
 tid=tg.identity(r)
 with db() as c:
  c.execute('select pg_advisory_xact_lock(%s::bigint)',(tid,))
  uid=c.execute("delete from telegram_codes where digest=%s and expires>now() returning uid",
                (hashlib.sha256(p.code.encode()).hexdigest(),)).fetchone()
  if not uid:raise HTTPException(409,'Код недействителен. Получите новый в веб-кабинете.')
  row=c.execute("""update accounts set telegram_id=%s where id=%s and telegram_id is null
   and kind in ('startup','expert') and not exists(select 1 from accounts where telegram_id=%s)
   returning name""",(tid,uid['uid'],tid)).fetchone()
  if not row:raise HTTPException(409,'Один из аккаунтов уже связан.')
  return row

@app.post('/telegram/link')
def link(p:TelegramLink,r:Request):
 tid=tg.identity(r)
 if not tid:raise HTTPException(401,'Откройте Mini App через Telegram')
 with db() as c:
  if p.kind:
   if not 2<=len(p.name.strip())<=80 or len(p.contact)>120 or (p.kind=='startup' and not p.contact.strip()):
    raise HTTPException(422,'Заполните имя и контакт проекта')
   row=c.execute("""insert into accounts(kind,name,contact,telegram_id) values(%s,%s,%s,%s)
                   on conflict do nothing returning id""",(p.kind,p.name.strip(),p.contact.strip(),tid)).fetchone()
  else:
   a=c.execute("select id,password from accounts where email=%s and kind in ('startup','expert')",(p.email.lower().strip(),)).fetchone()
   try:
    if not a or not 10<=len(p.password)<=128 or not ph.verify(a['password'],p.password):
     raise HTTPException(401,'Проверьте почту и пароль')
   except VerificationError:raise HTTPException(401,'Проверьте почту и пароль')
   c.execute('select pg_advisory_xact_lock(%s::bigint)',(tid,))
   row=c.execute("""update accounts set telegram_id=%s where id=%s and telegram_id is null
      and not exists(select 1 from accounts where telegram_id=%s) returning id""",(tid,a['id'],tid)).fetchone()
  if not row:raise HTTPException(409,'Аккаунт уже связан с Telegram')
 return True

@app.post('/telegram/outbox/claim')
def claim(r:Request):
 tg.require_bot(r)
 with db() as c:return tg.claim(c)

@app.post('/telegram/outbox/{id}/ack')
def ack(id:int,r:Request):
 tg.require_bot(r)
 with db() as c:c.execute('delete from telegram_outbox where id=%s',(id,))
 return True

@app.post('/auth')
def auth(p:Login,r:Request,response:Response):
 with db() as c:
  if p.kind:
   if not 2<=len(p.name.strip())<=80:raise HTTPException(422,'Введите имя или название')
   u=c.execute('insert into accounts(email,password,kind,name) values(%s,%s,%s,%s) on conflict do nothing returning id',(p.email,ph.hash(p.password),p.kind,p.name.strip())).fetchone()
   if not u:raise HTTPException(409,'Почта уже зарегистрирована')
  else:
   u=c.execute('select id,password from accounts where email=%s',(p.email,)).fetchone()
   try:
    if not u or not ph.verify(u['password'],p.password):raise HTTPException(401,'Проверьте почту и пароль')
   except VerificationError:raise HTTPException(401,'Проверьте почту и пароль')
  token=secrets.token_urlsafe(32)
  c.execute('delete from sessions where token=%s or expires<=now()',(digest(r),))
  c.execute("insert into sessions values(%s,%s,now()+interval '7 days')",(hashlib.sha256(token.encode()).hexdigest(),u['id']))
  response.set_cookie('em',token,httponly=True,samesite='strict',max_age=604800)
  return True

@app.post('/logout')
def logout(r:Request,response:Response):
 with db() as c:c.execute("delete from sessions where token=%s",(digest(r),))
 response.delete_cookie('em')
 return True

@app.get('/data')
def data(r:Request,q:str='',tag:str='',free:bool=False):
 q=q.strip()[:500]
 words=re.findall(r'[а-яa-z0-9]+',q.lower().replace('ё','е'))
 weights=[sum(any(w.startswith(k) for k in stems.split()) for w in set(words)) for stems in topics.values()]
 matched=[t for t,w in zip(topics,weights) if w]
 with db() as c:
  u=who(c,r)
  rows=c.execute("""select id,name,role,tags,bio,busy,1-(semantic <=> %s::vector) as similarity,1-(embedding <=> %s::vector) as topic
  from experts where state='approved' and (%s='' or %s=any(tags)) and (not %s or not busy) order by id""",(encode(q) if q else None,str(weights) if matched else None,tag,tag,free)).fetchall()
  if q:
   for e in rows:
    e['score']=.65*e['similarity']+.35*(e['topic'] or 0)+int(q.lower() in e['name'].lower())
   rows=sorted([e for e in rows if e['score']>.19],key=lambda e:-e['score'])[:6]
  invites=[]; profiles=[]
  if u:
   admin=u['kind']=='admin'
   invites=c.execute("""select i.id,i.task,i.status,i.result,e.name,a.name project,
   case when i.status in ('accepted','done') then case when a.id=%s then e.contact else coalesce(a.contact,a.email) end end contact
   from invites i join experts e on e.id=i.expert join accounts a on a.id=i.owner
   where %s or i.owner=%s or i.expert=%s order by i.id desc""",(u['id'],admin,u['id'],u['eid'])).fetchall()
   profiles=c.execute("select id,name,role,tags,bio,busy,contact,state from experts where %s or id=%s order by (state='pending') desc,id desc",(admin,u['eid'])).fetchall()
 return dict(rows=rows,topics=list(topics),matched=matched,invites=invites,profiles=profiles,user=u)

class Profile(BaseModel):
 name:Text
 bio:Text
 role:str=''
 contact:str=''
 tags:list[str]=[]
 busy:bool=False
@app.post('/profile')
def profile(p:Profile,r:Request):
 with db() as c:
  u=who(c,r,'any')
  if u['kind']=='admin':raise HTTPException(403)
  c.execute('select id from accounts where id=%s for update',(u['id'],))
  u=who(c,r)
  if u['kind']=='expert':
   if not p.tags or set(p.tags)-topics.keys() or not p.contact.strip() or not p.role.strip():raise HTTPException(422,'Укажите контакт, роль и направления')
   new_profile=not u['eid']
   if new_profile:u['eid']=add(c,(p.name,p.role,p.tags,p.bio),p.contact)['id']
   c.execute("""update experts set state=case when (name,role,tags,bio,contact) is distinct from (%s,%s,%s::text[],%s,%s) or %s then 'pending' else state end,
   name=%s,role=%s,tags=%s,bio=%s,contact=%s,busy=%s,embedding=%s::vector,semantic=null where id=%s""",
   (p.name,p.role,p.tags,p.bio,p.contact,new_profile,p.name,p.role,p.tags,p.bio,p.contact,p.busy,vector(p.tags),u['eid']))
   index(c)
  if u['kind']=='startup' and p.contact.strip():
   c.execute("update accounts set contact=%s where id=%s",(p.contact.strip()[:120],u['id']))
  c.execute("update accounts set name=%s,description=%s,eid=%s where id=%s",(p.name,p.bio,u['eid'],u['id']))
  return True

@app.post('/moderate/{id}/{state}')
def moderate(id:int,state:Literal['approved','hidden'],r:Request):
 with db() as c:
  who(c,r,'admin')
  c.execute("update experts set state=%s where id=%s",(state,id))
 return True

class Invite(BaseModel):
 expert:int
 task:Text
@app.post('/invites')
def invite(p:Invite,r:Request):
 with db() as c:
  u=who(c,r,'startup')
  row=c.execute("""insert into invites(expert,task,owner) select id,%s,%s from experts where id=%s and state='approved' and not busy on conflict do nothing returning id""",(p.task,u['id'],p.expert)).fetchone()
  if not row:raise HTTPException(409,'Эксперт занят или уже приглашён на эту задачу')
  tg.notice(c,row['id'],'pending')
  return row

class Change(BaseModel):
 status:Literal['accepted','declined','done','cancelled']
 result:str=''
@app.patch('/invites/{id}')
def change(id:int,p:Change,r:Request):
 expert=p.status in ('accepted','declined')
 done=p.status=='done'
 if done and not 1<=len(p.result.strip())<=600:raise HTTPException(422,'Заполните итог')
 with db() as c:
  u=who(c,r,'expert' if expert else 'startup')
  sql="update invites set status=%s,result=%s where id=%s and status=%s and "+("expert=%s" if expert else "owner=%s")+" returning id"
  row=c.execute(sql,(p.status,p.result if done else '',id,'accepted' if done else 'pending',u['eid'] if expert else u['id'])).fetchone()
  if not row:raise HTTPException(409,'Проверьте доступ и статус приглашения')
  c.execute('delete from telegram_outbox where invite_id=%s',(id,))
  tg.notice(c,id,p.status)
  return row

