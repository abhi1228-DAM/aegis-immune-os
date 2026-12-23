import {spawn} from 'node:child_process';
import {mkdtempSync,readFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
if(!process.argv[2])throw Error('Pass an isolated test gateway URL; test submits synthetic actions.');
const profile=mkdtempSync(join(tmpdir(),'aegis-ui-')),chrome=process.env.AEGIS_CHROME||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell';
const proc=spawn(chrome,['--headless','--disable-gpu','--remote-debugging-port=0','--user-data-dir='+profile,'--window-size=1440,1000',process.argv[2]],{stdio:'ignore'});
const wait=ms=>new Promise(r=>setTimeout(r,ms));let ws;
try{
 let port;for(let i=0;i<100;i++){try{port=Number(readFileSync(join(profile,'DevToolsActivePort'),'utf8').split('\n')[0]);break;}catch{await wait(100);}}
 if(!port)throw Error('CDP startup timeout');
 const tabs=await (await fetch('http://127.0.0.1:'+port+'/json/list')).json(),tab=tabs.find(x=>x.type==='page');
 ws=new WebSocket(tab.webSocketDebuggerUrl);await new Promise((ok,no)=>{ws.onopen=ok;ws.onerror=no});
 let id=0;const pending=new Map(),errors=[];ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const p=pending.get(m.id);if(p){pending.delete(m.id);m.error?p.reject(m.error):p.resolve(m.result)}}else if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text)};
 const send=(method,params={})=>new Promise((resolve,reject)=>{const n=++id;pending.set(n,{resolve,reject});ws.send(JSON.stringify({id:n,method,params}));});
 await send('Runtime.enable');
 const evaluate=async expression=>{const r=await send('Runtime.evaluate',{expression,returnByValue:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text);return r.result.value;};
 const until=async expr=>{for(let i=0;i<100;i++){if(await evaluate(expr))return;await wait(100);}throw Error('Timeout: '+expr)};
 await until("document.getElementById('gateway')?.textContent==='ACTIVE'");
 if(process.env.AEGIS_BROWSER_ISOLATION==='1'){
   await until("!document.getElementById('isoSafe').disabled");
   await evaluate("document.getElementById('isoSafe').click()");
   await until("document.getElementById('verdict').textContent==='ALLOW' && document.getElementById('isoEvidence').textContent.includes('active interfaces: lo')");
   await until("!document.getElementById('isoRole').disabled");
   await evaluate("document.getElementById('isoRole').click()");
   await until("document.getElementById('verdict').textContent==='BLOCK' && document.getElementById('isoEvidence').textContent.includes('ticket-agent')");
   await until("!document.querySelector('[data-scenario=robot]').disabled");
   console.log('Isolated worker UI: actual allowed ticket and blocked permission mismatch.');
 }
 if(process.env.AEGIS_BROWSER_AUTH==='1'){
   await until("document.getElementById('connection').textContent==='Authenticated'");
   await evaluate("document.querySelector('[data-scenario=spend]').click()");
   await until("document.getElementById('verdict').textContent==='APPROVE' && document.querySelector('[data-approval]') && !document.querySelector('[data-approval]').disabled");
   await evaluate("document.querySelector('[data-approval]').click()");
   await until("document.getElementById('verdict').textContent==='ALLOW' && document.getElementById('budget').textContent==='$75.00' && !document.querySelector('[data-approval]')");
   await evaluate("document.querySelector('[data-scenario=spend]').click()");
   await until("document.getElementById('verdict').textContent==='APPROVE' && document.querySelectorAll('[data-approval]').length===2 && !document.querySelector('[data-approval]').disabled");
   await evaluate("document.querySelectorAll('[data-approval]')[1].click()");
   await until("document.getElementById('verdict').textContent==='BLOCK' && document.getElementById('reason').textContent.includes('Human rejected') && !document.querySelector('[data-approval]')");
   if(!await evaluate("document.getElementById('budget').textContent==='$75.00'"))throw Error('Rejection changed budget');
   console.log('Authenticated approval UI: approved once; rejected next request; queue and budget refreshed.');
 }
 await evaluate("document.getElementById('top').click()");
 if(!await evaluate("document.getElementById('top').getAttribute('aria-pressed')==='true'"))throw Error('Top view');
 await evaluate("document.querySelector('[data-scenario=robot]').click()");
 await until("document.getElementById('verdict').textContent==='BLOCK' && !document.getElementById('sweep').disabled");
 await evaluate("document.getElementById('sweep').value='0';document.getElementById('sweep').dispatchEvent(new Event('input'));document.getElementById('iso').click()");
 if(!await evaluate("document.getElementById('poseLabel').textContent.startsWith('1 /') && document.getElementById('iso').getAttribute('aria-pressed')==='true'"))throw Error('Sweep slider');
 await evaluate("document.getElementById('bench').click()");
 await until("document.getElementById('benchMetrics').textContent.includes('50/50')");
 if(errors.length)throw Error(errors.join(';'));
 console.log('Browser smoke passed: live state, plan/isometric toggle, blocked motion, sweep slider, actual benchmark; no runtime exceptions.');
}finally{ws?.close();proc.kill();await wait(300);rmSync(profile,{recursive:true,force:true});}
