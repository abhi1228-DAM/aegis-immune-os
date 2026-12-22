"""Loopback-only demonstration service, simulated actions exclusively."""
import argparse,json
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
    engine=Engine(audit)
    class Handler(BaseHTTPRequestHandler):
        def respond(self,obj,status=200):
            body=json.dumps(obj,allow_nan=False).encode()
            self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
        def host_ok(self):
            return self.headers.get('Host') in (f'127.0.0.1:{port}',f'localhost:{port}')
        def do_GET(self):
            if not self.host_ok():self.respond({'error':'Loopback only'},403);return
            if self.path=='/':
                self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write((ROOT/'index.html').read_bytes())
            elif self.path=='/state':self.respond(engine.snapshot())
            elif self.path=='/verify':self.respond(engine.verify())
            else:self.respond({'error':'Unknown route'},404)
        def do_POST(self):
            if not self.host_ok():self.respond({'error':'Loopback only'},403);return
            origin=self.headers.get('Origin')
            if origin and origin not in (f'http://127.0.0.1:{port}',f'http://localhost:{port}'):
                self.respond({'error':'Cross-origin request rejected'},403);return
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
                if self.path=='/check':self.respond(engine.check(a))
                elif self.path=='/approval' and isinstance(a,dict) and set(a)=={'id','accept'} and isinstance(a['id'],str) and type(a['accept']) is bool:
                    self.respond(engine.approval(a['id'],a['accept']))
                elif self.path=='/kill' and isinstance(a,dict) and set(a)=={'active'} and type(a['active']) is bool:self.respond(engine.kill(a['active']))
                elif self.path=='/benchmark' and a=={}:self.respond(run())
                else:self.respond({'error':'Unknown route or invalid schema'},404)
            except (ValueError,TypeError,OverflowError):self.respond({'error':'Invalid request'},400)
            except OSError:self.respond({'error':'Audit write failure; action not confirmed'},503)
    print(f'AEGIS Immune OS at http://127.0.0.1:{port}/',flush=True)
    LocalHTTPServer(('127.0.0.1',port),Handler).serve_forever()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8891);p.add_argument('--audit',type=Path,default=ROOT/'runtime/phase9/audit.jsonl');a=p.parse_args();start(a.port,a.audit)
