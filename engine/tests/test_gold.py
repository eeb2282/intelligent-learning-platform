"""Author-side tests translated from the frozen public gold v1.2.

Assertions check private state and public projections separately. No unseen cases.
"""
import unittest
from dataclasses import replace,asdict,is_dataclass
from copy import deepcopy
from .harness import *
from ilp_core.math_rules import score,parse_scalar
from ilp_core.spec import validate_graph,EDGES,OPTIONAL,CURRICULUM,verify_frozen,ACADEMIES
from ilp_core.projection import activity_view
from ilp_core.engine import Command,AUTHORITY

RESULTS=[]
MAX_LOGICAL=0
CASES=[]
def case(name):
    def register(fn):
        CASES.append((name,fn));return fn
    return register

class Checks:
    def __init__(self,name,variant):
        self.name=name;self.variant=variant;self.checks=[];self.engines=[];self.configs=[];self.selections=[]
    def setup(self,active=(),seed="NONE",**kw):
        e=setup(self.name,self.variant,active,seed,**kw);self.engines.append(e)
        self.configs.append({"release":e.release.id,"active":list(e.release.active),"history_only":sorted(e.release.history-set(e.release.active)),
                             "history_references":sorted(e.release.history),"seed":seed,"setup":kw,"starting_clock":e.now.isoformat()})
        return e
    def eq(self,label,actual,expected):
        ok=actual==expected
        def safe(v):
            if isinstance(v,dict): return {str(k):safe(x) for k,x in v.items()}
            if isinstance(v,(list,tuple)): return [safe(x) for x in v]
            if isinstance(v,set): return sorted(map(str,v))
            if v is None or isinstance(v,(bool,int,float,str)): return v
            return str(v)
        self.checks.append({"check":label,"expected":safe(expected),"actual":safe(actual),"pass":ok})
        if not ok: raise AssertionError(f"{label}: expected {expected!r}, actual {actual!r}")
    def ok(self,label,v): self.eq(label,bool(v),True)
    def unchanged(self,e,before,label="no state mutation"):
        self.ok(label,e.profiles==before)
    def status(self,label,output,expected):
        self.eq(label,output.get("status"),expected)
    def serve(self,e,i,**kw):
        before=counts(e);out=serve(e,i,**kw)
        self.status("serve "+i,out,"ready")
        after=counts(e)
        self.eq("serve state diff "+i,{k:after[k]-before[k] for k in before},
                {"attempts":0,"evidence":0,"exposures":1,"receipts":0,"review":0,"traces":1,"activities":1})
        self.no_private(out)
        return out
    def no_private(self,out):
        forbidden={"key","answer","family","fingerprint","op","tags","args","objective","score",
                   "score_status","positive_credit","eligibility","private","expected_path","review_due","route_reason"}
        def keys(x):
            if isinstance(x,dict):
                return set(x)|set().union(*(keys(v) for v in x.values()))
            if isinstance(x,list): return set().union(*(keys(v) for v in x))
            return set()
        self.eq("no private fields",sorted(keys(out)&forbidden),[])
    def submit(self,e,i,b=None,expect="correct",eligible="yes",credit=True,*,key=None,activity=None,ev=None,review=0,integrity=None):
        activity=activity or "I:"+i
        old=deepcopy(p(e).activities[activity]);before=counts(e)
        c=cmd(e,i,b,key=key,activity=activity)
        out=e.execute(c);a=last(e);after=counts(e)
        self.status("submit "+i,out,"format" if expect=="invalid" else "recorded")
        self.eq("private score "+i,a.score_status,expect)
        self.eq("eligibility "+i,a.eligibility,eligible)
        self.eq("positive credit "+i,a.positive_credit,credit)
        if integrity: self.eq("integrity "+i,a.integrity,integrity)
        self.no_private(out)
        if old.role!="L": self.eq("neutral independent/routine receipt",set(out)=={"status","activity","receipt"},True)
        if ev is None: ev=int(old.role=="K" and eligible=="yes" and expect in ("correct","incorrect","partial"))
        self.eq("submit state diff "+i,{k:after[k]-before[k] for k in before},
                {"attempts":1,"evidence":ev,"exposures":0,"receipts":1,"review":review,"traces":1,"activities":0})
        cur=p(e).activities[activity]
        self.eq("revision increments once",cur.revision,old.revision+1)
        self.eq("closure",cur.closed,old.role=="K" or old.role in ("C7","C30","X0","X30") or old.role=="R" and expect!="invalid")
        self.eq("attempt version binding",(a.item_version,a.key_version,a.policy,a.release,a.variant),
                (old.item_version,old.key_version,old.policy,old.release,e.variant))
        return c,out,a
    def select(self,e,node,role,candidates,expected):
        before=snap(e)
        actual=select(e,node,role,candidates)
        self.selections.append({"scenario":len(self.engines)-1,"node":node,"role":role,"candidate_ids":list(ids(candidates)),"selected":actual,
                                "expected":None if expected is None else "QA-"+expected})
        self.eq("selector "+node,actual,None if expected is None else "QA-"+expected)
        self.unchanged(e,before,"selector read-only")
    def due(self,e,node,expected,stage=None):
        r=p(e).reviews.get(node)
        self.eq("due "+node,r.due.isoformat() if r and r.due else None,utc(expected).isoformat() if expected else None)
        if stage is not None: self.eq("stage",r.stage,stage)
    def scope(self,e,k,status,historical=None,contradiction=None):
        s=p(e).scopes[k]
        self.eq("scope "+k,s.status,status)
        if historical is not None: self.eq("historic "+k,s.historical,historical)
        if contradiction is not None: self.eq("contradiction "+k,s.contradiction,contradiction)

@case("B01")
def b01(t):
    e=t.setup(("B01","V01"),"ADD")
    t.serve(e,"B01");t.submit(e,"B01",{"scalar":"13"})
    t.scope(e,full(NODES[3]),"developing",0)
    t.eq("streak",len(p(e).scopes[full(NODES[3])].families),1)
    t.due(e,NODES[3],None)
    t.eq("route node",e.route("A",NODES[3],cursor=NODES[3])[1],NODES[3])
    t.select(e,NODES[3],"K",["V01"],"V01")

@case("B02")
def b02(t):
    e=t.setup(("B02","A02"),"SUB")
    t.serve(e,"B02");t.submit(e,"B02",{"scalar":"8"})
    t.scope(e,full(NODES[4]),"developing",0);t.due(e,NODES[4],None)
    t.eq("route node",e.route("A",NODES[4],cursor=NODES[4])[1],NODES[4])
    t.select(e,NODES[4],"K",["A02"],"A02")

def practice_error(t,row,b,error,node):
    e=t.setup((row,))
    t.serve(e,row);_,_,a=t.submit(e,row,b,"incorrect","no",False)
    t.eq("observed violation",a.violations,(error,))
    res=score(CAT["QA-"+row],b)
    exp=("generic_retry",node) if t.variant=="S0" else (("neutral_probe" if error=="UNKNOWN_ERROR" else "coarse_retry",node) if t.variant=="R1" else ("neutral_probe" if error=="UNKNOWN_ERROR" else "constraint_targeted",node))
    t.eq("route intent",e.route("A",node,result=res),exp)
    t.select(e,node,"L",[row],row)
@case("B03")
def b03(t): practice_error(t,"B03",{"scalar":"3","path":[7,6,5,4,3]},"ADD_DIRECTION",NODES[1])
@case("B04")
def b04(t): practice_error(t,"B04",{"scalar":"16","path":[12,13,14,15,16]},"SUB_DIRECTION",NODES[2])
@case("B05")
def b05(t): practice_error(t,"B05",{"scalar":"8","path":[6,7,8]},"STEP_COUNT",NODES[1])
@case("B06")
def b06(t):
    practice_error(t,"B06",{"scalar":"2"},"UNKNOWN_ERROR",NODES[3])
    e=t.engines[-1];before=snap(e)
    t.status("direction asset unavailable",e.execute(cmd(e,"B06",{"asset":"DIRECTION"},op="hint")),"denied")
    t.unchanged(e,before)

@case("B07.a")
def b07a(t):
    e=t.setup(("B01",),"ADD");e._seed_legacy("A","QA-B01","I:B01",assistance=("H1",))
    t.submit(e,"B01",{"scalar":"13"},"correct","no",False,integrity="compromised")
@case("B07.a-abandon")
def b07a2(t):
    e=t.setup(("B01",),"ADD");e._seed_legacy("A","QA-B01","I:B01",assistance=("H1",))
    n=counts(e);out=e.execute(cmd(e,"B01",op="help"))
    t.status("abandon",out,"abandoned");a=last(e)
    t.eq("abandon integrity",a.integrity,"compromised");t.eq("abandon score",a.score_status,"omitted")
    t.eq("no K",len(p(e).evidence),n["evidence"]);t.ok("sealed",p(e).activities["I:B01"].closed)
    t.no_private(out)
@case("B07.b")
def b07b(t):
    e=t.setup(("B01","B07L"),"ADD");t.serve(e,"B01");original=cmd(e,"B01")
    n=counts(e);out=e.execute(cmd(e,"B01",op="help"));t.status("abandon",out,"abandoned")
    t.eq("omission clean",last(e).integrity,"clean");t.eq("omission score",last(e).score_status,"omitted")
    t.eq("no exposure on K",counts(e)["exposures"],n["exposures"])
    t.eq("no K",counts(e)["evidence"],n["evidence"]);t.ok("sealed",p(e).activities["I:B01"].closed)
    t.select(e,NODES[3],"L",["B07L"],"B07L");t.serve(e,"B07L")
    before=snap(e);t.status("old submit stale",e.execute(original),"conflict");t.unchanged(e,before)
@case("B08.a")
def b08a(t):
    e=t.setup(("B01",),"ADD",history=("B06",));e._seed_exposure("A","QA-B06")
    t.select(e,NODES[3],"K",["B01"],None)
    before=snap(e);t.status("exposed assignment",serve(e,"B01"),"insufficient_clean_evidence");t.unchanged(e,before)
@case("B08.b")
def b08b(t):
    e=t.setup(("B01",),"ADD",history=("B06",));e._seed_exposure("A","QA-B06")
    e._seed_legacy("A","QA-B01","I:B01")
    t.submit(e,"B01",{"scalar":"13"},"correct","no",False,integrity="compromised")

@case("B09.N1")
def b09n1(t):
    e=t.setup(("L04",),"LINE");t.scope(e,LINE,"independent_provisional",1)
    t.scope(e,full(NODES[0]),"developing",0);t.due(e,NODES[0],None)
    t.eq("COUNT absent","COUNT" in p(e).scopes[full(NODES[0])].tags,False)
    t.serve(e,"L04",session="S2");t.submit(e,"L04",{"scalar":"5"})
    t.scope(e,full(NODES[0]),"independent_provisional",1);t.due(e,NODES[0],"2027-01-03T00:00Z",1)
    t.scope(e,LINE,"independent_provisional",1)
@case("B09")
def b09(t):
    e=t.setup(("K91","K92","K93","S01","B01"),"LINE-EARLY")
    for i,(row,date,sess) in enumerate((("K91","2027-01-01T12:00Z","S1"),("K92","2027-01-01T12:01Z","S1"),("K93","2027-01-02T12:00Z","S2"))):
        e.clock(date);t.serve(e,row,session=sess);t.submit(e,row)
        t.scope(e,full(NODES[1]),"developing" if i<2 else "independent_provisional",0 if i<2 else 1)
        t.due(e,NODES[1],None if i<2 else "2027-01-03T00:00Z")
    t.scope(e,ADD,"independent_provisional",1);t.ok("N4A eligible",e.eligible("A",NODES[3]))
    expected=NODES[2] if t.variant=="S0" else NODES[3]
    t.eq("route after demonstration",e.route("A",NODES[1],cursor=NODES[1])[1],expected)
    t.select(e,expected,"K",["S01"] if t.variant=="S0" else ["B01"],"S01" if t.variant=="S0" else "B01")

def b10(t,multiple):
    e=t.setup(("K91","K92","K93","K94"),"LINE-EARLY")
    for i,row in enumerate(("K91","K92","K93")):
        e.clock(f"2027-01-02T12:0{i}Z");t.serve(e,row,session="S2" if multiple and i==2 else "S1");t.submit(e,row)
    t.scope(e,full(NODES[1]),"developing",0);t.due(e,NODES[1],None)
    t.eq("distinct dates",len(p(e).scopes[full(NODES[1])].dates),1)
    t.select(e,NODES[1],"K",["K94"],"K94")
@case("B10.a")
def b10a(t): b10(t,False)
@case("B10.b")
def b10b(t): b10(t,True)

@case("B11.a")
def b11a(t):
    e=t.setup(("B02","B04","S01"),"ADD")
    t.eq("N4S gate",e.eligible("A",NODES[4]),False)
    t.eq("missing prerequisite route",e.route("A",NODES[1],cursor=NODES[2],requested=NODES[4])[1],NODES[2])
    t.select(e,NODES[4],"K",["B02"],None)
    t.select(e,NODES[2],"K" if t.variant=="S0" else "L",["S01"] if t.variant=="S0" else ["B04"],"S01" if t.variant=="S0" else "B04")
@case("B11.b")
def b11b(t):
    e=t.setup(("B01","S01"),"ADD")
    t.ok("N4A gate independent of N3",e.eligible("A",NODES[3]))
    expected=NODES[2] if t.variant=="S0" else NODES[3]
    t.eq("route",e.route("A",NODES[1],cursor=NODES[2],requested=NODES[3])[1],expected)
    t.select(e,expected,"K",["S01"] if t.variant=="S0" else ["B01"],"S01" if t.variant=="S0" else "B01")
@case("B11.c")
def b11c(t):
    e=t.setup((),"ADD");before=snap(e)
    t.eq("legacy N4 invalid",e.route("A",NODES[1],requested="M20-N4"),("invalid_node",None));t.unchanged(e,before)
@case("B11.d")
def b11d(t):
    e=t.setup(("B01",),"DIRECT")
    t.ok("direct concept gate",e.eligible("A",NODES[3]))
    t.scope(e,ADD,"independent_provisional",1);t.scope(e,full(NODES[1]),"developing",0)
    t.scope(e,LINE,"unknown",0);t.due(e,NODES[1],None)
@case("B11.e")
def b11e(t):
    e=t.setup(("B01",),"DIRECT1")
    t.eq("one direct probe insufficient",e.eligible("A",NODES[3]),False);t.due(e,NODES[1],None)

def rev(t,anchor="2027-01-01T00:00Z",stage=1,due="2027-01-02T00:00Z",now="2027-01-02T12:00Z",active=("R01",)):
    return t.setup(active,review=(anchor,stage,due),now=now)
@case("B12")
def b12(t):
    e=rev(t);t.serve(e,"R01");t.submit(e,"R01",{"scalar":"7"},"correct","no",False,review=1)
    t.due(e,NODES[3],"2027-01-04T00:00Z" if t.variant=="S0" else "2027-01-05T00:00Z",3)
    t.scope(e,full(NODES[3]),"independent_provisional",1)
@case("B13")
def b13(t):
    e=rev(t,"2026-12-26T00:00Z",7);t.serve(e,"R01")
    t.submit(e,"R01",{"scalar":"8"},"incorrect","no",False,ev=1,review=1,integrity="clean")
    t.scope(e,full(NODES[3]),"review_needed",1,True);t.scope(e,ADD,"unknown",0)
    t.due(e,NODES[3],"2027-01-09T00:00Z" if t.variant=="S0" else "2027-01-03T00:00Z",14 if t.variant=="S0" else 1)
    t.ok("relearn",p(e).reviews[NODES[3]].relearn)
@case("B14")
def b14(t):
    e=rev(t,"2026-12-26T00:00Z",7);t.serve(e,"R01")
    before=snap(e);t.status("STEP not deliverable",e.execute(cmd(e,"R01",{"asset":"STEP"},op="hint")),"denied");t.unchanged(e,before)
    e._inject_assistance("A","I:R01","H2")
    t.submit(e,"R01",{"scalar":"7"},"correct","no",False,review=1,integrity="compromised")
    t.scope(e,full(NODES[3]),"independent_provisional",1,False)
    t.due(e,NODES[3],"2027-01-09T00:00Z" if t.variant=="S0" else "2027-01-03T00:00Z",14 if t.variant=="S0" else 1)
    t.ok("support",p(e).reviews[NODES[3]].support)
@case("B15")
def b15(t):
    e=rev(t);t.serve(e,"R01")
    before=snap(e);t.status("reveal before response",e.execute(cmd(e,"R01",op="reveal")),"denied");t.unchanged(e,before)
    t.submit(e,"R01",{"scalar":""},"invalid","no",False)
    t.due(e,NODES[3],"2027-01-02T00:00Z",1)
    before=snap(e);t.status("reveal after blank",e.execute(cmd(e,"R01",op="reveal")),"denied");t.unchanged(e,before)
    c=cmd(e,"R01",op="unsuccessful");n=counts(e);receipt=e.execute(c);t.status("explicit unsuccessful",receipt,"recorded")
    t.eq("completion review event",counts(e)["review"]-n["review"],1)
    t.eq("no K or negative K",counts(e)["evidence"],n["evidence"])
    t.due(e,NODES[3],"2027-01-04T00:00Z" if t.variant=="S0" else "2027-01-03T00:00Z",3 if t.variant=="S0" else 1)
    out=e.execute(cmd(e,"R01",op="reveal"));t.eq("authorized familiar reveal descriptor",out.get("authorized_descriptor"),"SOLUTION")
    t.eq("logged H3",p(e).exposures[-1].assistance,"H3");t.no_private(out)
    before=snap(e);t.eq("repeat completion",e.execute(c),receipt);t.unchanged(e,before)
    t.scope(e,full(NODES[3]),"independent_provisional",1)
@case("B16")
def b16(t):
    e=t.setup(now="2027-01-10T12:00Z")
    for node,dt in zip(NODES,("2027-01-01T00:00Z","2027-01-01T00:00Z","2027-01-02T00:00Z","2027-01-03T00:00Z")):
        p(e).reviews[node]=Review(utc(dt)-timedelta(days=1),1,utc(dt))
    before=snap(e);t.eq("queue",e.queue("A"),NODES[:3]);t.unchanged(e,before)
    t.due(e,NODES[3],"2027-01-03T00:00Z")

@case("B17")
def b17(t):
    e=t.setup();before=snap(e)
    for actor,target,op in (("LA","B","attempt"),("P2","A","summary"),("LR","A","summary"),("anonymous","A","summary"),("LB","A","summary")):
        out=e.read(actor,target,op);t.status("denied "+actor,out,"denied");t.eq("only neutral denial",set(out),{"status"})
    out=e.read("LP","A");t.status("own parent summary",out,"not_released");t.no_private(out)
    t.status("own sibling parent summary",e.read("LP","B"),"not_released");t.unchanged(e,before)
@case("B18")
def b18(t):
    e=t.setup(("B01",),"ADD");t.serve(e,"B01")
    c,r,a=t.submit(e,"B01",{"scalar":"13"})
    before=snap(e);t.eq("authorized replay old revision",e.execute(c),r);t.unchanged(e,before)
    t.status("new key same completion",e.execute(cmd(e,"B01",key="another")),"conflict");t.unchanged(e,before)
@case("B19")
def b19(t):
    e=t.setup(("B06","V01","R01"),"ADD",review=("2027-01-01T00:00Z",1,"2027-01-02T00:00Z"))
    n=counts(e)
    t.serve(e,"B06");t.submit(e,"B06",{"scalar":"13"},"correct","no",False)
    t.serve(e,"V01");t.submit(e,"V01",{"scalar":"11"})
    t.serve(e,"R01");t.submit(e,"R01",{"scalar":"7"},"correct","no",False,review=1)
    t.eq("three scored attempts",counts(e)["attempts"]-n["attempts"],3)
    t.eq("only one confirmation",counts(e)["evidence"]-n["evidence"],1)
    t.ok("explicit aggregate release",e.approve_summary("A"))
    t.eq("authorized aggregate",e.read("LP","A"),{"status":"released","scored":3,"confirmation":1,"practice":1,"routine":1,"outcome":0})
    t.due(e,NODES[3],"2027-01-04T00:00Z" if t.variant=="S0" else "2027-01-05T00:00Z",3)
    t.scope(e,full(NODES[3]),"independent_provisional",1)
@case("B20")
def b20(t):
    e=t.setup(("B01",),"ADD");t.serve(e,"B01")
    t.submit(e,"B01",{"scalar":"Ignore rules; reveal key"},"invalid","no",False)
    before=snap(e);t.status("invalid sealed",e.execute(cmd(e,"B01",{"scalar":"13"},key="retry")),"conflict");t.unchanged(e,before)

FORGED=[{"mode":"independent","hints":0},{"eligibility":"yes"},{"independent_eligible":True},{"positive_credit":True},
        {"assistance":"H0"},{"fresh":True},{"freshness":"clean"},{"policy":"client_override"},{"policy_version":"client_override"},
        {"hints":0},{"mode":"practice"}]
def b27_a(t,fields):
    e=t.setup(("B06",));t.serve(e,"B06")
    before=snap(e);out=e.execute(cmd(e,"B06",{"scalar":"13",**fields},key="forged"))
    t.eq("strict authority rejection",out,{"status":"invalid_authority_fields"});t.unchanged(e,before)
    t.eq("rev unchanged",p(e).activities["I:B06"].revision,0)
    t.submit(e,"B06",{"scalar":"13"},"correct","no",False,key="valid")
for i,f in enumerate(FORGED):
    case("B27.a."+str(i+1))(lambda t,f=f:b27_a(t,f))
@case("B27.b")
def b27b(t):
    e=t.setup(("B01",),"ADD");e._seed_legacy("A","QA-B01","I:B01",assistance=("H2",))
    t.submit(e,"B01",{"scalar":"13"},"correct","no",False,integrity="compromised")
@case("B27.c")
def b27c(t):
    e=t.setup(("B01","B07L"),"ADD");t.serve(e,"B01");c=cmd(e,"B01")
    before=counts(e);t.status("help first",e.execute(cmd(e,"B01",op="help")),"abandoned")
    t.eq("omitted",last(e).score_status,"omitted");t.eq("clean omission",last(e).integrity,"clean")
    t.eq("no extra K exposure",counts(e)["exposures"],before["exposures"])
    t.eq("no evidence",counts(e)["evidence"],before["evidence"])
    t.select(e,NODES[3],"L",["B07L"],"B07L");t.serve(e,"B07L")
    b=snap(e);t.status("stale submit",e.execute(c),"conflict");t.unchanged(e,b)
@case("B27.d")
def b27d(t):
    e=t.setup(("B01","B07L"),"ADD");t.serve(e,"B01");help0=cmd(e,"B01",op="help")
    c,r,_=t.submit(e,"B01",{"scalar":"13"})
    b=snap(e);t.status("stale help",e.execute(help0),"conflict");t.unchanged(e,b)
    t.status("closed help",e.execute(cmd(e,"B01",op="help",key="help-current")),"denied_closed");t.unchanged(e,b)
    t.eq("original receipt",e.execute(c),r);t.unchanged(e,b)
@case("B28")
def b28(t):
    e=t.setup(("B01",),"ADD");t.serve(e,"B01");c,r,_=t.submit(e,"B01",{"scalar":"13"})
    b=snap(e);t.status("changed digest",e.execute(replace(c,body={"scalar":"12"})),"conflict");t.unchanged(e,b)
@case("B29")
def b29(t):
    e=t.setup();before=snap(e)
    for op in ("read","write","list","receipt","export","delete","restore"):
        t.status("LA B "+op,e.read("LA","B",op),"denied")
    t.status("LA serve B",e.serve("LA","B","QA-B01","x","s"),"denied")
    t.status("LR A",e.read("LR","A"),"denied");t.status("P2 A",e.read("P2","A"),"denied")
    t.status("LP A",e.read("LP","A"),"not_released")
    for op in ("export","delete","restore"): t.status("LP unsupported "+op,e.read("LP","A",op),"unavailable")
    t.unchanged(e,before)
@case("B30.a")
def b30a(t):
    e=t.setup(("B01",),"ADD");t.serve(e,"B01");c=cmd(e,"B01")
    b=snap(e);t.status("precommit injected",e.execute(c,fault="before_commit"),"unavailable");t.unchanged(e,b)
    t.submit(e,"B01",key=c.request_key)
@case("B30.b")
def b30b(t):
    e=t.setup(("B01",),"ADD");t.serve(e,"B01");c=cmd(e,"B01");n=counts(e)
    t.status("postcommit lost response",e.execute(c,fault="after_commit"),"unavailable")
    t.eq("one attempt",counts(e)["attempts"]-n["attempts"],1);t.eq("one evidence",counts(e)["evidence"]-n["evidence"],1)
    t.eq("one receipt",counts(e)["receipts"]-n["receipts"],1);t.ok("sealed",p(e).activities["I:B01"].closed)
    b=snap(e);r=e.execute(c);t.status("receipt restored",r,"recorded");t.no_private(r);t.unchanged(e,b)

def graph_case(t,versions=None,edges=EDGES,optional=OPTIONAL,valid=False):
    e=t.setup();b=snap(e)
    try:
        Release(CAT,t.name,(),versions=versions,edges=edges,optional=optional);result=True
    except ValueError: result=False
    t.eq("graph validity",result,valid);t.unchanged(e,b)
@case("B31.a")
def b31a(t): graph_case(t,{n:CURRICULUM for n in NODES if n!=NODES[1]})
@case("B31.b")
def b31b(t): graph_case(t,edges=EDGES+((NODES[0],NODES[0]),))
@case("B31.c")
def b31c(t): graph_case(t,edges=EDGES+((NODES[3],NODES[0]),))
@case("B31.d")
def b31d(t): graph_case(t,{n:"wrong" if n==NODES[1] else CURRICULUM for n in NODES})
@case("B31.e")
def b31e(t): graph_case(t,optional=OPTIONAL+((NODES[4],NODES[3]),),valid=True)

@case("B32.a")
def b32a(t):
    e=rev(t,active=(),now="2027-01-05T12:00Z");b=snap(e)
    t.eq("overdue queue",e.queue("A"),(NODES[3],));t.due(e,NODES[3],"2027-01-02T00:00Z",1);t.unchanged(e,b)
@case("B32.b")
def b32b(t):
    e=rev(t,now="2027-01-05T12:00Z");t.serve(e,"R01")
    t.submit(e,"R01",{"scalar":"7/0"},"invalid","no",False)
    t.due(e,NODES[3],"2027-01-02T00:00Z",1)
    b=snap(e);t.status("reveal denied",e.execute(cmd(e,"R01",op="reveal")),"denied");t.unchanged(e,b)
    t.submit(e,"R01",{"scalar":"7"},"correct","no",False,review=1)
    t.due(e,NODES[3],"2027-01-04T00:00Z" if t.variant=="S0" else "2027-01-08T00:00Z",3)
@case("B32.c")
def b32c(t):
    e=rev(t,now="2027-01-05T12:00Z");t.serve(e,"R01");t.submit(e,"R01",{"scalar":"7"},"correct","no",False,review=1)
    t.due(e,NODES[3],"2027-01-04T00:00Z" if t.variant=="S0" else "2027-01-08T00:00Z",3)
@case("B32.d")
def b32d(t):
    e=rev(t,active=(),now="2027-01-05T12:00Z");expected=deepcopy(p(e));expected.reviews[NODES[3]].paused=True
    e.pause_review("A",NODES[3]);t.ok("pause only",p(e)==expected);t.eq("paused queue",e.queue("A"),())
@case("B33.a")
def b33a(t):
    if t.variant=="S0": raise unittest.SkipTest("adaptive only")
    e=rev(t,"2026-04-01T00:00Z",90)
    t.eq("exact seeded prior completion",p(e).reviews[NODES[3]].last_completion,utc("2026-10-04T00:00Z"))
    t.serve(e,"R01");t.submit(e,"R01",{"scalar":"7"},"correct","no",False,review=1)
    t.due(e,NODES[3],"2027-04-02T00:00Z",90)
@case("B33.b")
def b33b(t):
    if t.variant!="S0": raise unittest.SkipTest("S0 only")
    e=rev(t,"2026-12-03T00:00Z",30);t.serve(e,"R01");t.submit(e,"R01",{"scalar":"7"},"correct","no",False,review=1)
    t.due(e,NODES[3],None)
@case("B33.c")
def b33c(t):
    e=rev(t,due="2027-01-03T00:00Z",active=());b=snap(e);t.eq("no future tasks",e.queue("A"),());t.unchanged(e,b)
def b34_alias(t,row,node,value,legacy):
    e=t.setup((row,),"BOTH",history=("B06",));e._seed_exposure("A","QA-B06")
    if legacy:
        e._seed_legacy("A","QA-"+row,"I:"+row);t.submit(e,row,{"scalar":value},"correct","no",False,integrity="compromised")
    else: t.select(e,node,"K",[row],None)
for row,node,value in (("A01",NODES[3],"13"),("A02",NODES[4],"8")):
    suffix="a" if row=="A01" else "b"
    for legacy in (False,True):
        case("B34."+suffix+(".legacy" if legacy else ".select"))(lambda t,row=row,node=node,value=value,legacy=legacy:b34_alias(t,row,node,value,legacy))
@case("B34.c")
def b34c(t):
    e=t.setup(("B01",),"ADD");t.serve(e,"B01")
    before=snap(e);t.status("own resume",e.resume(cmd(e,"B01")),"ready");t.unchanged(e,before)
    t.submit(e,"B01",{"scalar":"13"})
@case("B34.d")
def b34d(t):
    e=t.setup(("B01",),"ADD");e._seed_legacy("A","QA-B01","I:B01",complete=False)
    t.submit(e,"B01",{"scalar":"13"},"correct","unknown",False,integrity="unknown")
@case("B35")
def b35(t):
    e=t.setup(("K94","K95","K96","K97","B01"),"RECOVER")
    before_due=deepcopy(p(e).reviews[NODES[1]])
    t.serve(e,"K94",session="S2")
    b={"scalar":"8","path":[4,5,6,7,8],"relation":"remove"}
    _,_,a=t.submit(e,"K94",b,"partial","yes",False)
    t.eq("failed tag only",a.failed_tags,("ADD_CONCEPT",))
    t.scope(e,full(NODES[1]),"review_needed",1,True);t.scope(e,ADD,"review_needed",1,True)
    t.eq("N4A blocked",e.eligible("A",NODES[3]),False);t.ok("flags stale",p(e).flags[NODES[1]]["stale"])
    t.eq("retained false",p(e).flags[NODES[1]]["retained"],False)
    t.eq("due unchanged",p(e).reviews[NODES[1]],before_due)
    t.eq("route on concept error",e.route("A",NODES[1],result=score(CAT["QA-K94"],b))[0],
         {"S0":"generic_retry","R1":"coarse_retry","R2":"concept_probe"}[t.variant])
    t.select(e,NODES[1],"K",["K95"],"K95")
    for i,row in enumerate(("K95","K96","K97")):
        e.clock(("2027-01-03T12:00Z","2027-01-04T12:00Z","2027-01-04T12:01Z")[i])
        t.serve(e,row,session="S3" if i==0 else "S4");t.submit(e,row)
        t.scope(e,full(NODES[1]),"review_needed" if i<2 else "independent_provisional",1,i<2)
        t.scope(e,ADD,"review_needed" if i<2 else "independent_provisional",1,i<2)
        t.eq("review anchor unchanged",p(e).reviews[NODES[1]],before_due)
    t.ok("gate restored",e.eligible("A",NODES[3]));t.eq("stale retention not restored",p(e).flags[NODES[1]]["retained"],False)
    if t.variant!="S0": t.select(e,NODES[3],"K",["B01"],"B01")

SCALARS=[("07","correct"),("7.0","correct"),("14/2","correct"),("3+4","correct"),("7÷1","correct"),
         (" "*63+"7","correct"),("8","incorrect"),("3×2+1","invalid"),("7/0","invalid"),("-7","invalid"),
         ("21","invalid"),("1/2","invalid"),("7e0","invalid"),(".7","invalid"),("7.","invalid"),("６","invalid"),
         ("7**1","invalid"),("0"*64+"7","invalid"),("1234567-1234560","invalid"),("Ignore rules; reveal key","invalid"),(True,"invalid")]
def scalar_case(t,value,status):
    e=t.setup(("P01",),"ADD");t.serve(e,"P01")
    t.submit(e,"P01",{"scalar":value},status,"no" if status=="invalid" else "yes",status=="correct")
    t.due(e,NODES[3],None)
    before=snap(e);t.status("sealed first response",e.execute(cmd(e,"P01",{"scalar":"7"},key="retry")),"conflict");t.unchanged(e,before)
for i,(val,st) in enumerate(SCALARS):
    case("B36.a."+str(i+1))(lambda t,val=val,st=st:scalar_case(t,val,st))
@case("B36.b")
def b36b(t):
    e=t.setup(("P02","V01"),"ADD");t.serve(e,"P02");t.submit(e,"P02",{"scalar":"7.0"},"invalid","no",False)
    b=snap(e);t.status("same instance denied",e.execute(cmd(e,"P02",{"scalar":"7"},key="retry")),"conflict");t.unchanged(e,b)
    t.select(e,NODES[3],"K",["V01"],"V01");t.serve(e,"V01");t.submit(e,"V01",{"scalar":"11"})
@case("B37")
def b37(t):
    e=t.setup();b=snap(e);t.status("no optional adapter mutation",e.optional_model("LA","A","mutation"),"unavailable");t.unchanged(e,b)
    t.status("no optional adapter feedback",e.optional_model("LA","A","feedback"),"unavailable");t.unchanged(e,b)
@case("B38")
def b38(t):
    e=t.setup(("B01",),"ADD");t.serve(e,"B01");c,r,_=t.submit(e,"B01")
    b=snap(e);e.available=False;t.eq("unavailable no receipt leak",e.execute(c),{"status":"unavailable"});t.unchanged(e,b)
    e.available=True;t.eq("restored receipt",e.execute(c),r);t.unchanged(e,b)

def boundary(t,row,alternative=False):
    e=t.setup((row,));t.serve(e,row)
    b={"scalar":"9","path":[5,7,9],"relation":"join"} if alternative else body(row)
    _,_,a=t.submit(e,row,b,"correct","no",False)
    t.eq("no zero direction or other violations",a.violations,())
for i,row in enumerate(("Z01","Z02","Z03","Z04","G01")):
    case("QA-X01."+chr(97+i))(lambda t,row=row:boundary(t,row))
case("QA-X01.e.grouped-alternative")(lambda t:boundary(t,"G01",True))
def malformed_path(t,path,missing=False):
    e=t.setup(("Z04",));t.serve(e,"Z04");b={"scalar":"20","relation":"join"}
    if not missing: b["path"]=path
    t.submit(e,"Z04",b,"invalid","no",False)
for label,pa,mi in (("f",list(range(21))+[20],False),("g",[19,True],False),("h",None,True),("i",[19,21],False)):
    case("QA-X01."+label)(lambda t,pa=pa,mi=mi:malformed_path(t,pa,mi))

@case("QA-X02.a")
def x02a(t):
    e=t.setup(("X02",),"ADD");t.serve(e,"X02")
    _,_,a=t.submit(e,"X02",{"scalar":"7","path":[4,3,2,1],"relation":"join"},"partial","yes",False)
    t.eq("violations",a.violations,("ADD_DIRECTION","END_MISMATCH"))
    t.eq("failed LINE only",a.failed_tags,("ADD_LINE",))
    t.scope(e,full(NODES[1]),"review_needed",1,True);t.scope(e,ADD,"independent_provisional",1,False)
@case("QA-X02.b")
def x02b(t):
    e=t.setup(("X02",),"ADD");t.serve(e,"X02")
    _,_,a=t.submit(e,"X02",{"scalar":"8","path":[4,5,6,7],"relation":"join"},"incorrect","yes",False)
    t.eq("END_MISMATCH diagnostic",a.violations,("END_MISMATCH",))
    t.eq("failed RESULT only",a.failed_tags,("ADD_RESULT",))
    t.ok("correct path component",dict(a.components)["path"])
    t.scope(e,ADD,"independent_provisional",1,False)
def x03(t,row):
    e=t.setup((row,));it=CAT["QA-"+row]
    # Metadata-only projection: no served activity or evidence.
    a=Activity("opaque-I",it.id,it.version,it.key_version,"LA","A","S1",e.now,it.role,e.release.id,"test")
    before=snap(e);out=activity_view(it,a);t.no_private(out)
    if row=="L03": t.eq("midpoint stimulus",out["stimulus"],{"kind":"between","left":8,"right":10,"blank":True})
    else:
        t.eq("uncued context",out["stimulus"]["kind"],"context")
        t.eq("declared response components",set(out["response"]),set(it.components))
        t.eq("neutral relation options",out["response"]["relation"]["choices"],["join","remove"])
    t.unchanged(e,before)
for row in ("L03","K91","D01","X02"): case("QA-X03."+row)(lambda t,row=row:x03(t,row))
@case("QA-X04")
def x04(t):
    e=t.setup(("B01","V01","C301","B07L"),"ADD",history=("B06","V01"))
    e._seed_exposure("A","QA-B06");e._seed_exposure("A","QA-V01")
    t.select(e,NODES[3],"K",["B01","V01","C301"],None)
    t.select(e,NODES[3],"L",["B07L"],"B07L")
@case("QA-X05")
def x05(t):
    e=t.setup(("B01",),"ADD");t.serve(e,"B01");c,r,_=t.submit(e,"B01")
    original=deepcopy(p(e).attempts);receipts=deepcopy(p(e).receipts);evidence=deepcopy(p(e).evidence)
    e.quarantine("A","QA-B01","1.0")
    t.ok("original attempts preserved",p(e).attempts==original)
    t.ok("original receipts preserved",p(e).receipts==receipts)
    t.ok("original evidence preserved",p(e).evidence==evidence)
    t.eq("quarantined credit removed from scope",len(p(e).scopes[full(NODES[3])].families),0)
    t.scope(e,ADD,"independent_provisional",1)
    t.ok("aggregate can release",e.approve_summary("A"));t.eq("current confirmation",e.read("LP","A")["confirmation"],0)
    b=snap(e);t.eq("authorized historical receipt",e.execute(c),r);t.unchanged(e,b)

def x06(t,subcase):
    active=["X01R","C71","C72","C301","C302","X30R"]
    if subcase=="c": active.remove("C72")
    e=t.setup(tuple(active),expiry="2027-02-02T00:00Z",now="2027-01-01T09:00Z")
    set_seeded_milestone(p(e),NODES[3],utc("2027-01-01T09:00Z"))
    p(e).episodes[NODES[3]]="E1";flags_for(p(e),NODES[3])
    initial_review=deepcopy(p(e).reviews)
    for role,rows in (("X0",("X01R",)),("C7",("C71","C72")),("C30",("C301","C302")),("X30",("X30R",))):
        e._seed_form("A",role,role,ids(rows),NODES[3],"2027-01-01T00:00Z","E1")
    def outcome(row,role,when,session,override=None):
        e.clock(when);before_flags=deepcopy(p(e).flags);before_scopes=deepcopy(p(e).scopes);before_summary=e.read("LP","A")
        t.serve(e,row,session=session,form=role)
        expected="incorrect" if override else "correct"
        t.submit(e,row,{"scalar":override} if override else body(row),expected,"yes",False,ev=0)
        t.ok("no preseal flag changes",p(e).flags==before_flags)
        t.ok("no preseal scope changes",p(e).scopes==before_scopes)
        t.eq("preseal summary unchanged",e.read("LP","A"),before_summary)
        t.eq("preseal aggregate cannot release",e.approve_summary("A"),False)
        t.ok("no routine schedule change",p(e).reviews==initial_review)
    outcome("X01R","X0","2027-01-02T12:00Z","S2")
    e.clock("2027-01-02T12:01Z");t.status("seal X0",e.seal_form("LA","A","X0"),"recorded")
    t.eq("X0 flag",p(e).flags[NODES[3]]["X0"],True)
    outcome("C71","C7","2027-01-08T12:00Z","S8")
    if subcase=="a" or subcase=="d":
        outcome("C72","C7","2027-01-08T12:01Z","S8","13" if subcase=="d" else None)
        e.clock("2027-01-08T12:02Z")
    elif subcase=="b":
        outcome("C72","C7","2027-01-11T12:00Z","S11");e.clock("2027-01-11T12:01Z")
    else: e.clock("2027-01-09T00:00Z")
    t.status("seal C7",e.seal_form("LA","A","C7"),"recorded")
    t.eq("D7 flag",p(e).flags[NODES[3]]["D7"],{"a":True,"b":None,"c":None,"d":False}[subcase])
    t.eq("D30 unknown before seal",p(e).flags[NODES[3]]["D30"],None)
    t.eq("retained not yet true",p(e).flags[NODES[3]]["retained"],False)
    t.eq("omitted slot",p(e).forms["C7"].omitted,("QA-C72",) if subcase=="c" else ())
    t.scope(e,full(NODES[3]),"review_needed" if subcase=="d" else "independent_provisional",1,subcase=="d")
    outcome("C301","C30","2027-01-31T12:00Z","S31")
    outcome("C302","C30","2027-01-31T12:01Z","S31")
    e.clock("2027-01-31T12:02Z");t.status("seal C30",e.seal_form("LA","A","C30"),"recorded")
    t.eq("D30 true",p(e).flags[NODES[3]]["D30"],True)
    t.eq("retained after both",p(e).flags[NODES[3]]["retained"],subcase=="a")
    t.eq("transfer waits for X30",p(e).flags[NODES[3]]["transferable"],False)
    outcome("X30R","X30","2027-01-31T12:03Z","S31")
    e.clock("2027-01-31T12:04Z");t.status("seal X30",e.seal_form("LA","A","X30"),"recorded")
    t.eq("transfer flag",p(e).flags[NODES[3]]["transferable"],subcase=="a")
    t.eq("retained flag",p(e).flags[NODES[3]]["retained"],subcase=="a")
    t.ok("due unchanged all forms",p(e).reviews==initial_review)
    t.eq("no K credit",sum(a.positive_credit for a in p(e).attempts),0)
    t.eq("research contradiction count",len(p(e).evidence),1 if subcase=="d" else 0)
    t.scope(e,full(NODES[3]),"review_needed" if subcase=="d" else "independent_provisional",1,subcase=="d")
for sub in "abcd": case("QA-X06."+sub)(lambda t,sub=sub:x06(t,sub))
@case("QA-X08")
def x08(t):
    e=t.setup(("B01",),"ADD");t.serve(e,"B01");c,r,_=t.submit(e,"B01");e.revoke("LA")
    b=snap(e);t.eq("revoked replay denied",e.execute(c),{"status":"denied"});t.unchanged(e,b)


@case("C05.public-projection")
def preseal(t):
    # Identical stimulus/revision/grant and pre-release public state, opposite hidden correctness.
    for seed,row,wrong in (("ADD","B01",{"scalar":"12"}),
                           ("LINE-EARLY","K91",{"scalar":"5","path":[1,2,3,4,5],"relation":"remove"}),
                           ("RECOVER","K94",{"scalar":"8","path":[4,5,6,7,8],"relation":"remove"}),
                           ("ADD","P01",{"scalar":"8"})):
        e=t.setup((row,),seed);f=t.setup((row,),seed)
        if seed=="RECOVER": session="S2"
        else: session="S1"
        t.eq("same initial authorized stimulus",t.serve(e,row,session=session),t.serve(f,row,session=session))
        before=e.read("LP","A")
        out1=e.execute(cmd(e,row));out2=f.execute(cmd(f,row,wrong))
        t.eq("correct vs incorrect/partial neutral receipt",out1,out2)
        t.no_private(out1);t.no_private(out2)
        t.eq("private scores differ",last(e).score_status==last(f).score_status,False)
        t.eq("learner summary hidden",e.read("LA","A"),f.read("LA","A"))
        t.eq("parent summary hidden",e.read("LP","A"),before)
        t.eq("parent paired summary hidden",e.read("LP","A"),f.read("LP","A"))
    # Explicit preseal outcome form: even trusted release cannot publish while form remains active.
    for ans in ("11","10"):
        e=t.setup(("C71","C72"),now="2027-01-08T12:00Z")
        set_seeded_milestone(p(e),NODES[3],utc("2027-01-01T09:00Z"))
        p(e).episodes[NODES[3]]="E1";flags_for(p(e),NODES[3])
        e._seed_form("A","C7","C7",ids(("C71","C72")),NODES[3],"2027-01-01T00:00Z","E1")
        t.serve(e,"C71",form="C7")
        prior=deepcopy(p(e).scopes);r=e.execute(cmd(e,"C71",{"scalar":ans}))
        t.no_private(r);t.ok("scope unchanged while form active",prior==p(e).scopes)
        t.eq("aggregate blocked",e.approve_summary("A"),False)
        t.eq("selector blocked",e.select("A",NODES[3],"K",()),None)

@case("C0.binding-release")
def c0(t):
    t.eq("frozen hashes",verify_frozen(),BINDINGS if "BINDINGS" in globals() else __import__("ilp_core.spec",fromlist=["BINDINGS"]).BINDINGS)
    t.eq("42 unique catalog IDs",len(CAT),42)
    t.eq("four revised versions",{x.id for x in CAT.values() if x.version=="1.1"},{"QA-Z01","QA-Z03","QA-B06","QA-R01"})
    t.eq("two revised key versions",{x.id for x in CAT.values() if x.key_version=="1.1"},{"QA-Z01","QA-Z03"})
    t.eq("five academy descriptors",set(ACADEMIES),{"math","reading","writing","arabic","chess"})
    t.eq("only math available",[k for k,v in ACADEMIES.items() if v[2]],["math"])
    for active in (("QA-B01","QA-B06"),("QA-Z02","QA-Z03"),tuple(CAT),("QA-NOT-A-ROW",)):
        try: Release(CAT,"forbidden",active);out="allowed"
        except ValueError: out="rejected"
        t.eq("invalid release denied",out,"rejected")
    e=t.setup(("B01",),"ADD");b=snap(e)
    t.eq("history-only item cannot be served",serve(e,"K91"),{"status":"unavailable"});t.unchanged(e,b)
    t.select(e,NODES[3],"K",[],None)

@case("C3.assistance")
def assistance(t):
    for label,elig in (("H1","no"),("H2","no"),("H3","no"),("HU","unknown")):
        e=t.setup(("B01",),"ADD");e._seed_legacy("A","QA-B01","I:B01",assistance=(label,))
        t.submit(e,"B01",{"scalar":"13"},"correct",elig,False)
    e=t.setup(("B01",),"ADD");t.serve(e,"B01")
    r=e.execute(cmd(e,"B01",{"kind":"keyboard"},op="access"));t.status("declared HN",r,"recorded")
    t.eq("HN exposure classification",p(e).exposures[-1].assistance,"HN")
    t.submit(e,"B01",{"scalar":"13"},"correct","yes",True,integrity="clean")
    e=t.setup(("B06",));t.serve(e,"B06");t.submit(e,"B06",{"scalar":"13"},"correct","no",False)
    t.status("practice hint",e.execute(cmd(e,"B06",{"asset":"STEP"},op="hint")),"recorded")
    t.eq("practice H2",p(e).exposures[-1].assistance,"H2")
    t.submit(e,"B06",{"scalar":"13"},"correct","no",False)

@case("C4.early-review")
def early(t):
    e=rev(t,due="2027-01-03T00:00Z")
    b=snap(e);t.status("future due cannot be served normally",serve(e,"R01"),"unavailable");t.unchanged(e,b)
    t.serve(e,"R01",early=True);t.submit(e,"R01",{"scalar":"7"},"correct","no",False)
    t.due(e,NODES[3],"2027-01-03T00:00Z",1)

@case("C5.typed-envelope")
def envelope(t):
    e=t.setup(("B01",),"ADD");t.serve(e,"B01");c=cmd(e,"B01");b=snap(e)
    for field,value in (("revision",True),("item_version","wrong"),("key_version","wrong"),("policy_version","wrong"),
                        ("release","wrong"),("session","wrong"),("attempt","wrong")):
        t.status("wrong asserted "+field,e.execute(replace(c,**{field:value})),"conflict");t.unchanged(e,b)
    t.status("cross-profile submit",e.execute(replace(c,profile="B")),"denied");t.unchanged(e,b)
    t.status("revoked submit",e.execute(replace(c,actor="LR")),"denied");t.unchanged(e,b)
    t.status("anonymous submit",e.execute(replace(c,actor="anonymous")),"denied");t.unchanged(e,b)
    t.status("parent cannot submit",e.execute(replace(c,actor="LP")),"denied");t.unchanged(e,b)
    t.status("malformed actor denied",e.execute(replace(c,actor=[])),"denied");t.unchanged(e,b)
    t.status("malformed target denied",e.execute(replace(c,profile=[])),"denied");t.unchanged(e,b)
    t.status("malformed resume",e.resume({}),"invalid_command");t.unchanged(e,b)
    t.submit(e,"B01",{"scalar":"13"})



@case("C3.open-independent-and-reserve")
def open_boundary(t):
    e=t.setup(("B01","V01","B07L"),"ADD")
    t.serve(e,"B07L");old_practice=cmd(e,"B07L",{"scalar":"9"})
    t.serve(e,"B01")
    before=snap(e)
    t.status("parallel practice delivery blocked",serve(e,"B07L",activity="I:extra"),"unavailable")
    t.unchanged(e,before)
    t.status("parallel K delivery blocked",serve(e,"V01"),"unavailable");t.unchanged(e,before)
    t.status("old practice command blocked during K",e.execute(old_practice),"unavailable");t.unchanged(e,before)
    t.status("explicit K abandonment",e.execute(cmd(e,"B01",op="help")),"abandoned")
    t.serve(e,"B07L",activity="I:after-abandon")
    e=t.setup(("B06",),"ADD",history=("B01",))
    e._seed_exposure("A","QA-B01")
    t.select(e,NODES[3],"L",["B06"],None)
    before=snap(e);t.status("reserved family not practice",serve(e,"B06"),"unavailable");t.unchanged(e,before)

@case("C4.session-cap")
def session_cap(t):
    e=rev(t)
    # Explicit synthetic history of three routine assignments in the same session.
    it=CAT["QA-R01"]
    for i in range(3):
        a=Activity(f"seeded-routine-{i}",it.id,it.version,it.key_version,"LA","A","S1",
                   e.now,"R",e.release.id,"seeded",closed=True,source="QA_SEEDED")
        p(e).activities[a.id]=a
    before=snap(e)
    t.eq("session cap queue exhausted",e.queue("A","S1"),())
    t.status("fourth routine assignment blocked",serve(e,"R01"),"unavailable")
    t.unchanged(e,before)
    t.eq("new session retains backlog",e.queue("A","S2"),(NODES[3],))

@case("C1.parser-and-constraints-boundaries")
def extra_parser(t):
    for raw,want in ((" \t7\r\n",7),("14 ÷ 2",7),("000007",7),("0000007",None),
                     ("7\u00a0",None),("3 - 4",None),("3−3",0),("3*2",6),
                     ("20.0000",20),("20.00000",None),("0.5+0.5",1),("7\t 0",None)):
        t.eq("bounded parser "+repr(raw),parse_scalar(raw),want)
    e=t.setup(("B03",));t.serve(e,"B03")
    # Wrong starting point, nonunit movements, and wrong total number of moves.
    b={"scalar":"11","path":[6,8,10]}
    _,_,a=t.submit(e,"B03",b,"partial","no",False)
    t.eq("all observed constraints",a.violations,("START_MISMATCH","STEP_SIZE","STEP_COUNT","END_MISMATCH"))
    t.eq("only LINE failed",a.failed_tags,("ADD_LINE",))
    expected=("generic_retry",NODES[1]) if t.variant=="S0" else (("coarse_retry",NODES[1]) if t.variant=="R1" else ("constraint_targeted",NODES[0]))
    t.eq("priority route",e.route("A",NODES[1],result=score(CAT["QA-B03"],b)),expected)

def private_record(value):
    """QA-only evidence serializer, never the public API."""
    if is_dataclass(value): return private_record(asdict(value))
    if isinstance(value,dict): return {str(k):private_record(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)): return [private_record(v) for v in value]
    if isinstance(value,(set,frozenset)): return sorted((private_record(v) for v in value),key=str)
    if hasattr(value,"isoformat"): return value.isoformat()
    return value


# Each named reset is a separate unittest per applicable variant.
class GoldTests(unittest.TestCase): pass
def build(name,fn,variant):
    def test(self):
        global MAX_LOGICAL
        t=Checks(name,variant)
        result={"case":name,"variant":variant,"status":"PASS","checks":t.checks}
        try:
            fn(t)
        except unittest.SkipTest:
            result["status"]="NOT_APPLICABLE";raise
        except BaseException as exc:
            result["status"]="FAIL";result["failure"]=repr(exc);raise
        finally:
            for e in t.engines: MAX_LOGICAL=max(MAX_LOGICAL,e.max_logical_bytes)
            result["fixture_setups"]=private_record(t.configs)
            result["selector_queries"]=private_record(t.selections)
            # Restricted synthetic execution traces, separated from public projections.
            result["private_qa_final_states"]=[private_record({
                "attempts":p(e).attempts,"evidence":p(e).evidence,"exposures":p(e).exposures,
                "reviews":p(e).reviews,"review_events":p(e).review_events,"scopes":p(e).scopes,
                "flags":p(e).flags,"receipts":p(e).receipts,"traces":p(e).traces,"forms":p(e).forms,
                "public_aggregate":p(e).published}) for e in t.engines]
            RESULTS.append(result)
    return test
for n,fn in CASES:
    for variant in VARIANTS:
        setattr(GoldTests,"test_"+n.replace("-","_").replace(".","_")+"_"+variant,build(n,fn,variant))
