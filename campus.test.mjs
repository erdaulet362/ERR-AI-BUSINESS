import {spawn,execFileSync} from 'node:child_process'
import {mkdtempSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {randomUUID} from 'node:crypto'
const env={...process.env,CAMPUS_DIR:mkdtempSync(join(tmpdir(),'campustest-')),PORT:'18879'}
const origin='http://127.0.0.1:'+env.PORT
const server=spawn(process.execPath,['campus.mjs'],{env,stdio:['ignore','pipe','inherit']})
const password=randomUUID()
function client(login){
 let cookie=''
 return async(action,fields={},status=200)=>{
 const r=await fetch(origin+'/api',{method:'POST',headers:{origin,cookie,'Content-Type':'application/json'},body:JSON.stringify({login,password,name:login,action,...fields})})
 const result=await r.json()
 assert.equal(r.status,status,action+JSON.stringify(result))
 if(r.headers.get('set-cookie'))cookie=r.headers.get('set-cookie').split(';')[0]
 return result
 }
}
try{
 await new Promise((ok,no)=>{server.stdout.once('data',ok);server.once('exit',no)})
 const a=client('alice'),b=client('bob'),t=client('teacher'),admin=client('admin')
 await a('state',{},401)
 for(const c of [a,b,t,admin])await c('register',{role:'admin'})
 await a('register',{},400)
 await a('grades',{grades:[100,100,100,100]},403)
 for(const [c,role] of [[t,'teacher'],[admin,'admin']]){
 execFileSync(process.execPath,['campus.mjs','role',role,role],{env})
 await c('state',{},401)
 await c('login')
 }
 await t('lesson',{},403)
 await admin('lesson',{day:1,time:'09:00',course:0,room:'A'})
 await t('add',{course:0,title:'Question'})
 await a('answer',{task:1,answer:'private'})
 await a('quiz',{a:1,b:0})
 await t('mark',{id:1,task:1,points:90})
 await t('grades',{id:1,grades:[90,null,80,100]})
 const other=await b('state',{id:1})
 assert.equal(other.tasks[0].answer,null)
 assert.equal(other.grades[0],null)
 assert.equal(other.quiz,null)
 await a('logout')
 await a('state',{},401)
 await a('login',{password:randomUUID()},401)
 await a('login')
 const mine=await a('state')
 assert.equal(mine.tasks[0].points,90)
 assert.equal(mine.grades[0],90)
 assert.equal(mine.quiz,2)
 assert.equal(mine.lessons.length,1)
 console.log('PASS')
}finally{server.kill()}
