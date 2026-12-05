"""Public gold translation. Fixture assembly is intentionally outside the engine."""
from ilp_core.spec import load_catalog,Release,NODES
from ilp_core.state import *
from ilp_core.engine import Engine
from copy import deepcopy

CAT=load_catalog()
VARIANTS=("S0","R1","R2")
def ids(xs): return tuple(x if x.startswith("QA-") else "QA-"+x for x in xs)
def events(seed):
    line=[("L01","S1","2027-01-01T08:00Z"),("L02","S1","2027-01-01T08:01Z"),("L03","S2","2027-01-02T08:00Z")]
    early=[("L01","LS1","2026-12-29T08:00Z"),("L02","LS1","2026-12-29T08:01Z"),("L03","LS2","2026-12-30T08:00Z")]
    add=[("K91","S1","2027-01-01T08:00Z"),("K92","S1","2027-01-01T08:01Z"),("K93","S2","2027-01-02T08:00Z")]
    sub=[("S01","S1","2027-01-01T08:00Z"),("S02","S1","2027-01-01T08:01Z"),("S03","S2","2027-01-02T08:00Z")]
    both=[("S01","S1","2027-01-01T08:02Z"),("S02","S1","2027-01-01T08:03Z"),("S03","S2","2027-01-02T08:01Z")]
    direct=[("D01","S1","2027-01-01T08:00Z"),("D02","S1","2027-01-01T08:01Z"),("D03","S2","2027-01-02T08:00Z")]
    return sorted({"NONE":[],"LINE":line,"LINE-EARLY":early,"ADD":early+add,"SUB":early+sub,
             "BOTH":early+add+both,"DIRECT":direct,"DIRECT1":direct[:1],"RECOVER":early+add}[seed],key=lambda x:x[2])
def setup(case,variant,active=(),seed="NONE",history=(),review=None,now="2027-01-02T12:00Z",expiry="2027-01-31T00:00Z"):
    ev=events(seed)
    h=set(history)|{x[0] for x in ev}
    if review: h.add("R01")
    rel=Release(CAT,case,ids(active),ids(sorted(h)))
    e=Engine(rel,variant,now,expiry)
    for i,(item,sess,t) in enumerate(ev): e._seed_correct("A",ids([item])[0],sess,t,i)
    if seed=="RECOVER":
        f=flags_for(e.profiles["A"],NODES[1]);f.update(D7=True,D30=True,X0=True,X30=True,retained=True,transferable=True)
    if review: e._seed_review("A",*review)
    return e
def p(e): return e.profiles["A"]
def snap(e): return deepcopy(e.profiles)
def counts(e):
    x=p(e)
    return {"attempts":len(x.attempts),"evidence":len(x.evidence),"exposures":len(x.exposures),
            "receipts":len(x.receipts),"review":len(x.review_events),"traces":len(x.traces),
            "activities":len(x.activities)}
def body(item):
    it=CAT[ids([item])[0]]
    return {k:str(v) if k=="scalar" else list(v) if k=="path" else v for k,v in it.key.items()}
def serve(e,item,activity=None,session="S1",form=None,early=False):
    activity=activity or "I:"+item
    return e.serve("LA","A",ids([item])[0],activity,session,form=form,early=early)
def cmd(e,item,b=None,key=None,op="submit",activity=None,rev=None):
    activity=activity or "I:"+item
    return e.command("LA","A",activity,key or ("K:"+activity+":"+op+":"+str(p(e).activities[activity].revision)),
                     body(item) if b is None and op=="submit" else ({} if b is None else b),op,rev)
def select(e,node,role,rows): return e.select("A",node,role,ids(rows))
def last(e): return p(e).attempts[-1]
