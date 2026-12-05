"""Pure synthetic domain state; evidence projection and UTC routine scheduler."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone, time
from .spec import NODES,TAGS,EDGES

UTC=timezone.utc
STAGES=(1,3,7,14,30,90)
STATIC=(1,3,7,14,30)
def utc(s):
    if isinstance(s,datetime):
        if s.tzinfo is None or s.utcoffset()!=timedelta(0): raise ValueError("utc_clock_required")
        return s.astimezone(UTC)
    return datetime.fromisoformat(s.replace("Z","+00:00")).astimezone(UTC)
def day(t): return t.date()
def midnight(t): return datetime.combine(day(t),time(),UTC)
def plus_days(t,n): return midnight(t)+timedelta(days=n)

def full(node): return node+":full"
LINE=NODES[0]+":LOC+ORDER"
ADD=NODES[1]+":ADD_CONCEPT"
SUB=NODES[2]+":SUB_CONCEPT"
SCOPES={full(n):(n,tags) for n,tags in TAGS.items()}
SCOPES.update({LINE:(NODES[0],frozenset(("LOC","ORDER"))),
               ADD:(NODES[1],frozenset(("ADD_CONCEPT",))),
               SUB:(NODES[2],frozenset(("SUB_CONCEPT",)))})

@dataclass
class Scope:
    status:str="unknown"
    families:set=field(default_factory=set)
    sessions:set=field(default_factory=set)
    dates:set=field(default_factory=set)
    tags:set=field(default_factory=set)
    contradiction:bool=False
    historical:int=0

@dataclass
class Review:
    anchor:datetime
    stage:int
    due:datetime|None
    paused:bool=False
    completed:set=field(default_factory=set)
    relearn:bool=False
    support:bool=False
    last_completion:datetime|None=None

@dataclass
class Evidence:
    node:str
    tags:tuple
    family:str
    session:str
    at:datetime
    positive:bool
    source:str
    item:str
    version:str
    attempt:str
    purpose:str="confirmation"

@dataclass
class Exposure:
    item:str
    family:str|None
    activity:str
    attempt:str
    at:datetime
    kind:str
    assistance:str="H0"
    asset:str|None=None
    source:str="QA_PUBLIC"

@dataclass
class Attempt:
    id:str
    activity:str
    item:str
    item_version:str
    key_version:str
    role:str
    session:str
    at:datetime
    response:dict
    score_status:str
    eligibility:str
    reason:str
    positive_credit:bool
    integrity:str
    purpose:str
    components:tuple
    failed_tags:tuple
    violations:tuple
    assistance:tuple
    source:str="QA_PUBLIC"
    policy:str="ILP-ASMT-001-v0.1+INT01-v1.2"
    release:str=""
    variant:str=""

@dataclass
class Activity:
    id:str
    item:str
    item_version:str
    key_version:str
    actor:str
    profile:str
    session:str
    at:datetime
    role:str
    release:str
    policy:str
    revision:int=0
    ordinal:int=1
    closed:bool=False
    assistance:list=field(default_factory=list)
    history_complete:bool=True
    recalled:bool=False
    reveal_delivered:bool=False
    due_token:datetime|None=None
    form:str|None=None
    source:str="QA_PUBLIC"
    @property
    def attempt_id(self): return self.id+":A"+str(self.ordinal)

@dataclass
class Form:
    id:str
    role:str
    expected:tuple
    node:str
    phase:datetime
    episode:str
    assigned:dict=field(default_factory=dict)
    responses:dict=field(default_factory=dict)
    sealed:bool=False
    omitted:tuple=()
    sealed_at:datetime|None=None

@dataclass
class Profile:
    scopes:dict=field(default_factory=lambda:{k:Scope() for k in SCOPES})
    reviews:dict=field(default_factory=dict)
    flags:dict=field(default_factory=dict)
    evidence:list=field(default_factory=list)
    exposures:list=field(default_factory=list)
    attempts:list=field(default_factory=list)
    activities:dict=field(default_factory=dict)
    receipts:dict=field(default_factory=dict)
    traces:list=field(default_factory=list)
    review_events:list=field(default_factory=list)
    forms:dict=field(default_factory=dict)
    episodes:dict=field(default_factory=dict)
    quarantine:set=field(default_factory=set)
    initial_manual:dict=field(default_factory=dict)
    published:dict=field(default_factory=lambda:{"status":"not_released","scored":0,"confirmation":0,"practice":0,"routine":0,"outcome":0})

def gate(p,node,concept_only=False):
    if node==NODES[0]: return True
    if node in NODES[1:3]:
        return concept_only or p.scopes[LINE].status=="independent_provisional"
    return p.scopes[ADD if node==NODES[3] else SUB].status=="independent_provisional"

def item_gate(p,item):
    return gate(p,item.node,item.tags in (("ADD_CONCEPT",),("SUB_CONCEPT",)))

def fresh(p,item,activity=None):
    own=0
    for e in p.exposures:
        if e.family!=item.family: continue
        if (activity and e.kind=="serve" and e.activity==activity.id
                and e.attempt==activity.attempt_id and own==0):
            own+=1
            continue
        return False
    return activity is None or own==1

def flags_for(p,node):
    return p.flags.setdefault(node,{"D7":None,"D30":None,"X0":None,"X30":None,
                                   "retained":False,"transferable":False,"stale":False})

def mark_stale(p,node):
    f=flags_for(p,node)
    if any(f[x] is not None for x in ("D7","D30","X0","X30")) or f["retained"] or f["transferable"]:
        f["stale"]=True
    f["retained"]=False
    f["transferable"]=False

def apply_evidence(p,event,variant,append=True,schedule=True):
    """Apply once to intersecting declared scopes. No partial positive credit."""
    if append: p.evidence.append(event)
    # Relevant narrow scopes evaluated first; full scope requires its predecessor gate.
    keys=sorted((k for k,(n,t) in SCOPES.items() if n==event.node and t.intersection(event.tags)),
                key=lambda k:k.endswith(":full"))
    for k in keys:
        _,tags=SCOPES[k];s=p.scopes[k]
        if not event.positive:
            s.families.clear();s.sessions.clear();s.dates.clear();s.tags.clear()
            s.contradiction=True;s.status="review_needed"
            continue
        if event.family in s.families: continue
        s.families.add(event.family);s.sessions.add(event.session)
        s.dates.add(day(event.at));s.tags.update(tags.intersection(event.tags))
        full_scope=k.endswith(":full")
        sufficient=(len(s.families)>=3 and len(s.sessions)>=2 and len(s.dates)>=2 and tags<=s.tags
                    and (not full_scope or gate(p,event.node)))
        if sufficient:
            s.status="independent_provisional";s.contradiction=False
            if not s.historical:
                s.historical=1
                if full_scope and schedule and event.node not in p.reviews:
                    p.reviews[event.node]=Review(midnight(event.at),1,plus_days(event.at,1))
        elif s.status!="independent_provisional":
            s.status="review_needed" if s.contradiction else "developing"
    if not event.positive:
        mark_stale(p,event.node)

def set_seeded_milestone(p,node,anchor,stage=1,due=None):
    s=p.scopes[full(node)];s.status="independent_provisional";s.historical=1
    p.initial_manual[full(node)]=(s.status,s.historical)
    p.reviews[node]=Review(midnight(anchor),stage,due or plus_days(anchor,stage))

def due_queue(p,now):
    return tuple(n for _,n in sorted((r.due,n) for n,r in p.reviews.items()
                 if r.due is not None and not r.paused and r.due<=now)[:3])

def apply_review(p,node,token,now,variant,correct,assisted,unsuccessful=False):
    r=p.reviews.get(node)
    if r is None or r.paused or r.due is None or token!=r.due:
        return False
    if r.due>now: return False  # early voluntary practice; no stage advance
    if token in r.completed: return False
    old_stage=r.stage
    r.completed.add(token)
    r.last_completion=now
    if variant=="S0":
        i=STATIC.index(r.stage)
        if i+1==len(STATIC):
            r.due=None
        else:
            r.stage=STATIC[i+1];r.due=plus_days(r.anchor,r.stage)
    else:
        r.stage=STAGES[min(STAGES.index(r.stage)+1,len(STAGES)-1)] if correct and not assisted and not unsuccessful else 1
        r.due=plus_days(now,r.stage)
    r.relearn=not correct or unsuccessful
    r.support=assisted
    p.review_events.append({"node":node,"old_due":token,"old_stage":old_stage,
                            "due":r.due,"stage":r.stage,"completed_at":now,
                            "correct":correct,"assisted":assisted,"unsuccessful":unsuccessful})
    return True

def research_flags(p,form,attempts,variant,now):
    """Only called at form seal. Late/missing descriptive; clean wrong mapped negative."""
    f=flags_for(p,form.node)
    lookup={a.id:a for a in attempts}
    statuses=[]
    for item in form.expected:
        a=lookup.get(form.responses.get(item))
        if a is None: statuses.append(None);continue
        elapsed=(day(a.at)-day(form.phase)).days
        in_window= (6<=elapsed<=8 if form.role=="C7" else 27<=elapsed<=33 if form.role in ("C30","X30") else elapsed>=0)
        if not in_window or a.eligibility!="yes" or a.score_status not in ("correct","incorrect","partial"):
            statuses.append(None);continue
        ok=a.score_status=="correct";statuses.append(ok)
        if not ok:
            # Record mapped contradiction only once, after the full form seals.
            apply_evidence(p,Evidence(form.node,a.failed_tags,"",a.session,now,False,a.source,
                                  a.item,a.item_version,a.id,"research"),variant)
    flag={"C7":"D7","C30":"D30","X0":"X0","X30":"X30"}[form.role]
    f[flag]=False if False in statuses else (True if statuses and all(x is True for x in statuses) else None)
    no_contradiction=not p.scopes[full(form.node)].contradiction
    f["retained"]=f["D7"] is True and f["D30"] is True and no_contradiction and not f["stale"]
    f["transferable"]=f["retained"] and f["X0"] is True and f["X30"] is True
