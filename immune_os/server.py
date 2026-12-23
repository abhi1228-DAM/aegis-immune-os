"""Loopback-only demonstration service, simulated actions exclusively."""
import argparse,errno,fcntl,http.client,json,os,sys
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from engine import Engine
from benchmark import run
ROOT=Path(__file__).resolve().parent
class LocalHTTPServer(ThreadingHTTPServer):
    # Small default listen backlog caused connection resets in concurrent tests.
    request_queue_size=128

def strict_object(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError('Duplicate JSON key')
        result[k]=v
    return result

def invalid_constant(value):
    raise ValueError('Non-finite JSON number')
def start(port,audit):
    identity=None
    auth_required=os.environ.get("AEGIS_AUTH")=="1"
    class Handler(BaseHTTPRequestHandler):
        def respond(self,obj,status=200):
            body=json.dumps(obj,allow_nan=False).encode()
            self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
        def host_ok(self):
            return self.headers.get('Host') in (f'127.0.0.1:{port}',f'localhost:{port}')
        def auth_role(self):
            if identity is None:return 'operator' if not auth_required else None
            return identity.authenticate(self.headers.get('Authorization'))
        def require(self,role):
            if role is None:self.respond({'error':'Authentication required'},401);return False
            if role!='operator':self.respond({'error':'Operator permission required'},403);return False
            return True
        def do_GET(self):
            if not self.host_ok():self.respond({'error':'Loopback only'},403);return
            if self.path=='/':
                self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write((ROOT/'index.html').read_bytes())
            elif self.path=='/health':self.respond({'service':'aegis-immune-os','auth_required':auth_required})
            elif not self.require(self.auth_role()):return
            elif self.path=='/state':self.respond({**engine.snapshot(),'advisory_mode':os.environ.get('AEGIS_NVIDIA_ADVISORY')=='1','combined_advisory':True,'isolation_mode':os.environ.get('AEGIS_ISOLATION')=='1','auth_required':auth_required})
            elif self.path=='/verify':self.respond(engine.verify())
            else:self.respond({'error':'Unknown route'},404)
        def do_POST(self):
            if not self.host_ok():self.respond({'error':'Loopback only'},403);return
            origin=self.headers.get('Origin')
            if origin and origin not in (f'http://127.0.0.1:{port}',f'http://localhost:{port}'):
                self.respond({'error':'Cross-origin request rejected'},403);return
            role=self.auth_role()
            if self.path=='/agent/check':
                if identity is None:self.respond({'error':'Authenticated agent endpoint disabled'},404);return
                if role is None:self.respond({'error':'Authentication required'},401);return
                if role=='operator':self.respond({'error':'Agent credential required'},403);return
            elif not self.require(role):return
            try:
                self.connection.settimeout(5)
                size=int(self.headers.get('Content-Length','0'))
                if not 0<=size<=16384:
                    # Drain only modest oversized payloads to allow a clean 400;
                    # huge bodies are rejected without unbounded reads.
                    if 16384<size<=65536:self.rfile.read(size)
                    raise ValueError('Size')
                raw=self.rfile.read(size)
                if len(raw)!=size:raise ValueError('Incomplete request')
                a=json.loads(raw or b'{}',object_pairs_hook=strict_object,parse_constant=invalid_constant)
            except (ValueError,TypeError,TimeoutError):self.respond({'error':'Invalid JSON'},400);return
            try:
                if self.path=='/agent/check':
                    if os.environ.get('AEGIS_ISOLATION')!='1':self.respond({'error':'Agent runtime unavailable'},503);return
                    from isolation.broker import submit
                    self.respond(submit(engine,{'worker':role,'proposal':a}))
                elif self.path=='/check':self.respond(engine.check(a))
                elif self.path=='/isolated/check' and os.environ.get('AEGIS_ISOLATION')=='1':
                    from isolation.broker import submit
                    self.respond(submit(engine,a))
                elif self.path=='/approval' and isinstance(a,dict) and set(a)=={'id','accept'} and isinstance(a['id'],str) and type(a['accept']) is bool:
                    self.respond(engine.approval(a['id'],a['accept']))
                elif self.path=='/kill' and isinstance(a,dict) and set(a)=={'active'} and type(a['active']) is bool:self.respond(engine.kill(a['active']))
                elif self.path=='/advisory' and os.environ.get('AEGIS_NVIDIA_ADVISORY')=='1' and isinstance(a,dict) and set(a)=={'backend','text'} and a['backend'] in ('nemotron','nemo','combined') and isinstance(a['text'],str) and 1<=len(a['text'])<=1200:
                    # Separate non-executing review channel; never acquires the action lock.
                    if a['backend']=='nemotron':
                        from nvidia_suite.semantic import classify
                        self.respond(classify(a['text']))
                    elif a['backend']=='nemo':
                        from nvidia_suite.nemo_review import review
                        self.respond(review(a['text']))
                    else:
                        from nvidia_suite.combined import combined
                        self.respond(combined(a['text']))
                elif self.path=='/benchmark' and a=={}:self.respond(run())
                else:self.respond({'error':'Unknown route or invalid schema'},404)
            except (ValueError,TypeError,OverflowError):self.respond({'error':'Invalid request'},400)
            except OSError:self.respond({'error':'Audit write failure; action not confirmed'},503)
    url=f'http://127.0.0.1:{port}/'
    # Bind before touching audit files or announcing startup.
    try:
        server=LocalHTTPServer(('127.0.0.1',port),Handler)
    except OSError as exc:
        if exc.errno!=errno.EADDRINUSE:
            print(f'Cannot bind {url}: {exc}',file=sys.stderr);return 1
        if gateway_responds(port):
            print(f'AEGIS Immune OS is already responding at {url}')
            print('Open the dashboard directly. No new server or audit was opened.')
            return 0
        print(f'Port {port} is already in use by another service (or its identity could not be verified).',file=sys.stderr)
        print('Choose a free port and a separate --audit path for another instance.',file=sys.stderr)
        return 1
    with server:
        audit=Path(audit).expanduser().resolve()
        lock_path=audit.with_name(audit.name+'.lock')
        try:
            audit.parent.mkdir(parents=True,exist_ok=True)
            lock_file=lock_path.open('a')
        except OSError as exc:
            # Keep existing fault-test behavior: a failed audit path starts fail-closed.
            print(f'Audit lock unavailable: {exc}; audit gateway will fail closed.',file=sys.stderr)
            if auth_required:return 1
            engine=Engine(audit)
            engine.integrity=False;engine.halted=True
            print(f'AEGIS Immune OS at {url} (fail closed)',flush=True)
            server.serve_forever()
            return 0
        with lock_file:
            try:fcntl.flock(lock_file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:
                print('This audit is already held by another gateway. Use a separate --audit path.',file=sys.stderr)
                return 1
            if auth_required:
                try:
                    from identity import Identity
                    identity=Identity(audit)
                except (OSError,ValueError):
                    print('Credential initialization failed; authenticated gateway not started.',file=sys.stderr);return 1
            engine=Engine(audit)
            print(f'AEGIS Immune OS at {url}',flush=True)
            if not engine.integrity:print('Audit integrity failure: gateway is fail closed.',file=sys.stderr)
            try:server.serve_forever()
            except KeyboardInterrupt:print('AEGIS stopped.',flush=True)
    return 0

def gateway_responds(port):
    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=1)
    try:
        conn.request('GET','/health')
        health=conn.getresponse()
        raw=health.read(16384)
        if health.status==200:
            try:
                if json.loads(raw).get('service')=='aegis-immune-os':return True
            except (ValueError,AttributeError):pass
        conn.close()
        conn=http.client.HTTPConnection('127.0.0.1',port,timeout=1)
        conn.request('GET','/verify')
        r=conn.getresponse()
        if r.status!=200:return False
        data=json.loads(r.read(16384))
        return isinstance(data,dict) and {'valid','entries','head','checkpoint_valid','checkpoint_scope'}<=data.keys() and data['checkpoint_scope']=='local HMAC'
    except (OSError,ValueError,http.client.HTTPException):return False
    finally:conn.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8893);p.add_argument('--audit',type=Path,default=ROOT/'runtime/phase9/audit.jsonl');a=p.parse_args()
    if not 1<=a.port<=65535:p.error('port must be between 1 and 65535')
    sys.exit(start(a.port,a.audit))
