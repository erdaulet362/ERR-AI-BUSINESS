import {createServer} from 'node:http'
import {DatabaseSync} from 'node:sqlite'
import {randomBytes,scrypt,timingSafeEqual,createHash} from 'node:crypto'
import {promisify} from 'node:util'
import {readFileSync,mkdirSync} from 'node:fs'
import {homedir} from 'node:os'
import {join} from 'node:path'

const dir=process.env.CAMPUS_DIR||join(homedir(),'.err-campus')
mkdirSync(dir,{recursive:true,mode:0o700})
const db=new DatabaseSync(join(dir,'campus.sqlite'))
db.exec(`
 PRAGMA busy_timeout=4000;
 CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,login TEXT UNIQUE,name TEXT,salt TEXT,hash BLOB,role TEXT DEFAULT 'student',grades TEXT DEFAULT '[null,null,null,null]',quiz INTEGER);
 CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER,expires INTEGER);
 CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,course INTEGER,title TEXT);
 CREATE TABLE IF NOT EXISTS answers(uid INTEGER,task INTEGER,answer TEXT,points INTEGER,PRIMARY KEY(uid,task));
 CREATE TABLE IF NOT EXISTS lessons(id INTEGER PRIMARY KEY AUTOINCREMENT,day INTEGER,time TEXT,course INTEGER,room TEXT,UNIQUE(day,time));
`)
const run=(sql,...args)=>db.prepare(sql).run(...args)
const one=(sql,...args)=>db.prepare(sql).get(...args)
const all=(sql,...args)=>db.prepare(sql).all(...args)
if(process.argv[2]==='role'){
 const [login,role]=process.argv.slice(3)
 if(!['student','teacher','admin'].includes(role)||!run('UPDATE users SET role=? WHERE login=?',role,login).changes)throw Error('Check login and role')
 run('DELETE FROM sessions WHERE uid=(SELECT id FROM users WHERE login=?)',login)
 console.log('Role updated')
 process.exit(0)
}
const html=readFileSync(new URL('campus.html',import.meta.url))
const port=Number(process.env.PORT||8787)
const origin='http://127.0.0.1:'+port
const random=()=>randomBytes(32).toString('hex')
const digest=x=>createHash('sha256').update(x).digest('hex')
const derive=(p,s)=>promisify(scrypt)(p,s,64,{N:32768,r:8,p:3,maxmem:64*1024*1024})
function check(ok,message='Деректерді тексеріңіз.',status=400){if(!ok)throw {message,status}}
function valid(v,n){return typeof v==='string'&&v.trim()&&v.length<=n}
const num=(x,max)=>Number.isInteger(x)&&x>=0&&x<=max
let attempts=[]
createServer(async(req,res)=>{
 res.setHeader('Cache-Control','no-store')
 res.setHeader('Content-Security-Policy',"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
 if(req.url==='/'&&req.method==='GET'){res.setHeader('Content-Type','text/html; charset=utf-8');return res.end(html)}
 res.setHeader('Content-Type','application/json')
 const send=x=>res.end(JSON.stringify(x))
 try{
  check(req.url==='/api'&&req.method==='POST'&&req.headers.origin===origin&&req.headers['content-type']==='application/json','Сұрау қабылданбады.',403)
  let body=''
  req.setEncoding('utf8')
  for await(const chunk of req){body+=chunk;check(body.length<=16000)}
  let f
  try{f=JSON.parse(body)}catch{check(false)}
  check(f&&typeof f.action==='string')
  const a=f.action
  const token=digest(req.headers.cookie?.match(/(?:^|; *)campus=([a-f0-9]{64})(?:;|$)/)?.[1]||'')
  const cookie=(value,age)=>res.setHeader('Set-Cookie','campus='+value+'; HttpOnly; SameSite=Strict; Path=/; Max-Age='+age)
  if(a==='logout'){run('DELETE FROM sessions WHERE token=?',token);cookie('',0);return send({})}
  if(a==='login'||a==='register'){
   attempts=attempts.filter(t=>Date.now()-t<60000)
   check(attempts.length<20,'Бір минуттан кейін қайталаңыз.',429)
   attempts.push(Date.now())
   check(typeof f.login==='string'&&/^[a-zA-Z0-9_.-]{3,48}$/.test(f.login)&&valid(f.password,128)&&f.password.length>=12,'Логин 3–48 латын әрпінен, саннан немесе . _ - белгілерінен, құпиясөз 12–128 таңбадан тұруы керек.')
   const login=f.login.toLowerCase()
   const old=one('SELECT * FROM users WHERE login=?',login)
   const salt=a==='login'&&old?old.salt:random()
   const hash=await derive(f.password,salt)
   let id
   if(a==='register'){
    check(valid(f.name,100))
    const row=run('INSERT OR IGNORE INTO users(login,name,salt,hash) VALUES(?,?,?,?)',login,f.name.trim(),salt,hash)
    check(row.changes,'Бұл логин тіркелген.')
    id=row.lastInsertRowid
   }else{
    check(old&&timingSafeEqual(old.hash,hash),'Логин немесе құпиясөз қате.',401)
    id=old.id
   }
   const secret=random()
   run('DELETE FROM sessions WHERE expires<=? OR token=?',Date.now(),token)
   run('INSERT INTO sessions VALUES(?,?,?)',digest(secret),id,Date.now()+28800000)
   cookie(secret,28800)
   return send({})
  }
  const u=one('SELECT id,name,role,login FROM users JOIN sessions ON users.id=sessions.uid WHERE token=? AND expires>?',token,Date.now())
  check(u,'Жүйеге кіріңіз.',401)
  const student=u.role==='student',admin=u.role==='admin',staff=!student
  const permit=ok=>check(ok,'Рұқсат жоқ.',403)
  const list=staff?all("SELECT id,name,login FROM users WHERE role='student' ORDER BY name"):[]
  const id=student?u.id:(f.id??list[0]?.id??0)
  const target=one("SELECT id,name,grades,quiz FROM users WHERE id=? AND role='student'",id)
  if(a==='state'){
   return send({u,list,id,name:target?.name||'',grades:JSON.parse(target?.grades||'[null,null,null,null]'),quiz:target?.quiz??null,
    lessons:all('SELECT * FROM lessons ORDER BY day,time').map(l=>[l.day,l.time,l.course,l.room,l.id]),
    tasks:all('SELECT t.*,a.answer,a.points FROM tasks t LEFT JOIN answers a ON a.task=t.id AND a.uid=? ORDER BY t.id',id)})
  }
  if(a==='add'){
   permit(staff);check(num(f.course,3)&&valid(f.title,120))
   run('INSERT INTO tasks(course,title) VALUES(?,?)',f.course,f.title)
  }else if(a==='answer'){
   permit(student);check(valid(f.answer,3000)&&one('SELECT id FROM tasks WHERE id=?',f.task))
   check(run('INSERT OR IGNORE INTO answers(uid,task,answer) VALUES(?,?,?)',u.id,f.task,f.answer).changes,'Жауап тапсырылған.')
  }else if(a==='quiz'){
   permit(student);check(num(f.a,2)&&num(f.b,2))
   check(run('UPDATE users SET quiz=? WHERE id=? AND quiz IS NULL',Number(f.a===1)+Number(f.b===0),u.id).changes,'Тест аяқталған.')
  }else if(a==='grades'){
   permit(staff&&target);check(Array.isArray(f.grades)&&f.grades.length===4&&f.grades.every(x=>x===null||num(x,100)))
   run('UPDATE users SET grades=? WHERE id=?',JSON.stringify(f.grades),id)
  }else if(a==='mark'){
   permit(staff&&target);check(num(f.points,100))
   check(run('UPDATE answers SET points=? WHERE task=? AND uid=?',f.points,f.task,id).changes)
  }else if(a==='profile'){
   permit(admin&&target);check(valid(f.student,100))
   run('UPDATE users SET name=? WHERE id=?',f.student,id)
  }else if(a==='lesson'){
   permit(admin);check(num(f.day,6)&&num(f.course,3)&&valid(f.room,120)&&/^([01]\d|2[0-3]):[0-5]\d$/.test(f.time))
   check(run('INSERT OR IGNORE INTO lessons(day,time,course,room) VALUES(?,?,?,?)',f.day,f.time,f.course,f.room).changes,'Бұл уақытта сабақ бар.')
  }else if(a==='remove'){
   permit(admin);run('DELETE FROM lessons WHERE id=?',f.lesson)
  }else check(false)
  send({})
 }catch(e){res.statusCode=e.status||500;send({error:e.status?e.message:'Сервер қатесі.'})}
}).listen(port,'127.0.0.1',()=>console.log(origin))
