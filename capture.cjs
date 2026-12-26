const {chromium}=require('playwright')
const users=require('./demo.json')
;(async()=>{
const b=await chromium.launch({channel:'chrome'})
try{
const p=await b.newPage({viewport:{width:1280,height:950},deviceScaleFactor:2})
p.setDefaultTimeout(7500)
const snap=async(l,n)=>l.screenshot({path:'web/public/'+n+'.png',animations:'disabled'})
await p.goto('http://127.0.0.1:3080/')
await p.waitForSelector('.card')
await snap(p.locator('.hero'),'home')
async function login(role){
 await p.click('.add')
 const email=role+'@example.org'
 await p.fill('[name=email]',email)
 await p.fill('[name=password]',users[email])
 await p.click('.dialog .red')
 await p.getByText(email,{exact:true}).waitFor()
}
await login('startup')
await p.click('.brand')
for(const [q,who,file] of [['Проверить точность модели','Илья Соколов','vision'],['Запустить пилот на заводе','Анна Ветрова','pilot']]){
 await p.fill('.search input',q);await p.click('.search .red')
 await p.locator('.card').first().filter({hasText:who}).locator('.hit').first().waitFor()
 await snap(p.locator('.card').first(),file)
}
await p.locator('.card').first().click()
await p.fill('textarea','Как согласовать с заводом критерии приёмки системы поиска дефектов?')
await snap(p.locator('.dialog'),'invite')
await p.keyboard.press('Escape')
await p.getByText('Выйти',{exact:true}).click()
await login('expert')
await p.getByText('Изменить профиль').click()
await snap(p.locator('.dialog'),'profile')
await p.keyboard.press('Escape')
await p.getByText('Выйти',{exact:true}).click()
await login('admin')
await p.setViewportSize({width:680,height:950})
await snap(p.locator('.grid').first(),'overview')
}finally{await b.close()}
})()
