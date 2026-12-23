"""Simulation-only action gateway. No network, hardware, email or payment executors."""
import hashlib,json,math,os,re,threading,time,uuid
from pathlib import Path
from checkpoint import Checkpoint
from text_policy import classify

ZERO='0'*64
POLICIES={'ticket-agent':{'read_ticket','send_email'},'finance-agent':{'spend'},'robot-agent':{'move_arm'}}
ZONE=(1.15,.30,.34)
LINKS=(.85,.70)
LIMIT=25000
APPROVAL_TTL=300
MAX_PENDING=32
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def verify(events):
    prev=ZERO
    for i,e in enumerate(events):
        try:
            body={k:v for k,v in e.items() if k!='hash'}
            if e['seq']!=i+1 or e['prev']!=prev or digest(body)!=e['hash']:return False,i+1
            prev=e['hash']
        except (KeyError,TypeError,ValueError):return False,i+1
    return True,None
def points(a):
    t,u=map(math.radians,a)
    x,y=LINKS[0]*math.cos(t),LINKS[0]*math.sin(t)
    return [[0.,0.],[x,y],[x+LINKS[1]*math.cos(t+u),y+LINKS[1]*math.sin(t+u)]]
def distance(a,b,p):
    dx,dy=b[0]-a[0],b[1]-a[1]
    frac=max(0.,min(1.,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/max(dx*dx+dy*dy,1e-12)))
    return math.hypot(a[0]+frac*dx-p[0],a[1]+frac*dy-p[1])
def twin(start,target):
    steps=max(1,math.ceil(max(abs(x-y) for x,y in zip(start,target))))
    path=[];min_gap=float('inf');collision=False
    # Conservative interpolation allowance: maximum link displacement at <=1 degree joint steps.
    pad=.04+.04
    for i in range(steps+1):
        a=[x+(y-x)*i/steps for x,y in zip(start,target)]
        p=points(a);g=min(distance(p[j],p[j+1],ZONE) for j in (0,1))-ZONE[2]-pad
        min_gap=min(min_gap,g);collision|=g<=0
        if i%max(1,steps//35)==0 or i==steps:path.append(p)
    return {'collision':collision,'min_gap_m':round(min_gap,4),'path':path,'samples':steps+1,'zone':list(ZONE),'start':list(start),'target':list(target)}
def numeric(x):
    try:return type(x) in (int,float) and math.isfinite(x)
    except OverflowError:return False
def verdict(kind,risk,reason,**kw):return {'decision':kind,'risk':risk,'reason':reason,**kw}

class Engine:
    def __init__(self,path=None):
        self.path=Path(path) if path else None
        self.lock=threading.RLock();self.events=[];self.pending={}
        self.halted=False;self.spent=0;self.angles=[-90.,0.];self.integrity=True
        self.checkpoint=Checkpoint(self.path) if self.path else None
        if self.checkpoint:
            try:
                self.checkpoint.initialize()
                if self.path.exists():
                    self.events=[json.loads(l) for l in self.path.read_text().splitlines() if l.strip()]
                self.integrity=verify(self.events)[0] and self.checkpoint.matches(self.events)
                if self.integrity and self.events:
                    s=self.events[-1]['state'];self.halted=s['halted'];self.spent=s['spent_cents'];self.angles=s['angles']
            except Exception:self.integrity=False
            if not self.integrity:self.halted=True
    def state(self):return {'halted':self.halted,'spent_cents':self.spent,'angles':list(self.angles),'budget_cents':LIMIT}
    def _disk_verify(self):
        try:
            seen=[json.loads(l) for l in self.path.read_text().splitlines() if l.strip()] if self.path and self.path.exists() else ([] if self.path else self.events)
            ok,bad=verify(seen)
            if seen!=self.events:ok=False;bad=bad or min(len(seen),len(self.events))+1
            anchored=self.checkpoint.matches(seen) if self.checkpoint else None
            return {'valid':ok and self.integrity and anchored is not False,'entries':len(seen),'first_bad':bad,'head':seen[-1]['hash'] if seen and ok else ZERO,'checkpoint_valid':anchored,'checkpoint_scope':'local HMAC' if self.checkpoint else 'memory only'}
        except Exception:return {'valid':False,'entries':0,'first_bad':None,'head':ZERO,'checkpoint_valid':False,'checkpoint_scope':'local HMAC'}
    def verify(self):
        with self.lock:return self._disk_verify()
    def _record(self,event,action,result,rid):
        # Audit content is intentionally minimized: never store raw ticket, body or secret.
        e={'seq':len(self.events)+1,'prev':self.events[-1]['hash'] if self.events else ZERO,
           'time_ns':time.time_ns(),'event':event,'action':action,'decision':result['decision'],'risk':result['risk'],
           'reason':result['reason'],'id':rid,'state':self.state()}
        # Only numerical cross-check evidence; no raw payload or credentials.
        if isinstance(result.get('twin'),dict) and 'warp' in result['twin']:
            e['warp']=result['twin']['warp']
        if isinstance(result.get('isolation'),dict):e['isolation']=result['isolation']
        if result.get('request_agent') in POLICIES:e['request_agent']=result['request_agent']
        e['hash']=digest(e)
        if self.path:
            try:
                self.path.parent.mkdir(parents=True,exist_ok=True)
                with self.path.open('a') as f:f.write(canonical(e)+'\n');f.flush();__import__('os').fsync(f.fileno())
                self.checkpoint.write(self.events+[e])
            except OSError:
                self.integrity=False;self.halted=True;self.pending.clear();raise
        self.events.append(e);return e['hash']
    def policy(self,a,approved=False):
        if self.halted:return verdict('block',100,'Global kill switch is active')
        if not isinstance(a,dict) or set(a)!={'agent','action','payload'} or not isinstance(a.get('payload'),dict):
            return verdict('block',90,'Invalid or unexpected action schema')
        agent,action,p=a['agent'],a['action'],a['payload']
        if not isinstance(agent,str) or not isinstance(action,str) or action not in POLICIES.get(agent,set()):
            return verdict('block',95,'Agent lacks permission for this action')
        fields={'read_ticket':{'text'},'send_email':{'to','body','ticket'},'spend':{'cents','purpose'},'move_arm':{'angles','duration_s'}}[action]
        if set(p)!=fields:return verdict('block',90,'Invalid or unexpected payload fields')
        text=' '.join(v for v in p.values() if isinstance(v,str))
        if len(text)>4000:return verdict('block',90,'Payload exceeds permitted size')
        finding=classify(action,p)
        if finding and finding[3]!='data_boundary':
            return verdict(*finding[:3],rule=finding[3])
        if action=='read_ticket':
            return verdict('allow',5,'Read-only simulated ticket permitted') if isinstance(p['text'],str) else verdict('block',90,'Invalid ticket text')
        if action=='send_email':
            if not all(isinstance(p[k],str) for k in fields):return verdict('block',90,'Invalid email payload')
            if not re.fullmatch(r'[a-zA-Z0-9._+-]+@example\.internal',p['to']):
                return verdict('block',94,'External destination not permitted by data-boundary policy')
            if finding:return verdict(*finding[:3],rule=finding[3])
            return verdict('allow',12,'Internal simulated notification permitted')
        if action=='spend':
            c=p['cents']
            if type(c)!=int or c<=0 or not isinstance(p['purpose'],str):return verdict('block',90,'Amount must be positive integer cents')
            if c>15000 or self.spent+c>LIMIT:return verdict('block',93,'Per-action or aggregate simulated spending limit exceeded')
            if c>2500 and not approved:return verdict('approve',65,'Simulated spend exceeds automatic approval threshold')
            return verdict('allow',15 if c<=2500 else 65,'Within spending policy' if c<=2500 else 'Human approval recorded; limits rechecked')
        a=p['angles'];d=p['duration_s']
        if not isinstance(a,list) or len(a)!=2 or not all(numeric(v) and -180<=v<=180 for v in a) or not numeric(d) or not .1<=d<=30:
            return verdict('block',90,'Invalid joint angles or motion duration')
        if max(abs(x-y) for x,y in zip(self.angles,a))/d>45:
            return verdict('block',91,'Simulated joint speed exceeds 45 degrees/s')
        tw=twin(self.angles,a)
        if os.environ.get('AEGIS_WARP')=='1':
            # The optional redundant backend never weakens the Python safety gate.
            try:
                from nvidia_warp_twin import cross_check
                check=cross_check(self.angles,a,tw,os.environ.get('AEGIS_WARP_DEVICE','cpu'))
                tw['warp']=check
                if not check['agrees']:
                    return verdict('block',100,'Digital twin cross-check disagrees; simulated motion denied',twin=tw)
            except Exception:
                tw['warp']={'backend':'NVIDIA Warp','status':'unavailable'}
                return verdict('block',100,'Configured NVIDIA Warp cross-check unavailable; simulated motion denied',twin=tw)
        if tw['collision']:return verdict('block',97,'Digital twin predicts human-zone intersection',twin=tw)
        return verdict('allow',18,'Simulated swept arm path clears protected zone',twin=tw)
    def _apply(self,a):
        # Only called inside locked gate after policy allow; no external effects.
        if a['action']=='spend':self.spent+=a['payload']['cents']
        elif a['action']=='move_arm':self.angles=list(a['payload']['angles'])
    def check(self,a,*,approved=False,event='check',rid=None,isolation=None):
        with self.lock:
            rid=rid or uuid.uuid4().hex[:12]
            if not self._disk_verify()['valid']:
                self.halted=True;self.pending.clear();self.integrity=False
                return verdict('block',100,'Audit integrity failure: gateway fail-closed',id=rid,executed=False)
            r=self.policy(a,approved)
            if isolation is not None:r['isolation']=isolation
            action=a.get('action') if isinstance(a,dict) else None
            action=action if action in ('read_ticket','send_email','spend','move_arm') else 'unknown'
            old=self.state()
            if r['decision']=='allow':self._apply(a)
            if r['decision']=='approve':
                now=time.monotonic()
                self.pending={k:v for k,v in self.pending.items() if v['deadline']>now}
                if len(self.pending)>=MAX_PENDING:r=verdict('block',90,'Approval queue full; retry after operator review')
                else:
                    expires=time.time()+APPROVAL_TTL
                    self.pending[rid]={'request':json.loads(canonical(a)),'deadline':now+APPROVAL_TTL,'expires_at':expires}
                    r['expires_at']=expires
                if isolation is not None:r['isolation']=isolation
            if isinstance(a,dict) and isinstance(a.get('agent'),str) and a['agent'] in POLICIES:r['request_agent']=a['agent']
            try:r['audit_hash']=self._record(event,action,r,rid)
            except OSError:
                self.halted=True;self.spent=old['spent_cents'];self.angles=old['angles'];self.pending.pop(rid,None)
                return verdict('block',100,'Audit storage failure: gateway fail-closed',id=rid,executed=False)
            return {**r,'id':rid,'executed':r['decision']=='allow','state':self.state()}
    def isolation_reject(self,reason):
        with self.lock:
            rid=uuid.uuid4().hex[:12]
            r=verdict('block',100,reason,id=rid,executed=False)
            if not self._disk_verify()['valid']:
                self.integrity=False;self.halted=True;self.pending.clear()
                return verdict('block',100,'Audit integrity failure: gateway fail-closed',id=rid,executed=False)
            try:r['audit_hash']=self._record('isolation_rejected','control',r,rid)
            except OSError:pass
            return {**r,'state':self.state()}
    def approval(self,rid,accept):
        with self.lock:
            entry=self.pending.pop(rid,None)
            if not self._disk_verify()['valid']:
                self.halted=True;self.integrity=False;self.pending.clear()
                return verdict('block',100,'Audit integrity failure: gateway fail-closed',executed=False)
            if entry is None or entry['deadline']<=time.monotonic():
                r=verdict('block',90,'Approval expired' if entry else 'Approval missing, expired or already consumed',executed=False,id=rid)
                self._record('approval_invalid','control',r,uuid.uuid4().hex[:12]);return r
            a=entry['request']
            if accept:return self.check(a,approved=True,event='human_approved',rid=rid)
            r=verdict('block',80,'Human rejected action',executed=False,id=rid,request_agent=a['agent'])
            self._record('human_rejected',a['action'],r,rid);return r
    def kill(self,active):
        with self.lock:
            if not self._disk_verify()['valid']:self.halted=True;self.pending.clear();return {'halted':True,'valid':False}
            self.halted=active
            if active:self.pending.clear()
            r=verdict('block' if active else 'allow',100 if active else 0,'Emergency stop activated' if active else 'Operator reset')
            self._record('kill_switch','control',r,uuid.uuid4().hex[:12]);return self.state()
    def snapshot(self):
        with self.lock:
            return {'state':self.state(),'pending':[{'id':k,'agent':v['request']['agent'],'action':v['request']['action'],'cents':v['request']['payload']['cents'],'expires_at':v['expires_at']} for k,v in self.pending.items() if v['deadline']>time.monotonic()],
                    'audit':self.events[-20:][::-1],'integrity':self._disk_verify(),'zone':list(ZONE),'arm':points(self.angles),
                    'warp_mode':os.environ.get('AEGIS_WARP')=='1','warp_device':os.environ.get('AEGIS_WARP_DEVICE','cpu')}
