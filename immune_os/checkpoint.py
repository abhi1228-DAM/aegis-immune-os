"""Authenticated *local* checkpoint. Not an external or rollback-resistant trust anchor."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import tempfile

ZERO="0"*64
def encode(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def sync_dir(path):
    fd=os.open(path,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)

class Checkpoint:
    def __init__(self,audit):
        self.audit=Path(audit)
        self.key=self.audit.with_name(self.audit.name+".key")
        self.head=self.audit.with_name(self.audit.name+".checkpoint")
        self.secret=None
    def initialize(self):
        present=[p.exists() for p in (self.audit,self.key,self.head)]
        if not any(present):
            self.key.parent.mkdir(parents=True,exist_ok=True)
            fd=os.open(self.key,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,"wb") as f:
                self.secret=secrets.token_bytes(32);f.write(self.secret);f.flush();os.fsync(f.fileno())
            sync_dir(self.key.parent)
            self.write([])
        elif self.key.exists() and self.head.exists():
            if self.key.stat().st_mode & 0o077:raise OSError("Checkpoint key permissions too broad")
            self.secret=self.key.read_bytes()
            if len(self.secret)!=32:raise OSError("Invalid checkpoint key")
        else:
            raise OSError("Missing checkpoint or key; legacy audit requires separate migration")
    def body(self,events):
        return {"version":1,"count":len(events),"head":events[-1]["hash"] if events else ZERO}
    def signed(self,events):
        body=self.body(events)
        return {"body":body,"mac":hmac.new(self.secret,encode(body),hashlib.sha256).hexdigest()}
    def matches(self,events):
        try:
            if not self.secret or not self.key.exists() or self.key.stat().st_mode & 0o077:
                return False
            if not hmac.compare_digest(self.key.read_bytes(),self.secret):return False
            actual=json.loads(self.head.read_bytes())
            expected=self.signed(events)
            return actual["body"]==expected["body"] and hmac.compare_digest(actual["mac"],expected["mac"])
        except (OSError,ValueError,TypeError,KeyError):return False
    def write(self,events):
        fd,name=tempfile.mkstemp(prefix=".checkpoint-",dir=self.head.parent)
        try:
            with os.fdopen(fd,"wb") as f:
                f.write(encode(self.signed(events)));f.flush();os.fsync(f.fileno())
            os.replace(name,self.head)
            sync_dir(self.head.parent)
        finally:
            if os.path.exists(name):os.unlink(name)
