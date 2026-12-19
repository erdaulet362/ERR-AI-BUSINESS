const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const html = fs.readFileSync('meeting.html', 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const nodes = new Map(), events = {}, winEvents = {}, requests = [];
function element() {
  return {value:'', textContent:'', hidden:false, children:[], listeners:{},
    addEventListener(k,f){this.listeners[k]=f},
    append(...x){this.children.push(...x)}, replaceChildren(){this.children=[]},
    remove(){}, click(){this.listeners.click?.()}};
}
const document = {hidden:false,body:element(),getElementById(id){
  if(!nodes.has(id))nodes.set(id,element());return nodes.get(id);
}, createElement:element, addEventListener(k,f){events[k]=f}};
let instance,starts=0,aborts=0;
class Speech {
  constructor(){instance=this}
  start(){starts++;this.onstart?.()}
  abort(){aborts++;this.onend?.()}
}
const window={SpeechRecognition:Speech,addEventListener(k,f){winEvents[k]=f}};
const ctx={window,document,fetch:async(path,options)=>{
  requests.push({path,method:options?.method});
  return {ok:false,status:401,json:async()=>({error:'not signed in'})};
}, setInterval:()=>1,clearInterval:()=>{},setTimeout:()=>{},console};
vm.runInNewContext(script,ctx);
const get=id=>document.getElementById(id);
assert.equal(starts,0,'mic never starts on load');
get('voiceLang').value='ru-RU';
get('dictate').click();
assert.equal(starts,1);
assert.equal(instance.lang,'ru-RU');
instance.onresult({results:[{isFinal:true,0:{transcript:'Тестовое задание'}}]});
assert.equal(get('brief').value,'Тестовое задание');
assert.equal(requests.filter(r=>r.method==='POST').length,0,'no auto-submit');
get('stop').click();
assert.equal(aborts,1);
instance.onresult({results:[{isFinal:true,0:{transcript:'late result'}}]});
assert.equal(get('brief').value,'Тестовое задание','late result ignored');
get('dictate').click();
document.hidden=true;events.visibilitychange();
assert.equal(aborts,2);
delete window.SpeechRecognition;
get('dictate').click();
assert.equal(starts,2,'unsupported browser does not start');
assert.match(get('voiceStatus').textContent,/диктовка/);
console.log('Voice controls: 7 assertions groups passed');
