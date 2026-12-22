"""Startup regressions, using isolated processes and disposable audit paths."""
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from phase8_stress import server,post,get
from benchmark import spend

ROOT=Path(__file__).resolve().parent

def invoke(port,audit):
    return subprocess.run([sys.executable,str(ROOT/'server.py'),'--port',str(port),'--audit',str(audit)],
                          capture_output=True,text=True,timeout=5)

def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));return s.getsockname()[1]

class StartupTests(unittest.TestCase):
    def test_duplicate_port_preserves_audit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'audit.jsonl'
            with server(p) as port:
                self.assertTrue(post(port,'/check',spend(100))['executed'])
                before=get(port,'/verify')
                other=Path(d)/'unused.jsonl'
                r=invoke(port,other)
                self.assertEqual(r.returncode,0,r.stderr)
                self.assertIn('already responding',r.stdout)
                self.assertFalse(other.exists())
                self.assertFalse(other.with_name(other.name+'.key').exists())
                self.assertEqual(get(port,'/verify'),before)
    def test_foreign_port_rejected(self):
        with tempfile.TemporaryDirectory() as d, socket.socket() as s:
            s.bind(('127.0.0.1',0));s.listen()
            p=Path(d)/'unused.jsonl'
            r=invoke(s.getsockname()[1],p)
            self.assertNotEqual(r.returncode,0)
            self.assertIn('already in use',r.stderr)
            self.assertNotIn('Traceback',r.stderr)
            self.assertFalse(p.exists())
    def test_same_audit_second_port_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'audit.jsonl'
            with server(p) as port:
                before=get(port,'/verify')
                r=invoke(free_port(),p)
                self.assertNotEqual(r.returncode,0)
                self.assertIn('audit is already held',r.stderr)
                self.assertEqual(get(port,'/verify'),before)
            with server(p) as port:
                self.assertTrue(get(port,'/verify')['valid'])

if __name__=='__main__':unittest.main(verbosity=2)
