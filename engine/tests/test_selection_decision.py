"""F08-26 author-created public decision regressions; no concealed data/oracle."""
import unittest
from copy import deepcopy
from .harness import setup, serve, counts
from .test_gold import Checks
from ilp_core.spec import NODES

RESULTS=[]
MAX_LOGICAL=0
VARIANTS=('S0','R1','R2')
CASES=[]
def case(name):
    def register(fn): CASES.append((name,fn));return fn
    return register

def make(t,active=(),seed='ADD',**kw):
    e=setup('D06-F08-26/'+t.name,t.variant,active,seed,**kw);t.engines.append(e);return e

def snapshot(e):
    return deepcopy((e.profiles,e.grants,e.now,e.available,e.max_logical_bytes,e.variant,tuple(e.release.active),tuple(e.release.catalog)))

def check(t,e,label,node,role,candidates,reason,selected=None,*,actor='LA',profile='A',tags=None,legacy=True):
    before=snapshot(e);c=counts(e)
    out=e.selection_decision(actor,profile,node,role,candidates,tags)
    t.eq(label,out,{'selected':selected,'reason':reason});t.no_private(out)
    t.eq(label+' entire state unchanged',snapshot(e)==before,True)
    t.eq(label+' record counts unchanged',counts(e),c)
    if legacy:
        t.eq(label+' legacy parity',e.select(profile,node,role,candidates,tags),selected)
        t.eq(label+' legacy read-only',snapshot(e)==before,True)

@case('F08-26.exhausted_and_empty')
def exhausted(t):
    e=make(t,('B01',),history=('B06',));e._seed_exposure('A','QA-B06')
    t.eq('gate already satisfied',e.eligible('A',NODES[3]),True)
    check(t,e,'B08-type exposed K',NODES[3],'K',['QA-B01'],'insufficient_clean_evidence')
    check(t,e,'explicit empty candidate list',NODES[3],'K',[],'insufficient_clean_evidence')
    check(t,e,'history-only L not fallback',NODES[3],'K',['QA-B06','QA-B01'],'insufficient_clean_evidence')
    check(t,e,'unknown candidate no fallback',NODES[3],'K',['not-active'],'insufficient_clean_evidence')
    # Confirm read-only implementation cannot use serve() to obtain a reason.
    def forbidden(*args,**kwargs): raise AssertionError('selector called serve')
    e.serve=forbidden
    check(t,e,'decision independent of serve',NODES[3],'K',['QA-B01'],'insufficient_clean_evidence')
    e2=make(t,())
    check(t,e2,'empty release',NODES[3],'K',[],'insufficient_clean_evidence')

@case('F08-26.clean_control_and_filter')
def controls(t):
    e=make(t,('B01','V01','B07L','C301'),history=('B06',))
    check(t,e,'clean control',NODES[3],'K',['QA-B01'],'selected','QA-B01')
    check(t,e,'stable sort and dedup',NODES[3],'K',['QA-V01','QA-B01','QA-B01'],'selected','QA-B01')
    check(t,e,'non-K rows never substituted',NODES[3],'K',['QA-C301','QA-B07L'],'insufficient_clean_evidence')
    check(t,e,'explicit practice selection',NODES[3],'L',['QA-B07L'],'selected','QA-B07L')
    e._seed_exposure('A','QA-B06')
    check(t,e,'first exposed second clean',NODES[3],'K',['QA-B01','QA-V01'],'selected','QA-V01')
    e.quarantine('A','QA-V01','1.0')
    check(t,e,'exposed plus quarantined',NODES[3],'K',['QA-B01','QA-V01','QA-B07L','QA-C301'],'insufficient_clean_evidence')
    e2=make(t,('K94','D01'),'NONE')
    check(t,e2,'missing line prerequisite',NODES[1],'K',['QA-K94'],'missing_prerequisite')
    check(t,e2,'direct concept gate exception',NODES[1],'K',['QA-K94','QA-D01'],'selected','QA-D01',tags=['ADD_CONCEPT'])
    check(t,e2,'scope filters exact tags',NODES[1],'K',['QA-D01'],'insufficient_clean_evidence',tags=['ADD_LINE'])

@case('F08-26.other_unavailable')
def other(t):
    e=make(t,('B01','C71','C72','R01'),history=('B06','R01'))
    check(t,e,'empty practice list',NODES[3],'L',[],'no_matching_candidates')
    check(t,e,'routine not familiar',NODES[3],'R',['QA-R01'],'no_eligible_candidates')
    e._seed_form('A','f','C7',('QA-C71','QA-C72'),NODES[3],'2027-01-01T00:00Z','episode')
    t.status('assign outcome',serve(e,'C71',form='f'),'ready')
    check(t,e,'active form guard',NODES[3],'K',['QA-B01'],'assessment_in_progress')
    e.available=False
    check(t,e,'service unavailable',NODES[3],'K',['QA-B01'],'unavailable',legacy=False)

@case('F08-26.authorization_and_validation')
def auth(t):
    e=make(t,('B01',))
    for actor,profile in (('LB','A'),('LA','B'),('LP','A'),('P2','A'),('LR','A'),('anonymous','A'),([], 'A'),('LA',{})):
        check(t,e,'denied '+repr((actor,profile)),None,False,None,'denied',actor=actor,profile=profile,legacy=False)
    check(t,e,'invalid node',None,'K',[],'invalid_node',legacy=False)
    for role,candidates,tags in ((False,[],None),('bad',[],None),('K',None,None),('K','QA-B01',None),('K',[False],None),('K',[''],None),('K',['x'*129],None),('K',['QA-B01']*4097,None),('K',['QA-B01'],['ADD_LINE']),('K',['QA-B01'],[True]),('K',['QA-B01'],'ADD_RESULT')):
        check(t,e,'invalid typed query '+repr((role,type(candidates),tags)),NODES[3],role,candidates,'invalid_command',tags=tags,legacy=False)
    e.revoke('LA')
    check(t,e,'revoked valid query',NODES[3],'K',['QA-B01'],'denied',legacy=False)

class SelectionDecisionTests(unittest.TestCase):pass

def build(name,fn,variant):
    def test(self):
        global MAX_LOGICAL
        t=Checks(name,variant);r={'case':name,'variant':variant,'status':'PASS','checks':t.checks,'scope':'generic public author-side F08-26 only'}
        try:fn(t)
        except BaseException as exc:r['status']='FAIL';r['failure']=repr(exc);raise
        finally:
            for e in t.engines: MAX_LOGICAL=max(MAX_LOGICAL,e.max_logical_bytes)
            RESULTS.append(r)
    return test
for name,fn in CASES:
    for v in VARIANTS:setattr(SelectionDecisionTests,'test_'+name.replace('.','_').replace('-','_')+'_'+v,build(name,fn,v))
