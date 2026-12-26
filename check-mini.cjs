const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const users=require('./demo.json')
;(async()=>{
 const b=await chromium.launch({channel:'chrome'})
 try{
 for(const role of ['startup','expert','admin']){
  const p=await b.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true})
  p.setDefaultTimeout(7500)
  p.on('pageerror', e=>console.error(e.message))
  await p.goto('http://127.0.0.1:3080/mini')
  await p.waitForSelector('.mm-card')
  if(role==='startup'){
   await p.screenshot({path:'mini.png'})
   for(const width of [320,375,430,390]){
    await p.setViewportSize({width,height:844})
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
   }
  }
  await p.click('.mm-role')
  const email=role+'@example.org'
  await p.fill('[name=email]',email)
  await p.fill('[name=password]',users[email])
  await p.click('form .mm-go')
  await p.getByText(({startup:'Мой проект',expert:'Моя анкета',admin:'Панель ОСП'})[role],{exact:true}).waitFor()
  if(role==='startup'){
   await p.click('.mm-nav button')
   await p.click('.mm-suggest button')
   await p.waitForSelector('.mm-hot')
   await p.locator('.mm-card').first().click()
   assert.equal(await p.inputValue('textarea'),'Запустить пилот на заводе')
   await p.screenshot({path:'mini-invite.png'})
  }
  if(role==='expert'){
   await p.getByText('Изменить профиль').click()
   await p.waitForSelector('[name=bio]')
  }
  console.log(role,'OK')
 }
 }finally{await b.close()}
})()
