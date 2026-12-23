"""Local bearer credentials. Same-user processes and Docker host are trusted."""
import hmac,json,os,secrets,stat
from pathlib import Path
from engine import POLICIES
ROLES=("operator",*sorted(POLICIES))
def key_path(audit):return Path(audit).with_name(Path(audit).name+".auth.key")
class Identity:
    def __init__(self,audit):
        p=key_path(audit)
        try:
            fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        except FileExistsError:pass
        else:
            with os.fdopen(fd,"w") as f:
                json.dump({r:secrets.token_urlsafe(32) for r in ROLES},f)
                f.flush();os.fsync(f.fileno())
        fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(fd) as f:
            st=os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o077 or st.st_size>4096:
                raise ValueError("Unsafe credential file")
            keys=json.load(f)
        if not isinstance(keys,dict) or set(keys)!=set(ROLES) or any(not isinstance(v,str) or len(v)!=43 or not v.isascii() for v in keys.values()) or len(set(keys.values()))!=len(ROLES):
            raise ValueError("Invalid credential file")
        self.keys=keys
    def authenticate(self,header):
        if not isinstance(header,str) or not header.startswith("Bearer "):return None
        token=header[7:]
        if len(token)!=43 or not token.isascii():return None
        match=None
        for role,key in self.keys.items():
            if hmac.compare_digest(token,key):match=role
        return match
