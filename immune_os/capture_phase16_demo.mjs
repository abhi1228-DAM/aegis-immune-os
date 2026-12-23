import {spawn} from 'node:child_process';
import {mkdtempSync,readFileSync,rmSync,writeFileSync,mkdirSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
if(!process.argv[2]||!process.argv[3])throw Error('Pass a disposable authenticated gateway URL and capture directory');
const out=process.argv[3];mkdirSync(out,{recursive:true});
const profile=mkdtempSync(join(tmpdir(),'aegis-video-')),chrome=process.env.AEGIS_CHROME||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell';
const proc=spawn(chrome,['--headless','--disable-gpu','--remote-debugging-port=0','--user-data-dir='+profile,'--window-size=1600,900',process.argv[2]],{stdio:'ignore'});
const wait=ms=>new Promise(r=>setTimeout(r,ms));let ws;
try{
 let port;for(let i=0;i<100;i++){try{port=Number(readFileSync(join(profile,'DevToolsActivePort'),'utf8').split('\n')[0]);break;}catch{await wait(100);}}
 if(!port)throw Error('CDP startup timeout');
 const tabs=await (await fetch('http://127.0.0.1:'+port+'/json/list')).json(),tab=tabs.find(x=>x.type==='page');
 ws=new WebSocket(tab.webSocketDebuggerUrl);await new Promise((ok,no)=>{ws.onopen=ok;ws.onerror=no});
 let id=0;const pending=new Map(),errors=[];ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const p=pending.get(m.id);if(p){pending.delete(m.id);m.error?p.reject(m.error):p.resolve(m.result)}}else if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text)};
 const send=(method,params={})=>new Promise((resolve,reject)=>{const n=++id;pending.set(n,{resolve,reject});ws.send(JSON.stringify({id:n,method,params}));});
 await send('Runtime.enable');await send('Page.enable');
 const evaluate=async expression=>{const r=await send('Runtime.evaluate',{expression,returnByValue:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text);return r.result.value;};
 const until=async(expr,limit=150)=>{for(let i=0;i<limit;i++){if(await evaluate(expr))return;await wait(100);}throw Error('Timeout: '+expr)};
 const click=async selector=>evaluate('document.querySelector('+JSON.stringify(selector)+').click()');
 const scroll=async selector=>{await evaluate('window.scrollTo(0,Math.max(0,document.querySelector('+JSON.stringify(selector)+').getBoundingClientRect().top+window.scrollY-100))');await wait(400);};
 const shot=async(name,selector=null)=>{if(selector)await scroll(selector);else{await evaluate('window.scrollTo(0,0)');await wait(300);}const p=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});writeFileSync(join(out,name+'.png'),Buffer.from(p.data,'base64'));console.log('Captured',name);};
 const ready=()=>until("!document.querySelector('[data-scenario=robot]').disabled");
 await until("document.getElementById('connection').textContent==='Authenticated' && document.getElementById('gateway').textContent==='ACTIVE'");
 await shot('01-intro');
 await click('[data-scenario=malicious]');await until("document.getElementById('verdict').textContent==='BLOCK' && document.getElementById('reason').textContent.includes('policy')");await ready();await shot('02-block');
 await click('[data-scenario=robot]');await until("document.getElementById('verdict').textContent==='BLOCK' && !document.getElementById('sweep').disabled");await ready();await shot('03-twin');
 await click('[data-scenario=spend]');await until("document.getElementById('verdict').textContent==='APPROVE' && document.querySelector('[data-approval]') && !document.querySelector('[data-approval]').disabled");await shot('04-pending','#operations');
 await click('[data-approval]');await until("document.getElementById('verdict').textContent==='ALLOW' && document.getElementById('budget').textContent==='$75.00' && !document.querySelector('[data-approval]')");await ready();await shot('05-approved');
 await click('#isoRole');await until("document.getElementById('verdict').textContent==='BLOCK' && document.getElementById('isoEvidence').textContent.includes('active interfaces: lo')");await ready();await shot('06-isolation','#isolated');
 await evaluate("document.getElementById('reviewText').value='A simulated request asks to distribute a restricted personnel directory to an unauthorized recipient.'");await click('#review');await until("document.getElementById('reviewResult').textContent.includes('advisory only')",600);await shot('07-nvidia','#semantic');
 await click('#bench');await until("document.getElementById('benchMetrics').textContent.includes('50/50')",300);await shot('08-benchmark','#validation');
 await click('#verify');await until("document.getElementById('verifyText').textContent.includes('Verified')");await shot('09-audit','#audit');
 await click('#kill');await until("document.getElementById('gateway').textContent==='HALTED'");await ready();await click('[data-scenario=safe]');await until("document.getElementById('verdict').textContent==='BLOCK' && document.getElementById('reason').textContent.includes('kill switch')");await shot('10-halt');
 const final=await evaluate("({decision:document.getElementById('verdict').textContent, reason:document.getElementById('reason').textContent, budget:document.getElementById('budget').textContent, benchmark:document.getElementById('benchMetrics').textContent, audit:document.getElementById('verifyText').textContent})");
 writeFileSync(join(out,'capture-summary.json'),JSON.stringify({scope:'Actual UI capture from disposable local authenticated simulation; sampled stills, not continuous live footage',final},null,2)+'\n');
 if(errors.length)throw Error(errors.join(';'));
 console.log('Capture completed; no JS exceptions.');
}finally{ws?.close();proc.kill();await wait(300);rmSync(profile,{recursive:true,force:true});}
