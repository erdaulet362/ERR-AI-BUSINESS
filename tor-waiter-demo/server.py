from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json, os, secrets, time, threading
from urllib.parse import urlsplit
rooms={}; lock=threading.RLock()
HTML='''<!doctype html><html lang="kk"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>TÖR • Қызмет көрсету сынағы</title><style>
:root{color-scheme:dark;font-family:system-ui,sans-serif;background:#141310;color:#f6f1e6}*{box-sizing:border-box}body{margin:0;padding:24px 18px env(safe-area-inset-bottom);max-width:480px;margin:auto}header{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #494030;padding-bottom:16px}h1{font:500 34px Georgia;letter-spacing:8px;color:#dec79b;margin:0}small,p{color:#c1b8a8;line-height:1.5}h2{font-size:25px;margin:24px 0 12px}button,select,input{font:inherit;border-radius:12px;padding:15px;width:100%;margin:6px 0;border:1px solid #63563d;background:#29251e;color:#f6f1e6}button{cursor:pointer;font-weight:600}button.primary{background:#dec79b;color:#17130e;border:none}button:disabled{opacity:.45}.card{background:#211e18;border:1px solid #494030;border-radius:16px;margin:12px 0;padding:16px}.tag{font-size:12px;color:#dec79b;letter-spacing:1px}.line{display:flex;justify-content:space-between;gap:10px;align-items:center}.line strong{font-size:21px}.status{color:#dec79b;font-size:13px}a{color:#dec79b;overflow-wrap:anywhere}#msg{min-height:24px;color:#dec79b}footer{margin-top:24px}button:focus-visible{outline:2px solid white}
</style><header><h1>TÖR</h1><small>TEST MODE</small></header><main id="app"></main><p id="msg" role="status"></p><footer><small>Сынақ ортасы. Нақты мейрамханаға хабарлама немесе тапсырыс жіберілмейді. Бөлме деректері 2 сағатқа дейін уақытша сақталады.</small></footer><script>
const app=document.querySelector('#app'), msg=document.querySelector('#msg');let auth=location.hash.slice(1), prev=new Set(), audio, busy=false;
const say=t=>msg.textContent=t;
async function api(path,body={}){const r=await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...body,token:auth})});if(!r.ok){let x=await r.json().catch(()=>({}));throw Error(x.error||'Байланыс қатесі');}return r.json();}
function el(tag,txt,cls){let e=document.createElement(tag);if(txt!=null)e.textContent=txt;if(cls)e.className=cls;return e;}
function button(txt,fn,primary=false){let b=el('button',txt,primary?'primary':'');b.onclick=async()=>{b.disabled=true;try{await fn()}catch(e){say(e.message)}finally{b.disabled=false}};return b;}
function linkBox(label,token){let c=el('div',null,'card');c.append(el('div',label,'tag'));let url=location.origin+'/#'+token;let a=el('a','Сілтемені ашу');a.href=url;c.append(a,button('Сілтемені көшіру',async()=>{if(navigator.clipboard)await navigator.clipboard.writeText(url);else{const i=el('input');i.value=url;c.append(i);i.select();document.execCommand('copy');i.remove()}say('Көшірілді')}));if(navigator.share)c.append(button('Бөлісу',()=>navigator.share({title:label,url})));return c;}
function home(){app.replaceChildren(el('h2','Даяшы шақыру жүйесі'),el('p','Екі телефонды бір сынақ бөлмесіне қосыңыз. Біреуі — клиент, екіншісі — қызметкер.'));app.append(button('Жаңа сынақ бөлмесін ашу',async()=>{const r=await api('room');app.replaceChildren(el('h2','Сынақ бөлмесі дайын'),el('p','Клиент сілтемесін бірінші телефонда ашып, қызметкер сілтемесін екінші телефонға жіберіңіз.'),linkBox('КЛИЕНТ',r.customer),linkBox('ДАЯШЫ',r.staff));say('Екі сілтемені сақтап алыңыз.')},true));}
let role,tableSel,list,conn;
function beep(){if(!audio||audio.state!=='running')return;let o=audio.createOscillator(),g=audio.createGain();o.connect(g);g.connect(audio.destination);o.frequency.value=880;g.gain.value=.12;o.start();o.stop(audio.currentTime+.25);}
function init(r){role=r.role;app.replaceChildren(el('h2',role==='staff'?'Қызметкерлер панелі':'Қош келдіңіз!'));conn=el('p','Байланыс орнатылды','status');app.append(conn);if(role==='customer'){app.append(el('p','Үстел нөмірі'));tableSel=el('select');for(let i=1;i<=30;i++){let o=el('option','№'+i+' үстел');o.value=i;tableSel.append(o)}tableSel.value='7';tableSel.onchange=refresh;app.append(tableSel,button('Даяшы шақыру',()=>send('waiter'),true),button('Есепшот сұрау',()=>send('bill')))}else{app.append(button('Дыбысты қосу',async()=>{audio=audio||new (window.AudioContext||window.webkitAudioContext)();await audio.resume();beep();say('Дыбыс қосылды')},true))}list=el('section');app.append(list);draw(r.calls);}
async function send(type){await api('call',{table:Number(tableSel.value),type});say('Сұраныс жіберілді');await refresh()}
const labels={new:'Жаңа',accepted:'Қабылданды',done:'Орындалды'};
function draw(calls){if(role==='staff'){for(const c of calls){if(c.status==='new'&&!prev.has(c.id))beep();prev.add(c.id)}}list.replaceChildren();const rows=calls.filter(c=>role==='staff'||c.table===Number(tableSel.value)).slice().reverse();if(!rows.length){list.append(el('p','Жаңа сұраныс жоқ'));return;}for(const c of rows){let box=el('div',null,'card'),line=el('div',null,'line');line.append(el('strong','№'+c.table+' үстел'),el('span',labels[c.status],'status'));box.append(line,el('p',c.type==='waiter'?'Даяшы шақыру':'Есепшот сұрау'));if(role==='staff'&&c.status!=='done')box.append(button(c.status==='new'?'Қабылдау':'Орындалды',async()=>{await api('status',{id:c.id,status:c.status==='new'?'accepted':'done'});await refresh()},true));list.append(box)}}
async function refresh(){if(busy)return;busy=true;try{let r=await api('read');if(!role)init(r);else draw(r.calls);conn.textContent='Байланыс бар • '+new Date().toLocaleTimeString('kk-KZ')}catch(e){if(conn)conn.textContent='Байланыс жоқ • '+e.message;else say(e.message)}finally{busy=false}}
if(auth){refresh();setInterval(refresh,2000);document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()})}else home();
</script></html>'''
def cleanup():
    now=time.time()
    for k in list(rooms):
        if now-rooms[k]['created']>7200: del rooms[k]
def locate(token):
    if not isinstance(token,str) or len(token)>128:return None,None
    for r in rooms.values():
        if secrets.compare_digest(token,r['customer']):return r,'customer'
        if secrets.compare_digest(token,r['staff']):return r,'staff'
    return None,None
class Handler(BaseHTTPRequestHandler):
    def reply(self,status,data,kind='application/json'):
        b=data.encode() if isinstance(data,str) else json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type',kind+'; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.end_headers();self.wfile.write(b)
    def do_GET(self):
        p=urlsplit(self.path).path
        if p=='/healthz':return self.reply(200,{'ok':True})
        if p=='/':return self.reply(200,HTML,'text/html')
        self.reply(404,{'error':'Табылмады'})
    def do_POST(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n<1 or n>4096:return self.reply(400,{'error':'Сұраныс жарамсыз'})
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError()
        except Exception:return self.reply(400,{'error':'Сұраныс жарамсыз'})
        p=urlsplit(self.path).path
        with lock:
            cleanup()
            if p=='/api/room':
                if len(rooms)>=100:return self.reply(429,{'error':'Сынақ бөлмелері толды'})
                r={'customer':secrets.token_urlsafe(24),'staff':secrets.token_urlsafe(24),'created':time.time(),'calls':[]}
                rooms[secrets.token_hex(12)]=r
                return self.reply(201,{k:r[k] for k in ('customer','staff')})
            r,role=locate(d.get('token'))
            if not r:return self.reply(403,{'error':'Бөлме жарамсыз немесе мерзімі аяқталды'})
            if p=='/api/read':return self.reply(200,{'role':role,'calls':r['calls']})
            if p=='/api/call' and role=='customer':
                t=d.get('table');typ=d.get('type')
                if type(t)!=int or not 1<=t<=30 or typ not in ('waiter','bill'):return self.reply(400,{'error':'Үстел немесе сұраныс қате'})
                if any(c['table']==t and c['type']==typ and c['status']!='done' for c in r['calls']):return self.reply(409,{'error':'Бұл сұраныс бұрын жіберілген'})
                if len(r['calls'])>=100:return self.reply(429,{'error':'Сынақ лимиті аяқталды'})
                r['calls'].append({'id':secrets.token_hex(8),'table':t,'type':typ,'status':'new'})
                return self.reply(201,{'ok':True})
            if p=='/api/status' and role=='staff':
                for c in r['calls']:
                    if c['id']==d.get('id') and (c['status'],d.get('status')) in [('new','accepted'),('accepted','done')]:
                        c['status']=d['status'];return self.reply(200,{'ok':True})
                return self.reply(409,{'error':'Мәртебені өзгерту мүмкін емес'})
            self.reply(403,{'error':'Рұқсат жоқ'})
    def log_message(self,fmt,*args):pass
if __name__=='__main__':
    ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','8080'))),Handler).serve_forever()
