'use client'
import {useEffect,useState} from 'react'
import {ArrowUpRight,ArrowRight,Plus,X,Search,Check,CalendarDays,ChevronDown,Presentation} from 'lucide-react'
const empty={rows:[],topics:[],invites:[],matched:[]}
const labels={cancelled:'Отменено',pendingProfile:'На проверке',approved:'Опубликован',hidden:'Скрыт',pending:'Ожидает ответа',accepted:'Принято',declined:'Отклонено',done:'Завершено'}
const examples=['Запустить пилот на заводе','Подготовить питч для фонда','Проверить спрос на продукт']
export default function Home(){
 const [d,set]=useState(empty),[query,Q]=useState(''),[q,run]=useState(''),[tag,T]=useState(''),[free,F]=useState(true),[meet,M]=useState(false),[modal,P]=useState(null),[err,E]=useState(''),[rev,R]=useState(0),[saving,S]=useState(false)
 const [pairCode,setCode]=useState("")
 const u=d.user,expert=u?.kind==='expert',admin=u?.kind==='admin',startup=u?.kind==='startup',profile=d.profiles?.[0]
 const roles={startup:'Стартап',expert:'Эксперт',admin:'ОСП'}
 const state=s=>s==='pending'?'На проверке':labels[s]
 useEffect(()=>{const refresh=()=>R(i=>i+1);window.addEventListener('focus',refresh);return()=>window.removeEventListener('focus',refresh)},[])
 useEffect(()=>{
  let active=true
  fetch('/api/data?'+new URLSearchParams({q,tag,free}),{cache:'no-store'}).then(r=>r.json()).then(x=>{if(active)set(x)}).catch(()=>{if(active)E('Нет связи с сервером. Обновите страницу.')})
  return ()=>{active=false}
 },[q,tag,free,rev])
 function open(x){E('');P(x)}
 function search(s){Q(s);run(s);T('');M(false);E('')}
 async function save(path,data){
  S(true)
  try{
   const r=await fetch('/api/'+path,{method:path.startsWith('invites/')?'PATCH':'POST',headers:{'X-ExpertMatch':'1','Content-Type':'application/json'},body:JSON.stringify(data)})
   const x=await r.json()
   if(!r.ok)return E(typeof x.detail==='string'?x.detail:'Проверьте поля и выберите направление')
   if(path==='telegram/code'){setCode(x.code);E('');return}
   if(path==='logout')setCode('')
   open(null);R(i=>i+1)
   if(path==='logout'){set(empty);search('')}else M(true)
   window.scrollTo(0,0)
  }catch{E('Ошибка соединения')}finally{S(false)}
 }
 useEffect(()=>{const esc=e=>{if(e.key==='Escape')P(null)};window.addEventListener('keydown',esc);return ()=>window.removeEventListener('keydown',esc)},[])
 const person=e=><div className="person"><span className={'avatar a'+e.id%4}>{e.name.split(' ').filter(Boolean).slice(0,2).map(x=>x[0]).join('')}</span><div><h3>{e.name}</h3><small>{e.role}</small></div></div>
 return <><header><nav><button className="brand" onClick={()=>search('')}><i/>ExpertMatch</button><button className={!meet?'on':''} onClick={()=>M(false)}>Эксперты</button>
 <a href="/pitch" title="Презентация"><Presentation size={20}/></a>
 {u?<><button className={meet?'on':''} onClick={()=>{M(true);E('');R(i=>i+1)}}>{admin?'Админка ОСП':'Мой кабинет'}</button><button onClick={()=>save('logout',{})}>Выйти</button></>:<button className="add" onClick={()=>open({auth:true})}>Войти</button>}</nav></header>
 <main>{!meet?<><section className="hero"><div className="eyebrow">ОСП МФТИ　 /　 БАЗА ЭКСПЕРТОВ</div>
 <h1>Кто поможет<br/>вашему <em>проекту?</em></h1>
 <form className="search" onSubmit={e=>{e.preventDefault();search(query.trim())}}><Search/><input aria-label="Задача" maxLength={500} value={query} onChange={e=>Q(e.target.value)} placeholder="Опишите задачу или укажите имя"/>{query&&<button type="button" onClick={()=>search('')}><X size={18}/></button>}<button className="red">Подобрать <ArrowRight size={18}/></button></form>
 <div className="examples">{examples.map(x=><button key={x} onClick={()=>search(x)}>{x}</button>)}</div></section>
 <div className="bar"><h2>{q?'Результаты':'Все эксперты'} <sup>{d.rows.length}</sup></h2>
 <label className="switch"><input type="checkbox" checked={free} onChange={()=>F(!free)}/>Доступны</label>
 <label className="select"><select aria-label="Направление" value={tag} onChange={e=>T(e.target.value)}><option value="">Все направления</option>{d.topics.map(t=><option key={t}>{t}</option>)}</select><ChevronDown size={16}/></label></div>
 {q&&<p>MiniLM · Подбор по смыслу и темам　«{q}»　<button onClick={()=>search('')}>Сбросить ×</button></p>}
 <div className="grid">{d.rows.map(e=><button key={e.id} className="card" onClick={()=>open(e)}>{person(e)}<p>{e.bio}</p><div className="tags">{e.tags.map(t=><span className={d.matched.includes(t)?'hit':''} key={t}>{t}</span>)}</div><div className="bottom"><small>{e.busy?'Пока занят':d.matched.some(t=>e.tags.includes(t))?'Совпадение по теме':'Доступен для встречи'}</small><ArrowUpRight/></div></button>)}</div>
 {!d.rows.length&&<p>{d.topics.length?'Совпадений нет. Измените запрос или выберите другое направление.':'Загружаем экспертов…'}</p>}</>:<>
 {u&&<><div className="bar mt"><div><div className="eyebrow">{roles[u.kind]}</div><h2>{u.name}</h2><p>{u.email}</p></div>
 {!admin&&<button className="red" onClick={()=>open({edit:true})}>{expert&&!profile?'Создать анкету':'Изменить профиль'}</button>}</div>
 {expert&&<p>{profile?state(profile.state)+' · '+(profile.busy?'Пауза':'Открыт для запросов'):'Заполните анкету для проверки ОСП.'}</p>}
 {!admin&&<article><h3>Telegram</h3>{u.linked?<p>Аккаунт подключён</p>:<>
 <p>Получите код и отправьте команду в личный чат с вашим ботом. Код действует 5 минут и даёт доступ к этому профилю. Не пересылайте его другим людям.</p>
 {pairCode&&<p><code>/link {pairCode}</code>　<button onClick={()=>navigator.clipboard.writeText('/link '+pairCode).then(()=>setCode('')).catch(()=>E('Скопируйте команду вручную'))}>Скопировать</button></p>}
 <button className="add" disabled={saving} onClick={()=>save('telegram/code',{})}>{pairCode?'Новый код':'Подключить Telegram'}</button></>}</article>}
 {!admin&&<p>{u.description||profile?.bio}</p>}
 <div className="grid">{(admin?[['Анкеты',d.profiles.length],['На проверке',d.profiles.filter(x=>x.state==='pending').length],['Встречи',d.invites.length]]:[['Ожидают ответа','pending'],['Согласованы','accepted'],['Завершены','done']]).map(([title,val])=><article key={title}><small>{title}</small><h2>{admin?val:d.invites.filter(i=>i.status===val).length}</h2></article>)}</div>
 {admin&&<><h2 className="mt">Модерация экспертов</h2>{d.profiles.map(e=><details key={e.id} open={e.state==='pending'}><summary>{e.name}　·　{e.role}　 <small>{state(e.state)}</small></summary><p>{e.bio}</p><p>{e.tags.join(' · ')}　{e.contact}</p>{['approved','hidden'].filter(s=>s!==e.state).map(s=><button key={s} className="add" disabled={saving} onClick={()=>save('moderate/'+e.id+'/'+s,{})}>{s==='approved'?'Опубликовать':'Скрыть'}</button>)}</details>)}</>}
 <div className="bar mt"><h2>{expert?'Входящие запросы':'Встречи'}</h2><button onClick={()=>R(i=>i+1)}>Обновить ↻</button></div></>}
 {startup&&!d.invites.length&&<button className="red" onClick={()=>M(false)}>Найти эксперта <ArrowRight/></button>}{!startup&&!d.invites.length&&<p>Запросов пока нет</p>}
 {d.invites.map(i=><article key={i.id}><small>{labels[i.status]}</small><h3>{i.project} → {i.name}</h3><p>{i.task}</p>
 {expert&&i.status==='pending'&&<div className="tags"><button className="red" disabled={saving} onClick={()=>save('invites/'+i.id,{status:'accepted'})}>Принять</button><button disabled={saving} onClick={()=>save('invites/'+i.id,{status:'declined'})}>Отклонить</button></div>} {startup&&i.status==='pending'&&<button onClick={()=>save('invites/'+i.id,{status:'cancelled'})}>Отменить запрос</button>}
 {i.contact&&<p>Контакт · {i.contact}</p>}{startup&&i.status==='accepted'&&<button className="red" onClick={()=>open({finish:i.id})}>Завершить встречу</button>}
 {i.result&&<p>Итог · {i.result}</p>}</article>)}</>}
 {err&&!modal&&<p role="alert">{err}</p>}<footer>ExpertMatch　 /　 Демо · Вымышленные профили <a href="/pitch">Презентация ↗</a></footer></main>
 {modal&&<div className="veil" onMouseDown={e=>{if(e.target===e.currentTarget)open(null)}}><div role="dialog" aria-modal="true" className="dialog"><button className="close" aria-label="Закрыть" onClick={()=>open(null)}><X/></button>
 <form key={String(modal.auth)+String(modal.register)} onSubmit={e=>{e.preventDefault();const f=new FormData(e.target);const values=Object.fromEntries(f)
 if(modal.auth)save('auth',values)
 else if(modal.edit)save('profile',{...values,tags:f.getAll('tags'),busy:f.has('busy')})
 else if(modal.finish)save('invites/'+modal.finish,{status:'done',result:f.get('result')})
 else save('invites',{expert:modal.id,task:values.task})}}>
 {modal.auth?<><h2>{modal.register?'Регистрация':'Вход'}</h2>
 {modal.register&&<><label>Тип аккаунта　<select name="kind"><option value="startup">Стартап</option><option value="expert">Эксперт</option></select></label><label>Имя или название проекта<input name="name" required maxLength={80}/></label></>}
 <label>Электронная почта<input type="email" name="email" required autoComplete="email"/></label>
 <label>Пароль · от 10 символов<input name="password" type="password" required minLength={10} maxLength={128} autoComplete={modal.register?'new-password':'current-password'}/></label>
 <button type="button" onClick={()=>open({auth:true,register:!modal.register})}>{modal.register?'Уже есть аккаунт':'Создать аккаунт'}</button><p/></>:modal.edit?<><h2>{expert?'Анкета эксперта':'Профиль проекта'}</h2>
 <label>{expert?'Имя и фамилия':'Название проекта'}<input name="name" defaultValue={u.name} required maxLength={80}/></label>
 <label>{expert?'Чем вы можете помочь?':'О проекте'}<textarea name="bio" defaultValue={u.description||profile?.bio} required maxLength={500}/></label>
 {expert&&<><label>Должность<input name="role" required defaultValue={profile?.role} maxLength={80}/></label>
 <label>Контакт для согласованных встреч<input name="contact" required defaultValue={profile?.contact} maxLength={120}/></label>
 Направления<div className="tags">{d.topics.map(t=><label key={t}><input type="checkbox" name="tags" defaultChecked={profile?.tags.includes(t)} value={t}/>{t}</label>)}</div>
 <label><input type="checkbox" name="busy" defaultChecked={profile?.busy}/> Приостановить приём запросов</label>
 <p>Изменённая анкета проходит проверку ОСП. Смена доступности не требует проверки.</p></>}</>:modal.finish?<><h2>Итог встречи</h2><label>О чём договорились?<textarea name="result" required maxLength={600}/></label></>:<>{person(modal)}<p>{modal.bio}</p>{modal.tags.join(' · ')}
 {modal.busy?<p>Сейчас эксперт не принимает запросы.</p>:!u?<p><button type="button" className="red" onClick={()=>open({auth:true})}>Войти для приглашения</button></p>:!startup?<p>Приглашения отправляют стартапы.</p>:<><label>Задача для консультации<textarea name="task" defaultValue={q===modal.name?'':q} required minLength={2} maxLength={600}/></label><p>Эксперт увидит запрос в кабинете. После согласия ему откроется ваша почта.</p></>}</>}


 {err&&<p role="alert">{err}</p>}{!modal.busy&&(modal.auth||modal.edit||startup)&&<button disabled={saving} className="red">{modal.auth?(modal.register?'Зарегистрироваться':'Войти'):modal.edit?'Сохранить профиль':modal.finish?'Сохранить итог':'Пригласить на встречу'} <ArrowRight size={18}/></button>}</form></div></div>}</>
}

