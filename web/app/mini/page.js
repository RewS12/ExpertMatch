'use client'

import { useState, useRef, useEffect } from 'react'
import { ArrowRight, CalendarDays, CircleUserRound, Search, SlidersHorizontal, X, RefreshCw, PenLine } from 'lucide-react'
import { connect, request } from './telegram'
import { Access, Form, Meetings, Person, Profile } from './forms'
import './mini.css'

const tabs = [['search','Эксперты',Search],['meetings','Встречи',CalendarDays],['profile','Профиль',CircleUserRound]]
const suggestions = [['Пилот на заводе','Запустить пилот на заводе'],['Инвестиции','Привлечь инвестиции'],['Проверка спроса','Проверить спрос на продукт']]
const actions = {accepted:'Принять приглашение',declined:'Отклонить приглашение',cancelled:'Отменить запрос',done:'Завершить встречу'}
const profileState = {pending:'На проверке ОСП',hidden:'Скрыта из поиска',approved:'Опубликована'}

export default function Mini(){
  const [tg,setTg] = useState()
  const [data,setData] = useState(null)
  const [view,setView] = useState('search')
  const [modal,open] = useState(null)
  const [term,type] = useState('')
  const [q,setQ] = useState('')
  const [tag,setTag] = useState('')
  const [free,setFree] = useState(true)
  const [rev,update] = useState(0)
  const [loading,load] = useState(true)
  const [busy,lock] = useState(false)
  const [error,warn] = useState('')
  const [message,tell] = useState('')
  const sheet = useRef(null)
  const user=data?.user, expert=user?.kind==='expert', admin=user?.kind==='admin'
  const profile=expert && data.profiles[0]
  const refresh=()=>update(x=>x+1)
  const close=()=>{open(null); warn('')}
  const go=tab=>{
    close()
    setView(tab)
    refresh()
    window.scrollTo(0,0)
    if(tg?.isVersionAtLeast?.('6.1'))tg.HapticFeedback?.selectionChanged()
  }
  useEffect(()=>{
    const tab = new URLSearchParams(location.search).get('tab')
    if(tabs.some(([id])=>id===tab))setView(tab)
    connect().then(setTg).catch(()=>warn('Не удалось подключиться к Telegram. Откройте приложение заново из бота.'))
    const onFocus=()=>{if(!document.hidden)refresh()}
    window.addEventListener('focus',onFocus)
    document.addEventListener('visibilitychange',onFocus)
    return ()=>{
      window.removeEventListener('focus',onFocus)
      document.removeEventListener('visibilitychange',onFocus)
    }
  },[])
  useEffect(()=>{
    if(tg===undefined)return
    const controller=new AbortController()
    load(true)
    request(tg,'data?'+new URLSearchParams({q,tag,free}),null,controller.signal)
      .then(result=>{if(!controller.signal.aborted)setData(result)})
      .catch(e=>{if(!controller.signal.aborted)warn(e.message)})
      .finally(()=>{if(!controller.signal.aborted)load(false)})
    return ()=>controller.abort()
  },[tg,q,tag,free,rev])
  useEffect(()=>{
    if(!message)return
    const id=setTimeout(()=>tell(''),2600)
    return ()=>clearTimeout(id)
  },[message])
  useEffect(()=>{
    if(!modal)return
    const el=sheet.current
    el.showModal()
    const before=document.body.style.overflow
    document.body.style.overflow='hidden'
    return ()=>{el.close();document.body.style.overflow=before}
  },[modal])
  useEffect(()=>{
    if(!tg?.isVersionAtLeast?.('6.1') || !tg.BackButton)return
    const back=()=>{if(!busy){if(modal)close();else go('search')}}
    const button=tg.BackButton
    if(modal || view!=='search')button.show()
    else button.hide()
    button.onClick(back)
    return ()=>{button.offClick(back);button.hide()}
  },[tg,modal,view,busy])

  async function save(path,body,tab){
    lock(true);warn('')
    try{
      await request(tg,path,body)
      if(path==='logout')setData(null)
      go(tab||view)
      if(tg?.isVersionAtLeast?.('6.1'))tg.HapticFeedback?.notificationOccurred('success')
      tell(path==='invites'?'Приглашение отправлено':path==='profile'?'Профиль сохранён':path==='logout'?'Вы вышли из аккаунта':path==='telegram/link'?'Telegram подключён':path==='auth'?'Вы вошли':'Статус обновлён')
    }catch(e){warn(e.message)}
    finally{lock(false)}
  }
  function search(text){
    type(text);setQ(text.trim());warn('');refresh()
    document.activeElement?.blur()
  }
  const accessProps={busy,save,tg}
  const pending=expert && data.invites.some(x=>x.status==='pending')
  const alert=error&&<div role="alert">{error}</div>
  const person=modal?.person
  return <div className="mm">
    <div className="mm-top">
      <button className="mm-brand" onClick={()=>go('search')}><i/>ExpertMatch</button>
      {view==='search'?<button className="mm-role" onClick={()=>go('profile')}><CircleUserRound size={17}/>{!user?'Войти':expert?'Эксперт':admin?'ОСП':'Стартап'}</button>:
        <button aria-label="Обновить" onClick={()=>{warn('');refresh()}}><RefreshCw size={19}/></button>}
    </div>
    {!modal&&alert}
    {!data? <p>{!error?'Загружаем…':<button onClick={()=>location.reload()}>Повторить</button>}</p>:
    admin?<><h1>Панель ОСП</h1><p>Профиль администратора доступен в веб-версии.</p><a className="mm-go" href="/">Открыть веб-версию</a></>:
    view==='search'?<>
      <h1>Кто поможет<br/>вашему <span>проекту?</span></h1>
      <form className="mm-query" onSubmit={e=>{e.preventDefault();search(term)}}>
        <Search size={19}/>
        <input aria-label="Задача или имя" value={term} maxLength={500} onChange={e=>type(e.target.value)} placeholder="Задача или имя эксперта" enterKeyHint="search"/>
        {(q||term)&&<button type="button" aria-label="Очистить" onClick={()=>search('')}><X size={17}/></button>}
        <button className="mm-go" aria-label="Подобрать"><ArrowRight size={22}/></button>
      </form>
      <div className="mm-suggest">{suggestions.map(([title,text])=><button key={title} aria-pressed={q===text} onClick={()=>search(text)}>{title}</button>)}</div>
      <div className="mm-line"><h2>{q?'Подбор':'Эксперты'} <sup>{loading?'…':data.rows.length}</sup></h2>
        <button className="mm-filter" aria-pressed={!!tag||!free} onClick={()=>open({filters:true})}><SlidersHorizontal size={17}/>Фильтры</button></div>
      {tag&&<button className="mm-link" onClick={()=>setTag('')}>{tag} <X size={15}/></button>}
      {q&&<p>По запросу «{q}»</p>}
      {data.rows.map(item=><button key={item.id} className="mm-card" onClick={()=>open({person:item})}>
        <Person item={item}/>
        <span className="mm-bio">{item.bio}</span>
        <span className="mm-tags">{item.tags.map(t=><span key={t} className={data.matched.includes(t)?'mm-hot':''}>{t}</span>)}{item.busy&&<span>Занят</span>}</span>
      </button>)}
      {!loading&&!data.rows.length&&<><p>Совпадений нет. Попробуйте другую формулировку.</p><button className="mm-go" onClick={()=>{setTag('');setFree(false);search('')}}>Показать всех</button></>}
    </>:!user?<Access {...accessProps}/>:view==='meetings'?
      <Meetings expert={expert} items={data.invites} open={open} go={go}/>:
      <><h1>{expert?'Моя анкета':'Мой проект'}</h1>
        <div className="mm-card">
          <small className="mm-status">{expert?profile?profileState[profile.state]:'Анкета не заполнена':'Стартап'}</small>
          <h3>{user.name}</h3>
          {profile&&<small>{profile.role} · {profile.busy?'Пауза':'Приём запросов открыт'}</small>}
          <p>{user.description||profile?.bio||(expert?'Заполните анкету для проверки ОСП.':'Расскажите о своём проекте.')}</p>
          <p>{profile?.contact||user.contact||user.email}</p>
          <button className="mm-go" onClick={()=>open({edit:true})}><PenLine size={17}/>{expert&&!profile?'Создать анкету':'Изменить профиль'}</button>
        </div>
        {!tg&&<button className="mm-link" disabled={busy} onClick={()=>save('logout',{},'search')}>Выйти</button>}
      </>}
    {message&&<div role="status">{message}</div>}
    {!admin&&<div className="mm-nav">{tabs.map(([id,label,Icon])=>
      <button key={id} aria-current={view===id?'page':undefined} onClick={()=>go(id)}>
        <Icon size={22}/>{label}{pending&&id==='meetings'&&<span/>}
      </button>)}</div>}
    {modal&&<dialog ref={sheet} className="mm-sheet" onCancel={e=>{e.preventDefault();if(!busy)close()}} onClick={e=>{if(e.target===sheet.current&&!busy)close()}}>
      <div>
        <button className="mm-close" disabled={busy} aria-label="Закрыть" onClick={close}><X size={21}/></button>
        {person?<><Person item={person}/><p>{person.bio}</p>
          {person.busy?<p>Приём запросов временно закрыт.</p>:expert?<p>Приглашения отправляют стартапы.</p>:!user?
            <button className="mm-go" onClick={()=>open({auth:true})}>Войти для приглашения</button>:
            <Form busy={busy} title="Отправить приглашение" onSave={values=>save('invites',{...values,expert:person.id},'meetings')}>
              <label>Что хотите обсудить?<textarea name="task" defaultValue={q===person.name?'':q} required minLength={2} maxLength={600}/></label>
              <small>После согласия эксперт увидит ваш контакт.</small>
            </Form>}
        </>:modal.auth?<Access {...accessProps}/>:modal.edit?<Profile {...accessProps} data={data}/>:modal.filters?
          <Form title="Применить" onSave={values=>{setTag(values.tag);setFree(!!values.free);close()}}>
            <h2>Фильтры</h2>
            <label>Направление<select name="tag" defaultValue={tag}><option value="">Все направления</option>{data.topics.map(t=><option key={t}>{t}</option>)}</select></label>
            <label className="mm-check"><input type="checkbox" name="free" defaultChecked={free}/>Только доступные</label>
          </Form>:
          <Form title={actions[modal.status]} busy={busy} onSave={values=>save('invites/'+modal.item.id,{...values,status:modal.status},'meetings')}>
            <h2>{expert?modal.item.project:modal.item.name}</h2><p>{modal.item.task}</p>
            {modal.status==='done'&&<label>Итог встречи<textarea name="result" required maxLength={600}/></label>}
            {modal.status==='accepted'&&<small>Команда увидит ваш контакт для связи.</small>}
          </Form>}
        {alert}
      </div>
    </dialog>}
  </div>
}
