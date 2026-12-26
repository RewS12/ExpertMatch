const {chromium}=require('playwright')
const {spawn}=require('child_process')
const users=require('./demo.json')
;(async()=>{
 const b=await chromium.launch({channel:'chrome'})
 let ff
 try{
 const url='http://127.0.0.1:3080/'
 async function login(role){
 const p=await b.newPage({viewport:{width:1140,height:720}})
 p.setDefaultTimeout(9000)
 const email=role+'@example.org'
 const res=await p.request.post(url+'api/auth',{headers:{'X-ExpertMatch':'1'},data:{email,password:users[email]}})
 if(!res.ok())throw Error('auth')
 await p.goto(url);await p.waitForSelector('.card')
 return p
 }
 const a=await login('admin'),s=await login('startup')
 await a.getByText('Админка ОСП').click()
 const anna=a.locator('details').filter({hasText:'Анна Ветрова'}).first()
 await anna.waitFor()
 await anna.evaluate(el=>window.scrollTo(0,el.getBoundingClientRect().top+scrollY-165))
 await anna.locator('summary').click()
 await anna.screenshot({path:'web/public/moderation.png'})
 await anna.locator('summary').click()
 ff=spawn(process.argv[2],['-y','-loglevel','error','-f','image2pipe','-framerate','8','-i','-','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','web/public/ExpertMatch-demo.mp4'],{windowsHide:true,stdio:['pipe','inherit','inherit']})
 const done=new Promise(resolve=>ff.on('close',resolve))
 async function frames(p,count){const buf=await p.screenshot();for(let i=0;i<count;i++)ff.stdin.write(buf)}
 await frames(s,13)
 for(const [q,n] of [['Запустить пилот на заводе','Анна Ветрова'],['Проверить точность модели','Илья Соколов']]){
 await s.evaluate(()=>window.scrollTo(0,0))
 await s.fill('.search input','')
 for(let j=2;j<q.length+2;j+=2){await s.fill('.search input',q.slice(0,j));await frames(s,1)}
 await frames(s,6)
 await s.click('.search .red')
 await s.locator('.card').first().filter({hasText:n}).locator('.hit').first().waitFor()
 const y=await s.locator('.bar').first().evaluate(el=>el.offsetTop)
 for(let j=1;j<=7;j++){await s.evaluate(y=>scrollTo(0,y),y*j/7);await frames(s,1)}
 await frames(s,20)
 }
 await s.locator('.card').first().click()
 const t='Как проверить точность распознавания дефектов при разном освещении?'
 for(let i=4;i<t.length+4;i+=4){await s.fill('textarea',t.slice(0,i));await frames(s,1)}
 await frames(s,23)
 await a.evaluate(()=>scrollTo(0,0))
 await frames(a,13)
 await anna.evaluate(el=>window.scrollTo(0,el.getBoundingClientRect().top+scrollY-165))
 await frames(a,6)
 await anna.locator('summary').click()
 await frames(a,28)
 ff.stdin.end()
 console.log('ffmpeg',await done)
 }finally{ff?.stdin.end();await b.close()}
})()
