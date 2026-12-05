"""Generic D06 author-only admission tests; no independent fixture or oracle."""
from dataclasses import replace
from copy import deepcopy
import unittest,json
from ilp_core.spec import BINDINGS, NODES, sha, load_catalog, Release
from ilp_core.reviewer_v2 import (ReviewerCaseApproval, ReviewerCaseRelease,
    derive_representation, admit_case, new_case_engine)
from ilp_core.engine import Engine
from ilp_core.state import set_seeded_milestone, utc
from .test_remediation import row,raw_rows,expect_error
from .test_gold import Checks

RESULTS=[]; MAX_LOGICAL=0; CASES=[]; VARIANTS=('S0','R1','R2')
CAT=load_catalog()
def case(name):
    def dec(fn): CASES.append((name,fn));return fn
    return dec

def sample(id_='author.001',op='add',args=(2,2),**kw):
    x=row('V2',op,args,**kw);x['id']=id_;return x

def ref(id_):
    it=CAT[id_];return (id_,it.version,it.key_version)

def config(rows=(),active=(),history=(),quarantine=(),pa=(),ph=(),**kw):
    raw=raw_rows(rows);derived=derive_representation(raw)
    app=ReviewerCaseApproval('QA-M20-UNSEEN/D06-GENERIC-V2',sha(raw),sha(derived),BINDINGS['contract'],BINDINGS['gold'],
        'D06-author-only','MR02-C10-author-regression','author-only-inventory',tuple(active),tuple(history),tuple(quarantine),tuple(pa),tuple(ph),
        tuple((x['id'],x['id']) for x in sorted(rows,key=lambda r:r['id'])),(),())
    return raw,derived,replace(app,**kw)

def make(t,*args,**kw):
    e=new_case_engine(*config(*args,**kw),t.variant);t.engines.append(e);return e

def reject_row(t,row_,reason):
    expect_error(t,reason,lambda:derive_representation(raw_rows([row_])),reason)

def read_only(t,e,cmd,expected):
    before=deepcopy((e.profiles,e.grants,e.max_logical_bytes))
    t.eq('resume denial',e.resume(cmd),{'status':expected})
    t.eq('resume unchanged',(e.profiles,e.grants,e.max_logical_bytes),before)

@case('V2.01_identity_hash_membership')
def identity(t):
    a=sample();b=sample('author:second',args=(0,4));q=sample('author.quarantine',args=(0,6))
    raw,d,cfg=config([a,b,q],[a['id']],[b['id']],[q['id']]);rel=admit_case(raw,d,cfg)
    t.eq('identities preserved',tuple(rel.catalog),('author.001','author:second'))
    t.eq('explicit active',rel.active,(a['id'],));t.eq('history only',rel.history,frozenset((b['id'],)))
    t.eq('quarantine excluded',q['id'] in rel.catalog,False)
    t.eq('original digest',rel.provenance['original_sha256'],sha(raw));t.eq('derived digest',rel.provenance['derived_sha256'],sha(d))
    t.eq('identity mapping',rel.provenance['identifier_mapping'],cfg.identifier_mapping)
    t.eq('inventory',rel.provenance['inventory_ref'],cfg.inventory_ref)
    for field in ('original_sha256','derived_sha256','contract_sha256','gold_sha256'):
        expect_error(t,field,lambda f=field:admit_case(raw,d,replace(cfg,**{f:'0'*64})),{'original_sha256':'unapproved_original_hash','derived_sha256':'unapproved_derived_hash'}.get(field,'policy_binding'))
    altered=d.replace(b'author.001',b'author.002',1)
    expect_error(t,'approved wrong derived',lambda:admit_case(raw,altered,replace(cfg,derived_sha256=sha(altered))),'derived_representation_mismatch')
    expect_error(t,'identity substitution',lambda:admit_case(raw,d,replace(cfg,identifier_mapping=(('author.001','other'),))),'identifier_mapping')
    expect_error(t,'duplicate mapping',lambda:admit_case(raw,d,replace(cfg,identifier_mapping=cfg.identifier_mapping+cfg.identifier_mapping)),'identifier_mapping')
    expect_error(t,'unknown membership',lambda:admit_case(raw,d,replace(cfg,active=('missing',))),'release_membership_or_quarantine')
    expect_error(t,'quarantine active',lambda:admit_case(raw,d,replace(cfg,active=(q['id'],))),'release_membership_or_quarantine')
    expect_error(t,'duplicate active',lambda:admit_case(raw,d,replace(cfg,active=(a['id'],a['id']))),'approval_membership')
    expect_error(t,'missing inventory',lambda:admit_case(raw,d,replace(cfg,inventory_ref='')),'approval_metadata')
    e=Engine(rel,t.variant);t.engines.append(e)
    before=deepcopy(e.profiles)
    for id_ in (b['id'],q['id'],'QA-B01'):
        t.eq('inactive serve '+id_,e.serve('LA','A',id_,'i','s'),{'status':'unavailable'})
    t.eq('inactive state',e.profiles,before)
    t.eq('selector private exact',e.select('A',NODES[3],'L',[b['id'],a['id']]),a['id'])

@case('V2.02_typed_descriptors')
def descriptors(t):
    a=sample();a.update(stimulus={'kind':'expression','operands':[2,2],'operator':'+'},response_format='numeric_value',controls={'scalar':{'kind':'numeric_value'}})
    l=sample('author-path',args=(0,13),node=NODES[1],components=('scalar','path'),access='combined')
    l.update(stimulus={'kind':'expression','text':'0 + 13'},response_format={'scalar':'numeric_value','path':'ordered_ticks'},controls={'scalar':{'kind':'numeric_value'},'path':{'kind':'ordered_ticks','choices':list(range(21))}},path_input={'kind':'ordered_ticks','choices':list(range(21))},tick_choices=list(range(21)))
    c=sample('author.context',args=(1,2),node=NODES[1],components=('relation',),access='concept');c.update(stimulus={'kind':'context','template':'change','initial':1,'change':2},response_format={'relation':'choice'},controls={'relation':{'kind':'choice','choices':['join','remove']}})
    n=sample('author.tick','loc',(2,),access='tick');n.update(stimulus={'kind':'locate','target':2,'choices':list(range(21))},tick_choices=list(range(21)))
    e=make(t,[a,l,c,n],[x['id'] for x in (a,l,c,n)])
    for x,expected,body in ((a,{'kind':'expression','text':'2 + 2'},{'scalar':'4'}),(l,{'kind':'expression','text':'0 + 13'},{'scalar':'13','path':list(range(14))}),(c,{'kind':'context','text':'A group has 1 objects. 2 objects arrive.'},{'relation':'join'}),(n,{'kind':'locate','target':2,'choices':list(range(21))},{'scalar':'2'})):
        out=e.serve('LA','A',x['id'],'I:'+x['id'],'s');t.status('typed serve',out,'ready');t.eq('safe stimulus',out['stimulus'],expected);t.no_private(out)
        t.eq('controls match components',set(out['response']),set(x['components']))
        cmd=e.command('LA','A','I:'+x['id'],'K:'+x['id'],body);t.status('valid generic submit',e.execute(cmd),'recorded')
        t.eq('private score/source',(e.profiles['A'].attempts[-1].score_status,e.profiles['A'].attempts[-1].source),('correct','QA_UNSEEN'))
    for modified,reason in ((dict(a,stimulus={'kind':'expression','text':'2 + 2 = 4'}),'stimulus_construct_or_leak'),(dict(c,stimulus={'kind':'expression','text':'1 + 2'}),'stimulus_construct_or_leak'),(dict(c,stimulus={'kind':'context','text':'Choose join.'}),'stimulus_construct_or_leak'),(dict(a,controls={'scalar':{'kind':'numeric_value','answer':4}}),'response_controls'),(dict(a,response_format='digit_only'),'response_format'),(dict(l,path_input={'kind':'ordered_ticks','choices':[0,13]}),'path_input'),(dict(n,tick_choices=[2]),'tick_choices'),(dict(n,tick_choices=[False]+list(range(1,21))),'tick_choices')):
        reject_row(t,modified,reason)

@case('V2.03_public_references_seed_and_provenance')
def public_refs(t):
    a=sample('novel-no-prefix');rows=[a]
    hist=tuple(ref(id_) for id_ in ('QA-L01','QA-L02','QA-L03','QA-K91','QA-K92','QA-K93'))
    raw,d,cfg=config(rows,[a['id']],pa=(ref('QA-B01'),),ph=hist)
    e=new_case_engine(raw,d,cfg,t.variant);t.engines.append(e)
    t.eq('active public and novel',e.release.active,(a['id'],'QA-B01'))
    t.eq('public canonical version',e.release.catalog['QA-B01'],CAT['QA-B01'])
    for i,(id_,sess,at) in enumerate((('QA-L01','LS1','2026-12-29T08:00Z'),('QA-L02','LS1','2026-12-29T08:01Z'),('QA-L03','LS2','2026-12-30T08:00Z'),('QA-K91','S1','2027-01-01T08:00Z'),('QA-K92','S1','2027-01-01T08:01Z'),('QA-K93','S2','2027-01-02T08:00Z'))):
        e._seed_correct('A',id_,sess,at,i)
    t.eq('seed records provenance',{x.source for x in e.profiles['A'].attempts},{'QA_SEEDED'})
    t.eq('seed exposure provenance',{x.source for x in e.profiles['A'].exposures},{'QA_SEEDED'})
    t.eq('history not selectable',e.select('A',NODES[1],'K',['QA-K91']),None)
    t.eq('history not serveable',e.serve('LA','A','QA-K91','h','s'),{'status':'unavailable'})
    expect_error(t,'active not history',lambda:e._seed_exposure('A','QA-B01'),'not_history')
    for id_,val,source in ((a['id'],'4','QA_UNSEEN'),('QA-B01','13','QA_PUBLIC')):
        out=e.serve('LA','A',id_,'I:'+id_,'s');t.status('mixed live serve',out,'ready');t.no_private(out)
        t.status('mixed submit',e.execute(e.command('LA','A','I:'+id_,'K:'+id_,{'scalar':val})),'recorded')
        t.eq('mixed live source',e.profiles['A'].attempts[-1].source,source)
    t.ok('publish approved',e.approve_summary('A'))
    t.eq('mixed summary excludes six seeds',e.read('LP','A'),{'status':'released','scored':2,'confirmation':1,'practice':1,'routine':0,'outcome':0})
    for refs,reason in (((('QA-B06','1.0','1.0'),),'public_reference_version'),((('QA-B01','1.0','9.0'),),'public_reference_version'),((('not-in-catalog','1.0','1.0'),),'public_reference_version'),((ref('QA-B01'),ref('QA-B01')),'duplicate_public_reference'),(('QA-B01',),'public_reference_schema')):
        expect_error(t,reason,lambda refs=refs:admit_case(raw,d,replace(cfg,public_active=refs)),reason)
    expect_error(t,'canonical public family collision',lambda:admit_case(raw,d,replace(cfg,public_active=(ref('QA-B01'),ref('QA-A01')))),'active_family_collision')
    e2=make(t,pa=(ref('QA-B06'),));t.eq('versioned public B06',e2.release.active_item('QA-B06').version,'1.1')

@case('V2.04_empty_and_state_only')
def empty(t):
    raw,d,cfg=config();t.eq('empty original',raw,b'');t.eq('empty derived',d,b'')
    e=new_case_engine(raw,d,cfg,t.variant);t.engines.append(e)
    t.eq('empty catalog',dict(e.release.catalog),{});t.eq('empty active',e.release.active,())
    t.eq('empty selector',e.select('A',NODES[3],'L',list(CAT)),None)
    t.eq('no fallback public',e.serve('LA','A','QA-B06','i','s'),{'status':'unavailable'})
    t.eq('cross profile deny',e.read('LA','B'),{'status':'denied'})
    t.eq('empty queue',e.queue('A'),())
    set_seeded_milestone(e.profiles['A'],NODES[3],utc('2027-01-01T00:00Z'),1,utc('2027-01-02T00:00Z'))
    t.eq('state-only due queue',e.queue('A'),(NODES[3],))
    t.eq('empty release summary',e.approve_summary('A'),True);t.eq('no seeded metrics',e.read('LP','A')['scored'],0)
    expect_error(t,'unapproved empty digest',lambda:admit_case(raw,d,replace(cfg,original_sha256='0'*64)),'unapproved_original_hash')
    a=sample();e2=make(t,[a]);t.eq('nonempty original empty active/catalog',(e2.release.active,dict(e2.release.catalog)),((),{}))
    e3=make(t,ph=(ref('QA-L01'),));t.eq('history only active',e3.release.active,());e3._seed_correct('A','QA-L01','s','2027-01-01T08:00Z',1)
    t.eq('history only provenance',e3.profiles['A'].attempts[0].source,'QA_SEEDED')

@case('V2.05_fail_closed_catalog_and_collisions')
def invalid(t):
    a=sample();rid=a['id']
    for change,reason in (({'namespace':'LEARNER'},'namespace'),({'id':'QA-PUBLIC-forged'},'namespace'),({'id':'x'*129},'row_type'),({'key':{'scalar':5}},'scalar_key'),({'assets':['NEUTRAL','UNAPPROVED']},'assets'),({'role':'K','assets':['NEUTRAL','STEP']},'reserved_assets'),({'family':'fake'},'family'),({'args':[True,2]},'args'),({'oracle':'secret'},'row_schema')):
        reject_row(t,dict(a,**change),reason)
    for rows,reason in (([a,a],'cross_pool_or_duplicate_id'),([sample('QA-B01')],'cross_pool_or_duplicate_id'),([sample('public-family',args=(8,5))],'cross_pool_family'),([sample('candidate-family',args=(3,9))],'cross_pool_family')):
        raw,d,cfg=config(rows)
        expect_error(t,reason,lambda:admit_case(raw,d,cfg),reason)
    raw,d,cfg=config([a],[rid]);expect_error(t,'extra excluded family',lambda:admit_case(raw,d,replace(cfg,other_pool_families=(a['family'],))),'cross_pool_family')
    expect_error(t,'extra excluded ID',lambda:admit_case(raw,d,replace(cfg,other_pool_ids=(rid,))),'cross_pool_or_duplicate_id')
    b=sample('alias',args=(2,2));r2,d2,c2=config([a,b],[rid,b['id']])
    expect_error(t,'active family collision',lambda:admit_case(r2,d2,c2),'active_family_collision')
    expect_error(t,'history family collision',lambda:admit_case(r2,d2,replace(c2,active=(rid,),history=(b['id'],))),'unapproved_history_family_collision')
    e=Engine(admit_case(r2,d2,replace(c2,active=(rid,),history=(b['id'],),history_alias_pairs=((rid,b['id']),))),t.variant);t.engines.append(e)
    e._seed_exposure('A',b['id']);t.eq('history alias stays history',e.release.active,(rid,))
    t.eq('history alias not selectable',e.select('A',NODES[3],'L',[b['id']]),None)
    expect_error(t,'public release rejects novel',lambda:Release({rid:admit_case(raw,d,cfg).catalog[rid]},'forged',(rid,)),'unapproved_public_catalog')
    expect_error(t,'raw duplicate JSON keys',lambda:derive_representation(raw.replace(b'"id":',b'"id":"duplicate","id":',1)),'duplicate_json_key')

@case('V2.06_revision_and_authority_preserved')
def revisions(t):
    a=sample();e=make(t,[a],[a['id']]);t.status('serve',e.serve('LA','A',a['id'],'i','s'),'ready')
    c=e.command('LA','A','i','resume',{},op='resume')
    before=deepcopy(e.profiles);t.status('integer resume',e.resume(c),'ready');t.eq('read-only',e.profiles,before)
    for rev in (False,0.0,'0'):
        read_only(t,e,replace(c,revision=rev),'invalid_command')
        submit=e.command('LA','A','i','submit',{'scalar':'4'},rev=rev)
        t.eq('execute rejects noninteger',e.execute(submit),{'status':'conflict'});t.eq('no mutation',e.profiles,before)
    for key in ('mode','hints','eligibility','policy_version'):
        read_only(t,e,replace(c,body={key:False}),'invalid_authority_fields')
        submit=e.command('LA','A','i','submit',{'scalar':'4',key:False});t.eq('execute rejects authority',e.execute(submit),{'status':'invalid_authority_fields'});t.eq('no mutation',e.profiles,before)
    read_only(t,e,replace(c,actor='LB',revision=False,body={'mode':'practice'}),'denied')
    submit=e.command('LA','A','i','submit',{'scalar':'4'});out=e.execute(submit);t.status('valid submit',out,'recorded');t.no_private(out)
    after=deepcopy(e.profiles);t.eq('idempotent replay',e.execute(submit),out);t.eq('no duplicate',e.profiles,after)
    e.revoke('LA');t.eq('revoked receipt denied',e.execute(submit),{'status':'denied'});read_only(t,e,c,'denied')

class ReviewerV2Tests(unittest.TestCase):pass

def build(name,fn,variant):
    def test(self):
        global MAX_LOGICAL
        t=Checks(name,variant);res={'case':name,'variant':variant,'status':'PASS','checks':t.checks,'scope':'generic author only; no independent corpus'}
        try:fn(t)
        except BaseException as exc:res['status']='FAIL';res['failure']=repr(exc);raise
        finally:
            for e in t.engines: MAX_LOGICAL=max(MAX_LOGICAL,e.max_logical_bytes)
            res['release_provenance']=[dict(e.release.provenance) for e in t.engines if type(e.release) is ReviewerCaseRelease]
            RESULTS.append(res)
    return test
for name,fn in CASES:
    for v in VARIANTS:setattr(ReviewerV2Tests,'test_'+name.replace('.','_')+'_'+v,build(name,fn,v))
