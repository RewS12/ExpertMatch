import { useState } from 'react'
import { ArrowUpRight, ArrowRight, Check, UserRound, Rocket } from 'lucide-react'

export function Person({item}) {
  return <span className="mm-person">
    <span className={'mm-initial tone'+item.id%4}>{item.name.split(/\s+/).slice(0,2).map(x=>x[0]).join('')}</span>
    <span><strong>{item.name}</strong><small>{item.role}</small></span>
    <ArrowUpRight size={21}/>
  </span>
}

export function Form({onSave, children, busy, title}) {
  return <form onSubmit={event=>{
    event.preventDefault()
    if (!busy) {
      const data = new FormData(event.currentTarget)
      onSave(Object.fromEntries(data),data)
    }
  }}>
    {children}
    <button disabled={busy} className="mm-go">{busy?'Подождите…':title}<ArrowRight size={18}/></button>
  </form>
}

export function Access({tg,busy,save}) {
  const [existing,mode] = useState(!tg)
  const [kind,role] = useState('startup')
  const contact = tg?.initDataUnsafe?.user?.username
  return <>
    <h2>{existing ? tg?'Связать аккаунт':'Войти' : 'Ваша роль'}</h2>
    <Form busy={busy} title={existing ? tg?'Связать с Telegram':'Войти' : 'Создать аккаунт'}
      onSave={values=>save(tg?'telegram/link':'auth',existing?values:{...values,kind},existing?null:'profile')}>
      {existing && tg && <p>После входа бот и Mini App получат доступ к вашему профилю ExpertMatch.</p>}
      {!existing && <>
        <div className="mm-choices">
          <button type="button" aria-pressed={kind==='startup'} onClick={()=>role('startup')}><Rocket size={18}/>Стартап</button>
          <button type="button" aria-pressed={kind==='expert'} onClick={()=>role('expert')}><UserRound size={18}/>Эксперт</button>
        </div>
        <p>{kind==='expert'?'Консультируйте команды и отвечайте на приглашения.':'Находите экспертов и приглашайте их на консультацию.'}</p>
        <label>{kind==='expert'?'Имя и фамилия':'Название проекта'}
          <input name="name" required minLength={2} maxLength={80}/>
        </label>
        {tg && kind==='startup' && <label>Контакт для встречи
          <input required name="contact" minLength={2} maxLength={120} placeholder="@username или почта" defaultValue={contact?'@'+contact:''}/>
          <small>Эксперт увидит контакт после согласия.</small>
        </label>}
      </>}
      {(existing || !tg) && <>
        <label>Электронная почта<input name="email" required type="email" autoComplete="email"/></label>
        <label>Пароль от 10 символов<input name="password" required type="password" minLength={10} maxLength={128} autoComplete={existing?'current-password':'new-password'}/></label>
      </>}
      {tg && !existing && <small>Роль закрепится за вашим Telegram. Если у вас уже есть аккаунт, выберите вход ниже.</small>}
    </Form>
    <button className="mm-link" onClick={()=>mode(!existing)}>{existing?'Создать аккаунт':'Уже есть аккаунт'}</button>
  </>
}

export function Profile({data,busy,save,tg}) {
  const user=data.user, expert=user.kind==='expert', profile=data.profiles[0]
  return <>
    <h2>{expert?'Анкета эксперта':'Профиль проекта'}</h2>
    <Form title="Сохранить" busy={busy} onSave={(values,form)=>save('profile',{
      ...values,tags:form.getAll('tags'),busy:form.has('busy')
    },'profile')}>
      <label>{expert?'Имя и фамилия':'Название проекта'}
        <input name="name" required minLength={2} maxLength={80} defaultValue={user.name}/>
      </label>
      <label>{expert?'Чем вы помогаете командам?':'О проекте'}
        <textarea name="bio" required minLength={2} maxLength={500} defaultValue={user.description || profile?.bio}/>
      </label>
      {expert && <label>Должность<input name="role" required maxLength={80} defaultValue={profile?.role}/></label>}
      {(expert || tg || user.contact) && <label>Контакт для встречи
        <input name="contact" required minLength={2} maxLength={120} defaultValue={profile?.contact || user.contact || user.email} placeholder="@username или почта"/>
      </label>}
      {expert && <>
        <p>Направления</p>
        <div className="mm-tags">{data.topics.map(t=>
          <label key={t}><input name="tags" type="checkbox" value={t} defaultChecked={profile?.tags.includes(t)}/>{t}</label>
        )}</div>
        <label className="mm-check"><input type="checkbox" name="busy" defaultChecked={profile?.busy}/>Пауза для новых запросов</label>
        <small>ОСП проверит анкету перед публикацией. Смена доступности проверки не требует.</small>
      </>}
    </Form>
  </>
}

export function Meetings({expert,items,open,go}) {
  const [filter,set] = useState('all')
  const labels = {pending:'Ожидает ответа',accepted:'Согласовано',declined:'Отклонено',cancelled:'Отменено',done:'Завершено'}
  const list = items.filter(x=>filter==='all' || (filter==='active')===['pending','accepted'].includes(x.status))
  return <>
    <h1>{expert?'Запросы':'Мои встречи'}</h1>
    <div className="mm-choices">{Object.entries({all:'Все',active:'Активные',past:'Архив'}).map(([key,name])=>
      <button key={key} aria-pressed={filter===key} onClick={()=>set(key)}>{name}</button>
    )}</div>
    {list.map(item=><div key={item.id} className="mm-card">
      <small className="mm-status">{labels[item.status]}</small>
      <h3>{expert?item.project:item.name}</h3>
      <p>{item.task}</p>
      {item.contact && <p>Контакт · {item.contact}</p>}
      {item.result && <p>Итог · {item.result}</p>}
      {item.status==='pending' && (expert?<div className="mm-actions">
        <button className="mm-go" onClick={()=>open({item,status:'accepted'})}><Check size={17}/>Принять</button>
        <button onClick={()=>open({item,status:'declined'})}>Отклонить</button>
      </div>:<button className="mm-link" onClick={()=>open({item,status:'cancelled'})}>Отменить запрос</button>)}
      {!expert && item.status==='accepted' && <button className="mm-go" onClick={()=>open({item,status:'done'})}>Завершить встречу</button>}
    </div>)}
    {!list.length&&<p>Здесь пока нет встреч.</p>}
    {!items.length && !expert && <button className="mm-go" onClick={()=>go('search')}>Найти эксперта</button>}
  </>
}
