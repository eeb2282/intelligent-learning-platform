"""D06 generic AUTHOR synthetic regressions. Not D03/D08 controlled unseen tests.

No reviewer-held corpus, expected values or outcomes are read or embedded.
"""
from dataclasses import replace
from copy import deepcopy
import json, unittest
from ilp_core.spec import BINDINGS, Item, Release, load_catalog, validate_item, family_for, NODES, sha
from ilp_core.reviewer import ReviewerApproval, ReviewerRelease, admit_unseen, new_engine
from ilp_core.engine import Engine, Command, AUTHORITY
from ilp_core.state import utc, full, set_seeded_milestone, flags_for
from .harness import setup, serve, cmd, snap, p
from .test_gold import Checks, private_record

RESULTS=[]
MAX_LOGICAL=0
CASES=[]
VARIANTS=("S0","R1","R2")
def case(name):
    def deco(fn): CASES.append((name,fn));return fn
    return deco

def row(name,op,args,role="L",node=None,components=("scalar",),access="scalar",assets=("NEUTRAL",)):
    # Deliberately simple public author-created records, not copied unseen content.
    args=list(args)
    value=(args[0]+args[1] if op=="add" else args[0]-args[1] if op=="sub" else args[0]+1 if op=="next" else (args[0]+args[1])//2 if op=="mid" else args[0])
    if op in ("add","sub"):
        prefix="ADD" if op=="add" else "SUB"
        tags=[prefix+{"scalar":"_RESULT","path":"_LINE","relation":"_CONCEPT"}[c] for c in components]
        node=node or NODES[3 if op=="add" else 4]
    else:
        tags=[{"loc":"LOC","next":"ORDER","mid":"ORDER","count":"COUNT"}[op]];node=NODES[0]
    key={}
    if "scalar" in components:key["scalar"]=value
    if "path" in components:key["path"]=list(range(args[0],value+(1 if op=="add" else -1),1 if op=="add" else -1))
    if "relation" in components:key["relation"]="join" if op=="add" else "remove"
    return {"id":"QA-AUTHOR-"+name,"namespace":"QA_UNSEEN","node":node,"tags":tags,"role":role,"op":op,"args":args,"key":key,"components":list(components),"family":family_for(op,args),"assets":list(assets),"access":access}

def raw_rows(rows):return b"".join((json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode() for x in rows)
def approval(raw,active=(),history=(),quarantine=(),**kw):
    base=ReviewerApproval("QA-M20-UNSEEN/D06-AUTHOR-TEST",sha(raw),BINDINGS["contract"],BINDINGS["gold"],
        "D06-AUTHOR-ONLY","MR02-C09-generic-regression-not-independent","author-test-pool-inventory",
        tuple(active),tuple(history),tuple(quarantine),(),())
    return replace(base,**kw)
def load(rows,active=(),history=(),quarantine=(),**kw):
    raw=raw_rows(rows);return admit_unseen(raw,approval(raw,active,history,quarantine,**kw))
def engine(t,rows,active=(),history=(),quarantine=(),**kw):
    raw=raw_rows(rows);cfg=approval(raw,active,history,quarantine,**kw);e=new_engine(raw,cfg,t.variant)
    t.engines.append(e);return e

def expect_error(t,label,fn,reason):
    try:fn();actual="ACCEPTED"
    except ValueError as exc:actual=str(exc)
    t.eq(label,actual,reason)
def reject(t,e,c,label,status="invalid_command"):
    before=deepcopy((e.profiles,e.grants,e.now,e.max_logical_bytes,e.available))
    actual=e.resume(c)
    t.eq(label,actual,{"status":status})
    t.eq(label+" unchanged",(e.profiles,e.grants,e.now,e.max_logical_bytes,e.available)==before,True)

def resume_ok(t,e,c,label):
    before=deepcopy((e.profiles,e.grants,e.now,e.max_logical_bytes,e.available))
    out=e.resume(c);t.status(label,out,"ready");t.no_private(out)
    t.eq(label+" read-only",(e.profiles,e.grants,e.now,e.max_logical_bytes,e.available)==before,True)

@case("R01.resume_types_authority")
def resume_types(t):
    e=setup("D06-RESUME",t.variant,("B01",),"ADD");t.engines.append(e);t.status("initial serve",serve(e,"B01"),"ready")
    c=cmd(e,"B01",b={},op="resume");resume_ok(t,e,c,"valid empty resume")
    resume_ok(t,e,cmd(e,"B01"),"legacy captured submit read-only")
    for x in (False,True,0.0,1.0,"0",None,[],{},-1):reject(t,e,replace(c,revision=x),"revision "+repr(x))
    reject(t,e,replace(c,revision=1),"stale integer","conflict")
    for field in ("activity","attempt","session","item_version","key_version","release","policy_version","operation","request_key"):
        for val in (None,[],{},False,0,0.0,""):
            reject(t,e,replace(c,**{field:val}),f"{field} {val!r}")
    for field in ("attempt","session","item_version","key_version","release","policy_version"):
        reject(t,e,replace(c,**{field:"wrong"}),field+" mismatch","conflict")
    reject(t,e,replace(c,activity="other"),"unknown activity","denied")
    for field in sorted(AUTHORITY):
        for val in (False,"same"):
            reject(t,e,replace(c,body={field:val}),"authority "+field+repr(val),"invalid_authority_fields")
    for b in ([],None,{1:"x"},{"scalar":"13"},{"unknown":1}):
        reject(t,e,replace(c,body=b),"invalid resume body "+repr(b))
    for b in ({"scalar":13},{"scalar":True},{"scalar":"0"*65},{"path":[0,1]},{"x":0}):
        reject(t,e,replace(c,operation="submit",body=b),"malformed captured submit "+repr(b))
    reject(t,e,replace(c,operation="hint"),"unsupported operation")
    for actor,profile in (("LA","B"),("LR","A"),("LP","A"),("P2","A"),("anonymous","A"),([],"A"),("LA",{})):
        reject(t,e,replace(c,actor=actor,profile=profile,body={"mode":"independent"},revision=False),"authorization first "+repr((actor,profile)),"denied")
    e.revoke("LA");reject(t,e,c,"revoked formerly valid command","denied")

@case("R02.resume_boundaries")
def resume_boundaries(t):
    e=setup("D06-RESUME-BOUNDARY",t.variant,("B01","B07L"),"ADD");t.engines.append(e)
    t.status("practice served",serve(e,"B07L"),"ready");practice=cmd(e,"B07L",b={},op="resume")
    t.status("K served",serve(e,"B01"),"ready");k=cmd(e,"B01",b={},op="resume")
    reject(t,e,practice,"old practice resume blocked during independent","unavailable");resume_ok(t,e,k,"own active K")
    t.status("submit once",e.execute(cmd(e,"B01")),"recorded")
    reject(t,e,k,"sealed K resume","conflict")
    resume_ok(t,e,practice,"practice available after K closes")
    e.quarantine("A","QA-B07L","1.0");reject(t,e,practice,"quarantined resume","unavailable")

@case("R03.unseen_approval_public_isolation")
def admission(t):
    r=row("NOVEL","add",(2,2));rid=r["id"];raw=raw_rows([r]);cfg=approval(raw,(rid,))
    rel=admit_unseen(raw,cfg);t.eq("namespace",rel.namespace,"QA_UNSEEN");t.eq("approved exact digest",rel.manifest_sha256,sha(raw))
    t.eq("actual membership",rel.active,(rid,));t.eq("source reference",rel.provenance["approval_ref"],cfg.approval_ref)
    t.eq("trust supplied externally",rel.provenance["reviewer_id"],"D06-AUTHOR-ONLY")
    expect_error(t,"public validate rejects unseen",lambda:validate_item(rel.catalog[rid]),"namespace")
    for active,hist in (((rid,),()),((),(rid,))):
        expect_error(t,"public release rejects unseen "+str((active,hist)),lambda:Release(rel.catalog,"bad",active,hist),"unapproved_public_catalog")
    expect_error(t,"public rejects renamed unapproved row",lambda:Release({rid:replace(rel.catalog[rid],namespace="QA_PUBLIC")},"bad",(rid,)),"unapproved_public_catalog")
    expect_error(t,"unknown release class",lambda:Engine(object(),t.variant),"release_type")
    expect_error(t,"no trusted config",lambda:admit_unseen(raw,None),"trusted_approval_required")
    expect_error(t,"wrong expected hash",lambda:admit_unseen(raw,replace(cfg,manifest_sha256="0"*64)),"unapproved_manifest_hash")
    expect_error(t,"raw tampering",lambda:admit_unseen(raw+b"\n",cfg),"unapproved_manifest_hash")
    expect_error(t,"wrong contract",lambda:admit_unseen(raw,replace(cfg,contract_sha256="0"*64)),"policy_binding")
    expect_error(t,"wrong gold",lambda:admit_unseen(raw,replace(cfg,gold_sha256="0"*64)),"policy_binding")
    expect_error(t,"public release ID",lambda:admit_unseen(raw,replace(cfg,release_id="QA-M20-PUBLIC-v1.2-REVIEW/test")),"release_namespace")
    for ns in ("QA_PUBLIC","DEV","LEARNER","QA_SEEDED"):
        bad=dict(r,namespace=ns);expect_error(t,"deny "+ns,lambda:load([bad],(rid,)),"namespace")
    expect_error(t,"unknown membership",lambda:load([r],("QA-not-here",)),"release_membership_or_quarantine")
    expect_error(t,"active quarantined",lambda:load([r],(rid,),quarantine=(rid,)),"release_membership_or_quarantine")
    expect_error(t,"history quarantined",lambda:load([r],history=(rid,),quarantine=(rid,)),"release_membership_or_quarantine")
    expect_error(t,"duplicate IDs",lambda:load([r,r],(rid,)),"cross_pool_or_duplicate_id")
    expect_error(t,"key mismatch",lambda:load([dict(r,key={"scalar":5})],(rid,)),"scalar_key")
    expect_error(t,"bool key invalid",lambda:load([dict(r,key={"scalar":True})],(rid,)),"scalar_key")
    expect_error(t,"family mismatch",lambda:load([dict(r,family="fake")],(rid,)),"family")
    expect_error(t,"unknown role",lambda:load([dict(r,role="DEV")],(rid,)),"node_or_role")
    expect_error(t,"unknown field",lambda:load([dict(r,oracle="wrong")],(rid,)),"row_schema")
    expect_error(t,"pool collision external family",lambda:load([r],(rid,),other_pool_families=(r["family"],)),"cross_pool_family")
    expect_error(t,"pool collision external ID",lambda:load([r],(rid,),other_pool_ids=(rid,)),"cross_pool_or_duplicate_id")
    # Existing public and known quarantined curriculum families independently denied.
    pub=row("PUB-FAMILY","add",(8,5));cand=row("CAND-FAMILY","add",(3,9))
    expect_error(t,"public family overlap",lambda:load([pub],(pub["id"],)),"cross_pool_family")
    expect_error(t,"candidate family overlap",lambda:load([cand],(cand["id"],)),"cross_pool_family")
    expect_error(t,"public ID overlap",lambda:load([dict(r,id="QA-B01")],("QA-B01",)),"cross_pool_or_duplicate_id")
    # Nothing is admitted solely because the input claims a hash or namespace.
    t.eq("public catalog unchanged",len(load_catalog()),42)

@case("R04.unseen_generic_workloads_and_provenance")
def generic(t):
    # Non-public IDs, roles, numbers and membership; private seeds are explicitly history-only.
    hist=[row("D1","add",(1,1),"K",NODES[1],("relation",),"concept"),
          row("D2","add",(1,2),"K",NODES[1],("relation",),"concept"),
          row("D3","add",(1,3),"K",NODES[1],("relation",),"concept")]
    ks=[row("N1","add",(2,2),"K"),row("N2","add",(0,4),"K"),row("N3","add",(0,6),"K")]
    l=row("PRAC","add",(0,7),"L",assets=("NEUTRAL","STEP","SOLUTION"))
    r=row("RECALL","add",(0,8),"R",assets=("NEUTRAL","SOLUTION"))
    q=row("QUAR","add",(0,9),"L")
    active=tuple(x["id"] for x in ks+[l,r]);history=tuple(x["id"] for x in hist+[r]);e=engine(t,hist+ks+[l,r,q],active,history,(q["id"],))
    for i,x in enumerate(hist):e._seed_correct("A",x["id"],"seed1" if i<2 else "seed2",("2027-01-01T08:00Z","2027-01-01T08:01Z","2027-01-02T08:00Z")[i],i)
    t.ok("concept prerequisite",e.eligible("A",NODES[3]));t.eq("seed provenance",[a.source for a in p(e).attempts],["QA_SEEDED"]*3)
    t.eq("history-only serve denied",e.serve("LA","A",hist[0]["id"],"history","S1"),{"status":"unavailable"})
    t.eq("quarantine inactive",e.serve("LA","A",q["id"],"quarantine","S1"),{"status":"unavailable"})
    t.eq("public row not in unseen",e.serve("LA","A","QA-B01","pub","S1"),{"status":"unavailable"})
    for i,x in enumerate(ks):
        if i==2:e.clock("2027-01-03T12:00Z")
        sess="learn1" if i<2 else "learn2";aid="newK"+str(i)
        chosen=e.select("A",NODES[3],"K",[x["id"]]);t.eq("explicit unseen selection",chosen,x["id"])
        out=e.serve("LA","A",x["id"],aid,sess);t.status("serve novel K",out,"ready");t.no_private(out)
        t.eq("activity/exposure provenance",(p(e).activities[aid].source,p(e).exposures[-1].source),("QA_UNSEEN","QA_UNSEEN"))
        c=e.command("LA","A",aid,"submit"+aid,{"scalar":str(x["key"]["scalar"])})
        resume_ok(t,e,replace(c,operation="resume",body={}),"novel own resume")
        out=e.execute(c);t.status("novel scored",out,"recorded");t.no_private(out)
        a=p(e).attempts[-1];t.eq("attempt/evidence source",(a.source,p(e).evidence[-1].source),("QA_UNSEEN","QA_UNSEEN"))
        t.eq("item/family/release",(a.item,p(e).evidence[-1].family,a.release),(x["id"],x["family"],e.release.id))
        t.ok("clean correct credit",a.positive_credit);b=snap(e);t.eq("idempotent unseen",e.execute(c),out);t.unchanged(e,b)
    t.eq("new milestone",p(e).scopes[full(NODES[3])].status,"independent_provisional")
    t.eq("initial due",p(e).reviews[NODES[3]].due.isoformat(),"2027-01-04T00:00:00+00:00")
    aid="L";t.status("practice serve",e.serve("LA","A",l["id"],aid,"learn2"),"ready")
    t.status("unseen hint",e.execute(e.command("LA","A",aid,"H",{"asset":"STEP"},"hint")),"recorded")
    t.eq("hint provenance",p(e).exposures[-1].source,"QA_UNSEEN")
    t.status("practice score",e.execute(e.command("LA","A",aid,"L",{"scalar":"7"})),"recorded")
    t.ok("practice not confirmation",not p(e).attempts[-1].positive_credit)
    # Familiar routine row arbitrary ID, seeded by explicit trusted harness reference.
    e._seed_review("A","2027-01-03T00:00Z",1,"2027-01-04T00:00Z",item_id=r["id"])
    e.clock("2027-01-04T12:00Z");t.status("generic routine serve",e.serve("LA","A",r["id"],"routine","review"),"ready")
    t.status("generic routine correct",e.execute(e.command("LA","A","routine","R",{"scalar":"8"})),"recorded")
    t.eq("routine provenance",p(e).attempts[-1].source,"QA_UNSEEN")
    t.status("generic familiar recall reveal",e.execute(e.command("LA","A","routine","reveal",{},"reveal")),"recorded")
    t.eq("reveal provenance",p(e).exposures[-1].source,"QA_UNSEEN")
    t.ok("approve unseen aggregate",e.approve_summary("A"))
    t.eq("aggregate excludes seeds",e.read("LP","A"),{"status":"released","scored":5,"confirmation":3,"practice":1,"routine":1,"outcome":0})
    t.eq("cross profile denial",e.read("LA","B"),{"status":"denied"})
    e.quarantine("A",ks[0]["id"],"1.0");t.eq("runtime quarantine",e.serve("LA","A",ks[0]["id"],"again","S9"),{"status":"unavailable"})
    t.ok("reprojection aggregate",e.approve_summary("A"));t.eq("quarantined credit excluded",e.read("LP","A")["confirmation"],2)
    fresh_e=Engine(e.release,t.variant);t.engines.append(fresh_e)
    t.eq("new isolated state",len(p(fresh_e).attempts),0)

@case("R05.unseen_family_aliases_and_history")
def aliases(t):
    l=row("OLD","add",(0,12));k=row("FRESH","add",(12,0),"K");a,b=l["id"],k["id"]
    expect_error(t,"same family active",lambda:load([l,k],(a,b)),"active_family_collision")
    expect_error(t,"unapproved history alias",lambda:load([l,k],(b,),(a,)),"unapproved_history_family_collision")
    prerequisites=[row("ALIAS-D1","add",(1,1),"K",NODES[1],("relation",),"concept"),
                   row("ALIAS-D2","add",(1,2),"K",NODES[1],("relation",),"concept"),
                   row("ALIAS-D3","add",(1,3),"K",NODES[1],("relation",),"concept")]
    history=(a,)+tuple(x["id"] for x in prerequisites)
    e=engine(t,[l,k]+prerequisites,(b,),history,history_alias_pairs=((a,b),))
    for i,x in enumerate(prerequisites):
        e._seed_correct("A",x["id"],"s1" if i<2 else "s2",("2027-01-01T08:00Z","2027-01-01T08:01Z","2027-01-02T08:00Z")[i],i)
    t.ok("gate satisfied before exposure check",e.eligible("A",NODES[3]))
    t.eq("clean candidate before historical exposure",e.select("A",NODES[3],"K",[b]),b)
    e._seed_exposure("A",a);before=snap(e)
    t.eq("history alias denies serve",e.serve("LA","A",b,"blocked","s"),{"status":"insufficient_clean_evidence"});t.unchanged(e,before)
    t.eq("history reference not active",e.serve("LA","A",a,"old","s"),{"status":"unavailable"})
    t.eq("history alias still excluded from selector",e.select("A",NODES[3],"K",[b]),None)
    # Independent fresh workload of same raw catalog must be explicitly admitted/reset.
    other=engine(t,[l,k],(a,));t.status("separate case reset",other.serve("LA","A",a,"practice","s"),"ready")

@case("R06.unseen_construct_validation")
def constructs(t):
    r=row("LINE","add",(0,13),"L",NODES[1],("scalar","path"),"combined");rid=r["id"]
    expect_error(t,"malformed path",lambda:load([dict(r,key={"scalar":13,"path":[0,13]})],(rid,)),"path_key")
    expect_error(t,"incorrect tags",lambda:load([dict(r,tags=["ADD_CONCEPT","ADD_RESULT"])],(rid,)),"tag_mapping")
    expect_error(t,"bad reserved assets",lambda:load([dict(r,role="K",assets=["NEUTRAL","STEP"])],(rid,)),"reserved_assets")
    e=engine(t,[r],(rid,));out=e.serve("LA","A",rid,"line","s");t.status("generic path serve",out,"ready");t.no_private(out)
    t.eq("declared components only",set(out["response"]),{"scalar","path"})
    c=e.command("LA","A","line","path",{"scalar":"13","path":list(range(14))});resume_ok(t,e,c,"valid typed captured path")
    for path in ([0,True],[0,21],[],"0,1",list(range(22))):reject(t,e,replace(c,body={"scalar":"13","path":path}),"invalid captured path "+repr(path))
    t.status("generic exact path score",e.execute(c),"recorded");t.eq("correct",p(e).attempts[-1].score_status,"correct")

@case("R07.unseen_generic_outcome_projection")
def outcome_projection(t):
    x=row("SUB-X0","sub",(19,2),"X0");rid=x["id"]
    e=engine(t,[x],(rid,));set_seeded_milestone(p(e),NODES[4],utc("2027-01-01T09:00Z"))
    p(e).episodes[NODES[4]]="AUTHOR-E1";flags_for(p(e),NODES[4])
    e._seed_form("A","AUTHOR-X","X0",(rid,),NODES[4],"2027-01-01T00:00Z","AUTHOR-E1")
    before=deepcopy((p(e).flags,p(e).scopes,p(e).reviews));out=e.serve("LA","A",rid,"outcome","s",form="AUTHOR-X")
    t.status("subtraction transfer serve",out,"ready");t.no_private(out)
    t.eq("subtraction stimulus matches task",out["stimulus"],{"kind":"context","text":"A group has 19 objects. Remove 2 objects. Find how many remain."})
    rec=e.execute(e.command("LA","A","outcome","sub",{"scalar":"17"}));t.status("outcome receipt",rec,"recorded");t.no_private(rec)
    t.eq("neutral preseal receipt",set(rec),{"status","activity","receipt"});t.eq("preseal flags/scopes/reviews",(p(e).flags,p(e).scopes,p(e).reviews),before)
    t.eq("outcome source and no K",(p(e).attempts[-1].source,p(e).attempts[-1].positive_credit),("QA_UNSEEN",False))
    t.eq("preseal publish denied",e.approve_summary("A"),False)
    t.status("form seal",e.seal_form("LA","A","AUTHOR-X"),"recorded");t.eq("sealed X0 flag",p(e).flags[NODES[4]]["X0"],True)
    t.ok("publish after seal",e.approve_summary("A"));t.eq("outcome only",e.read("LP","A"),{"status":"released","scored":1,"confirmation":0,"practice":0,"routine":0,"outcome":1})

class RemediationTests(unittest.TestCase):pass

def build(name,fn,variant):
    def test(self):
        global MAX_LOGICAL
        t=Checks(name,variant);res={"case":name,"variant":variant,"status":"PASS","checks":t.checks,"scope":"generic D06 author examples only"}
        try:fn(t)
        except BaseException as exc:res["status"]="FAIL";res["failure"]=repr(exc);raise
        finally:
            for e in t.engines:MAX_LOGICAL=max(MAX_LOGICAL,e.max_logical_bytes)
            res["release_provenance"]=[dict(e.release.provenance) for e in t.engines if isinstance(e.release,ReviewerRelease)]
            RESULTS.append(res)
    return test
for n,fn in CASES:
    for v in VARIANTS:setattr(RemediationTests,"test_"+n.replace(".","_")+"_"+v,build(n,fn,v))
