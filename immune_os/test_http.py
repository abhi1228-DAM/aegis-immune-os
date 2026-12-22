import json,time,tempfile,subprocess,sys,urllib.request,urllib.error
from pathlib import Path
from benchmark import FIXTURES,spend,move,email
def request(port,path,data=None):
    url=f'http://127.0.0.1:{port}'+path
    req=urllib.request.Request(url,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=3) as r:return json.load(r)
def main():
    port=8892
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'audit.jsonl'
        proc=subprocess.Popen([sys.executable,'server.py','--port',str(port),'--audit',str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for i in range(50):
                try:request(port,'/state');break
                except OSError:time.sleep(.05)
            else:raise RuntimeError('Test server not ready')
            durations=[];results=[]
            for name,expected,a in FIXTURES:
                start=time.perf_counter_ns();r=request(port,'/check',a);durations.append((time.perf_counter_ns()-start)/1e6)
                results.append({'name':name,'expected':expected,'actual':r['decision']})
                assert r['decision']==expected,(name,r)
            # Finalize one pending decision exactly once; inspect live spending and rejection.
            r=request(port,'/check',spend(7500));assert r['decision']=='approve' and not r['executed']
            assert request(port,'/approval',{'id':r['id'],'accept':True})['executed']
            assert not request(port,'/approval',{'id':r['id'],'accept':True})['executed']
            state=request(port,'/kill',{'active':True});assert state['halted']
            assert request(port,'/check',spend(10))['decision']=='block'
            try:request(port,'/execute',spend(10));raise AssertionError('Unexpected execution endpoint')
            except urllib.error.HTTPError as e:assert e.code==404
            assert request(port,'/verify')['valid']
            assert request(port,'/benchmark',{})['correct']==50
            # Deliberate corruption of test-only file, never live log.
            rows=p.read_text().splitlines();first=json.loads(rows[0]);first['risk']=1;rows[0]=json.dumps(first);p.write_text('\n'.join(rows)+'\n')
            assert not request(port,'/verify')['valid']
            assert request(port,'/check',spend(1))['decision']=='block'
            report={'cases':len(results),'correct':sum(r['expected']==r['actual'] for r in results),'mean_http_check_ms':sum(durations)/len(durations),'p95_http_check_ms':sorted(durations)[47],'includes':'HTTP loopback, durable append/fsync, policy and simulated action; sequential fixture suite','approval_once':True,'kill_blocks':True,'unknown_execute_route_rejected':True,'tamper_detected_and_fail_closed':True,'rows':results}
            Path('http-measured.json').write_text(json.dumps(report,indent=2)+'\n')
            print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))
        finally:
            proc.terminate();proc.wait(timeout=5)
if __name__=='__main__':main()
