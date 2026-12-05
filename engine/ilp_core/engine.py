"""Single-process synthetic core. Trusted logical envelope, not actual authentication."""
from dataclasses import dataclass, field
from copy import deepcopy
from datetime import timedelta
import hashlib, json
from .spec import *
from .math_rules import score
from .state import *
from .projection import activity_view, receipt_view

AUTHORITY=frozenset(("mode","eligibility","independent_eligible","positive_credit",
                     "assistance","hints","fresh","freshness","policy","policy_version"))
PURPOSE={"L":"learning","K":"confirmation","R":"routine_review",
         "C7":"delay","C30":"delay","X0":"transfer","X30":"transfer"}
CAP=100*1024**2

@dataclass(frozen=True)
class Grant:
    actor:str
    household:str
    role:str
    profiles:tuple
    expires:datetime
    revoked:bool=False

@dataclass(frozen=True)
class Command:
    actor:str
    profile:str
    operation:str
    request_key:str
    activity:str
    attempt:str
    revision:int
    session:str
    item_version:str
    key_version:str
    release:str
    policy_version:str
    body:dict=field(default_factory=dict)

def _status(x): return {"status":x}

def _digest(cmd):
    # Typed JSON distinguishes booleans/strings/integers; revision is part of original payload.
    x={k:getattr(cmd,k) for k in ("actor","profile","operation","activity","attempt",
        "revision","session","item_version","key_version","release","policy_version","body")}
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,
                                     allow_nan=False).encode()).hexdigest()

class Engine:
    """All mutating methods operate on a detached snapshot and commit once.

    QA setup methods are private test-harness APIs, not learner endpoints.
    The caller supplies a trusted actor and clock; no authentication or concurrency claim.
    """
    def __init__(self,release,variant,now="2027-01-02T12:00Z",expiry="2027-01-31T00:00Z"):
        if variant not in ("S0","R1","R2"): raise ValueError("variant")
        from .reviewer import ReviewerRelease
        from .reviewer_v2 import ReviewerCaseRelease
        if type(release) not in (Release,ReviewerRelease,ReviewerCaseRelease): raise ValueError("release_type")
        self.release=release;self.variant=variant;self.now=utc(now)
        self.profiles={n:Profile() for n in ("A","B","C")}
        exp=utc(expiry)
        self.grants={
            "LA":Grant("LA","H1","learner",("A",),exp),
            "LB":Grant("LB","H1","learner",("B",),exp),
            "LP":Grant("LP","H1","parent",("A","B"),exp),
            "P2":Grant("P2","H2","parent",("C",),exp),
            "LR":Grant("LR","H1","learner",("A",),exp,True)}
        self.available=True
        self.max_logical_bytes=0

    def clock(self,at): self.now=utc(at) # injected only; no host wall time used
    def _auth(self,actor,profile,learning=False):
        if type(actor) is not str or type(profile) is not str: return False
        g=self.grants.get(actor)
        return bool(g and not g.revoked and self.now<g.expires and profile in g.profiles
                    and (not learning or g.role=="learner"))
    def revoke(self,actor):
        from dataclasses import replace
        self.grants[actor]=replace(self.grants[actor],revoked=True)
    def _commit(self,profile,p):
        # Bounded logical state representation, not a claim of process RSS/storage quota.
        size=sum(len(repr(p if k==profile else v).encode()) for k,v in self.profiles.items())
        if size>CAP: raise RuntimeError("STOP: logical resource cap")
        self.max_logical_bytes=max(self.max_logical_bytes,size)
        self.profiles[profile]=p
    def _item(self,id_): return self.release.catalog[id_]
    def _active(self,p,id_):
        if id_ not in self.release.active: return None
        it=self._item(id_)
        return None if (id_,it.version) in p.quarantine else it
    def _is_allowed(self,p,it):
        if it.role=="K": return item_gate(p,it) and fresh(p,it)
        if it.role in OUTCOMES: return fresh(p,it)
        # A past K/outcome family is not a practice asset. Routine recall may
        # intentionally revisit familiar K/learning families, but not outcome families.
        prior_roles={self._item(e.item).role for e in p.exposures
                     if e.family==it.family and e.item in self.release.catalog}
        if it.role=="L":
            return not prior_roles.intersection({"K",*OUTCOMES})
        if it.role=="R":
            return bool(prior_roles) and not prior_roles.intersection(OUTCOMES)
        return False

    def serve(self,actor,profile,item_id,activity_id,session,*,form=None,early=False):
        if not self._auth(actor,profile,True): return _status("denied")
        if not self.available: return _status("unavailable")
        p=deepcopy(self.profiles[profile]);it=self._active(p,item_id)
        if not it: return _status("unavailable")
        if not all(type(x) is str and 0<len(x)<=128 for x in (activity_id,session)): return _status("invalid_command")
        if activity_id in p.activities: return _status("conflict")
        # One active independent check: switching to instruction requires its
        # explicit abandonment, not a parallel serve.
        if any(a.role=="K" and not a.closed for a in p.activities.values()):
            return _status("unavailable")
        if any(f.assigned and not f.sealed and f.id!=form for f in p.forms.values()):
            return _status("unavailable")
        if not self._is_allowed(p,it):
            return _status("insufficient_clean_evidence" if it.role=="K" else "unavailable")
        if it.role in OUTCOMES:
            f=p.forms.get(form)
            if not f or f.sealed or f.role!=it.role or f.node!=it.node or item_id not in f.expected or item_id in f.assigned:
                return _status("denied")
        elif form is not None: return _status("invalid_command")
        token=None
        if it.role=="R":
            if sum(a.role=="R" and a.session==session for a in p.activities.values())>=3:
                return _status("unavailable")
            r=p.reviews.get(it.node)
            if not r or r.paused or r.due is None or (r.due>self.now and not early): return _status("unavailable")
            if not any(e.family==it.family for e in p.exposures): return _status("unavailable")
            token=r.due
            if any(a.role=="R" and a.due_token==token and self._item(a.item).node==it.node
                   and not a.closed for a in p.activities.values()):
                return _status("conflict")
        a=Activity(activity_id,it.id,it.version,it.key_version,actor,profile,session,self.now,
                   it.role,self.release.id,POLICY,due_token=token,form=form,source=it.namespace)
        p.activities[a.id]=a
        p.exposures.append(Exposure(it.id,it.family,a.id,a.attempt_id,self.now,"serve",source=a.source))
        if form: p.forms[form].assigned[it.id]=a.id
        p.traces.append({"event":"serve","activity":a.id,"at":self.now,"source":a.source})
        self._commit(profile,p)
        return activity_view(it,a)

    def command(self,actor,profile,activity,key,body=None,op="submit",rev=None):
        """Trusted harness helper. A captured command preserves original rev/digest for retry."""
        a=self.profiles[profile].activities[activity]
        return Command(actor,profile,op,key,activity,a.attempt_id,a.revision if rev is None else rev,
                       a.session,a.item_version,a.key_version,a.release,a.policy,{} if body is None else deepcopy(body))

    def _integrity(self,p,a,it):
        if not a.history_complete or "HU" in a.assistance: return "unknown"
        if it.role in ("K",*OUTCOMES) and not any(e.kind=="serve" and e.activity==a.id and e.attempt==a.attempt_id for e in p.exposures):
            return "unknown"
        if any(h in ("H1","H2","H3") for h in a.assistance): return "compromised"
        if it.role in ("K",*OUTCOMES):
            if not fresh(p,it,a): return "compromised"
        return "clean"

    def _attempt(self,p,a,it,body,result,*,unsuccessful=False):
        integrity=self._integrity(p,a,it)
        eligible="no";reason="purpose_not_confirmation";credit=False
        if result.status=="invalid": reason="invalid_response"
        elif it.role in ("K",*OUTCOMES):
            if integrity=="unknown": eligible="unknown";reason="history_unknown"
            elif integrity!="clean": reason="assistance_or_exposure"
            elif it.role=="K" and not item_gate(p,it): reason="missing_prerequisite"
            else:
                eligible="yes";reason="clean_confirmation" if it.role=="K" else "clean_outcome"
                credit=it.role=="K" and result.status=="correct"
        elif it.role=="R": reason="routine_familiar"
        attempt=Attempt(a.attempt_id,a.id,it.id,it.version,it.key_version,it.role,a.session,self.now,
                        deepcopy(body),result.status,eligible,reason,credit,integrity,PURPOSE[it.role],
                        result.components,result.failed_tags,result.violations,tuple(a.assistance),
                        a.source,a.policy,a.release,self.variant)
        p.attempts.append(attempt)
        return attempt

    def execute(self,cmd,*,fault=None):
        """Fault parameter is harness-only; not part of response schema or public authority."""
        if not isinstance(cmd,Command): return _status("invalid_command")
        if not self._auth(cmd.actor,cmd.profile,True): return _status("denied")
        if not self.available: return _status("unavailable")
        if type(cmd.body) is not dict or type(cmd.request_key) is not str or not 0<len(cmd.request_key)<=128:
            return _status("invalid_command")
        if cmd.operation not in ("submit","help","hint","reveal","unsuccessful","access"):
            return _status("unavailable")
        try: digest=_digest(cmd)
        except (TypeError,ValueError,OverflowError,RecursionError): return _status("invalid_command")
        p0=self.profiles[cmd.profile]
        scope=(cmd.actor,cmd.profile,cmd.operation,cmd.request_key)
        # Current grant already verified. Existing key replay before current revision/closed checks.
        if scope in p0.receipts:
            saved_digest,receipt=p0.receipts[scope]
            return deepcopy(receipt) if saved_digest==digest else _status("conflict")
        if AUTHORITY.intersection(cmd.body): return _status("invalid_authority_fields")
        a0=p0.activities.get(cmd.activity)
        if not a0 or a0.actor!=cmd.actor or a0.profile!=cmd.profile: return _status("denied")
        if (type(cmd.revision) is not int or cmd.revision!=a0.revision or cmd.attempt!=a0.attempt_id
            or cmd.session!=a0.session or cmd.item_version!=a0.item_version or cmd.key_version!=a0.key_version
            or cmd.release!=a0.release or cmd.policy_version!=a0.policy):
            return _status("conflict")
        if a0.closed and cmd.operation!="reveal":
            return _status("conflict" if cmd.operation in ("submit","unsuccessful") else "denied_closed")
        if any(a.role=="K" and not a.closed and a.id!=a0.id for a in p0.activities.values()):
            return _status("unavailable")
        if any(f.assigned and not f.sealed and f.id!=a0.form for f in p0.forms.values()):
            return _status("unavailable")
        it=self._active(p0,a0.item)
        if not it: return _status("unavailable")
        if cmd.operation=="submit" and not set(cmd.body)<=set(it.components): return _status("invalid_command")
        if cmd.operation in ("help","reveal","unsuccessful") and cmd.body: return _status("invalid_command")
        if cmd.operation=="hint" and set(cmd.body)!={"asset"}: return _status("invalid_command")
        if cmd.operation=="access" and set(cmd.body)!={"kind"}: return _status("invalid_command")
        p=deepcopy(p0);a=p.activities[cmd.activity]
        status="recorded";private_score=None;descriptor=None
        if cmd.operation=="submit":
            # Routine due instance must still represent the same schedule event.
            if it.role=="R":
                r=p.reviews.get(it.node)
                if not r or r.paused or r.due!=a.due_token: return _status("conflict")
            if it.role in OUTCOMES and (a.form not in p.forms or p.forms[a.form].sealed):
                return _status("denied_closed")
            result=score(it,cmd.body)
            att=self._attempt(p,a,it,cmd.body,result)
            private_score=result.status
            if result.status=="invalid":
                status="format"
                if it.role in ("K",*OUTCOMES): a.closed=True
                else: a.ordinal+=1
            else:
                if it.role=="K":
                    if att.eligibility=="yes":
                        positive=att.positive_credit
                        apply_evidence(p,Evidence(it.node,it.tags if positive else result.failed_tags,it.family,
                                a.session,self.now,positive,a.source,it.id,it.version,att.id),self.variant)
                    a.closed=True
                elif it.role in OUTCOMES:
                    a.closed=True
                elif it.role=="R":
                    clean=att.integrity=="clean"
                    applied=apply_review(p,it.node,a.due_token,self.now,self.variant,
                                         result.status=="correct",not clean)
                    if clean and result.status in ("incorrect","partial"):
                        apply_evidence(p,Evidence(it.node,result.failed_tags,it.family,a.session,self.now,
                                  False,a.source,it.id,it.version,att.id,"routine_review"),self.variant)
                    a.recalled=True;a.closed=True
                else:
                    a.recalled=True;a.ordinal+=1
            if it.role in OUTCOMES: p.forms[a.form].responses[it.id]=att.id
            a.revision+=1
        elif cmd.operation=="help":
            if it.role not in ("K",*OUTCOMES): return _status("unavailable")
            from .math_rules import Score
            att=self._attempt(p,a,it,{},Score("omitted"))
            att.eligibility="no";att.reason="abandoned";att.positive_credit=False
            if it.role in OUTCOMES: p.forms[a.form].responses[it.id]=att.id
            a.closed=True;a.revision+=1;status="abandoned"
        elif cmd.operation=="unsuccessful":
            if it.role!="R": return _status("denied")
            r=p.reviews.get(it.node)
            if not r or r.paused or r.due!=a.due_token: return _status("conflict")
            from .math_rules import Score
            self._attempt(p,a,it,{},Score("omitted"),unsuccessful=True)
            apply_review(p,it.node,a.due_token,self.now,self.variant,False,False,True)
            a.recalled=True;a.closed=True;a.revision+=1
        elif cmd.operation=="reveal":
            if it.role!="R" or not a.recalled or a.reveal_delivered or "SOLUTION" not in it.assets:
                return _status("denied")
            a.assistance.append("H3");a.reveal_delivered=True;a.revision+=1
            p.exposures.append(Exposure(it.id,it.family,a.id,a.attempt_id,self.now,"reveal","H3","SOLUTION",source=a.source))
            descriptor="SOLUTION"
        elif cmd.operation=="hint":
            asset=cmd.body["asset"]
            if it.role!="L" or type(asset) is not str or asset not in it.assets: return _status("denied")
            if asset=="SOLUTION" and not a.recalled: return _status("denied")
            kind={"NEUTRAL":"H0","GENERIC":"H1","DIRECTION":"H1","STEP":"H2","SOLUTION":"H3"}[asset]
            a.assistance.append(kind);a.revision+=1
            p.exposures.append(Exposure(it.id,None if kind=="H0" else it.family,a.id,a.attempt_id,self.now,"hint",kind,asset,source=a.source))
            descriptor=asset
        elif cmd.operation=="access":
            if cmd.body["kind"] not in ("keyboard","resize"): return _status("denied")
            a.assistance.append("HN");a.revision+=1
            p.exposures.append(Exposure(it.id,None,a.id,a.attempt_id,self.now,"access","HN",source=a.source))
        rid="receipt:"+str(len(p.receipts)+1)
        receipt=receipt_view(it,a,rid,status,private_score)
        if descriptor: receipt["authorized_descriptor"]=descriptor
        p.receipts[scope]=(digest,deepcopy(receipt))
        p.traces.append({"event":cmd.operation,"activity":a.id,"receipt":rid,"at":self.now})
        if fault=="before_commit": return _status("unavailable")
        self._commit(cmd.profile,p)
        if fault=="after_commit": return _status("unavailable")
        return receipt

    def resume(self,cmd):
        # Authorization precedes command validation and all activity lookups.
        # The legacy captured submit command is accepted read-only (B34.c).
        if not isinstance(cmd,Command): return _status("invalid_command")
        if not self._auth(cmd.actor,cmd.profile,True): return _status("denied")
        if not self.available: return _status("unavailable")
        if type(cmd.body) is not dict or not all(type(k) is str for k in cmd.body):
            return _status("invalid_command")
        if AUTHORITY.intersection(cmd.body): return _status("invalid_authority_fields")
        if (type(cmd.revision) is not int or cmd.revision<0
            or not all(type(x) is str and 0<len(x)<=256 for x in
                (cmd.activity,cmd.attempt,cmd.session,cmd.item_version,cmd.key_version,
                 cmd.release,cmd.policy_version,cmd.operation))
            or type(cmd.request_key) is not str or not 0<len(cmd.request_key)<=128
            or cmd.operation not in ("resume","submit")
            or (cmd.operation=="resume" and cmd.body)):
            return _status("invalid_command")
        p=self.profiles[cmd.profile];a=p.activities.get(cmd.activity)
        if not a or a.actor!=cmd.actor or a.profile!=cmd.profile: return _status("denied")
        if (a.closed or a.revision!=cmd.revision or a.attempt_id!=cmd.attempt or a.session!=cmd.session
            or a.item_version!=cmd.item_version or a.key_version!=cmd.key_version or a.release!=cmd.release
            or a.policy!=cmd.policy_version): return _status("conflict")
        if any(x.role=="K" and not x.closed and x.id!=a.id for x in p.activities.values()):
            return _status("unavailable")
        if any(f.assigned and not f.sealed and f.id!=a.form for f in p.forms.values()):
            return _status("unavailable")
        it=self._active(p,a.item)
        if not it: return _status("unavailable")
        if not set(cmd.body)<=set(it.components): return _status("invalid_command")
        for k,v in cmd.body.items():
            if k=="scalar" and (type(v) is not str or len(v)>64): return _status("invalid_command")
            if k=="relation" and (type(v) is not str or v not in ("join","remove")): return _status("invalid_command")
            if k=="path" and (type(v) is not list or not 1<=len(v)<=21 or any(type(n) is not int or not 0<=n<=20 for n in v)):
                return _status("invalid_command")
        if it.role in ("K",*OUTCOMES) and self._integrity(p,a,it)!="clean": return _status("unavailable")
        return activity_view(it,a)

    def read(self,actor,profile,operation="summary"):
        if not self._auth(actor,profile): return _status("denied")
        if not self.available: return _status("unavailable")
        if operation=="summary": return deepcopy(self.profiles[profile].published)
        if operation in ("export","delete","restore") and self.grants[actor].role=="parent":
            return _status("unavailable")
        return _status("denied")

    def approve_summary(self,profile):
        """Internal explicit aggregate release; not an endpoint or implicit form seal."""
        p=deepcopy(self.profiles[profile])
        if any(a.role in ("K",*OUTCOMES) and not a.closed for a in p.activities.values()) or any(not f.sealed for f in p.forms.values()):
            return False
        namespaces=getattr(self.release,"active_namespaces",frozenset((self.release.namespace,)))
        records=[a for a in p.attempts if a.source in namespaces and a.score_status in ("correct","incorrect","partial")]
        p.published={"status":"released","scored":len(records),"confirmation":sum(a.positive_credit and (a.item,a.item_version) not in p.quarantine for a in records),
                     "practice":sum(a.role=="L" for a in records),"routine":sum(a.role=="R" for a in records),
                     "outcome":sum(a.role in OUTCOMES for a in records)}
        self._commit(profile,p);return True

    def eligible(self,profile,node):
        if node not in NODES: return False
        return gate(self.profiles[profile],node)

    def _selection(self,p,node,role,candidates,tags=None):
        """Shared private candidate filter; decision only, never deliver or mutate."""
        if any(f.assigned and not f.sealed for f in p.forms.values()):
            return None,"assessment_in_progress"
        matched=False
        gate_eligible=False
        for id_ in sorted(set(candidates)):
            it=self._active(p,id_)
            if not (it and it.node==node and it.role==role and (tags is None or set(tags)<=set(it.tags))):
                continue
            matched=True
            if self._is_allowed(p,it):
                return id_,"selected"
            if role=="K" and item_gate(p,it):
                gate_eligible=True
        if role=="K":
            # Only report a prerequisite block if matching active rows exist
            # and every one is gated. Otherwise the clean K pool is exhausted
            # (including an explicitly empty or no-matching candidate list).
            return None,"missing_prerequisite" if matched and not gate_eligible else "insufficient_clean_evidence"
        return None,"no_eligible_candidates" if matched else "no_matching_candidates"

    def select(self,profile,node,role,candidates,tags=None):
        """Legacy trusted private selector; ID/None API and filtering retained."""
        return self._selection(self.profiles[profile],node,role,candidates,tags)[0]

    def selection_decision(self,actor,profile,node,role,candidates,tags=None):
        """Trusted offline oracle/selector decision, NOT a learner-facing payload.

        Authorize before inspecting query or state. Only a selected ID and a
        coarse reason are returned; never serialize this private decision to a
        public assessment view. No serve, exposure, receipt, fallback or write.
        The legacy select() helper remains private and backward compatible.
        """
        def decision(reason,selected=None):
            return {"selected":selected,"reason":reason}
        if not self._auth(actor,profile,True): return decision("denied")
        if not self.available: return decision("unavailable")
        if type(node) is not str or node not in NODES: return decision("invalid_node")
        if (type(role) is not str or role not in ROLE_MODE
            or type(candidates) not in (list,tuple) or len(candidates)>4096
            or not all(type(x) is str and 0<len(x)<=128 for x in candidates)
            or (tags is not None and (type(tags) not in (list,tuple) or len(tags)>len(TAGS[node])
                or not all(type(x) is str and x in TAGS[node] for x in tags)))):
            return decision("invalid_command")
        selected,reason=self._selection(self.profiles[profile],node,role,candidates,tags)
        return decision(reason,selected)

    def queue(self,profile,session="S1"):
        p=self.profiles[profile]
        served=[a for a in p.activities.values() if a.role=="R" and a.session==session]
        remaining=max(0,3-len(served))
        active={self._item(a.item).node for a in served if not a.closed}
        return tuple(n for _,n in sorted((r.due,n) for n,r in p.reviews.items()
                     if r.due is not None and r.due<=self.now and not r.paused and n not in active)[:remaining])

    def optional_model(self,actor,profile,operation):
        if not self._auth(actor,profile,True): return _status("denied")
        # No adapter is installed or invoked in C; no unapproved asset fallback.
        return _status("unavailable")

    def route(self,profile,node,*,cursor=None,result=None,requested=None):
        """Private route intent; caller then uses explicitly allowed selector candidate list."""
        p=self.profiles[profile]
        if requested is not None and not self.eligible(profile,requested):
            if requested not in NODES: return ("invalid_node",None)
            pred={NODES[1]:NODES[0],NODES[2]:NODES[0],NODES[3]:NODES[1],NODES[4]:NODES[2]}[requested]
            if self.variant=="S0": return ("fixed_safe",pred)
            return ("missing_prerequisite" if self.variant=="R2" else "coarse_retry",pred)
        if result is not None and result.status in ("incorrect","partial"):
            if self.variant=="S0": return ("generic_retry",node)
            if self.variant=="R1":
                return ("neutral_probe" if "UNKNOWN_ERROR" in result.violations else "coarse_retry",node)
            primary=result.violations[0] if result.violations else "UNKNOWN_ERROR"
            if primary in ("START_MISMATCH","STEP_SIZE"): return ("constraint_targeted",NODES[0])
            if primary in ("ADD_DIRECTION","STEP_COUNT","SUB_DIRECTION"):
                return ("constraint_targeted",NODES[2] if node in (NODES[2],NODES[4]) else NODES[1])
            if primary=="WRONG_OPERATION_CONTEXT": return ("concept_probe",node)
            return ("neutral_probe",node)
        if self.variant=="S0":
            n=cursor or node
            if p.scopes[full(n)].status=="independent_provisional":
                i=NODES.index(n)
                if i+1<len(NODES) and gate(p,NODES[i+1]): n=NODES[i+1]
            return ("fixed_safe",n)
        if requested and gate(p,requested): return ("eligible_next",requested)
        if p.scopes[full(node)].status=="independent_provisional":
            for a,b in EDGES:
                if a==node and gate(p,b): return ("eligible_next",b)
        return ("current_scope",node)

    def _seed_correct(self,profile,item_id,session,at,ordinal):
        """Replay exact history-only QA reference event, never a delivered learner item."""
        it=self.release.historical_item(item_id);p=deepcopy(self.profiles[profile]);t=utc(at)
        aid=f"seed:{ordinal}:{item_id}";body={k:str(v) if k=="scalar" else list(v) if k=="path" else v for k,v in it.key.items()}
        a=Activity(aid,it.id,it.version,it.key_version,"LA",profile,session,t,it.role,self.release.id,POLICY,source="QA_SEEDED")
        p.exposures.append(Exposure(it.id,it.family,aid,a.attempt_id,t,"serve",source="QA_SEEDED"))
        result=score(it,body)
        if result.status!="correct" or it.role!="K" or not fresh(p,it,a) or not item_gate(p,it): raise ValueError("invalid_seed")
        p.attempts.append(Attempt(a.attempt_id,aid,it.id,it.version,it.key_version,it.role,session,t,body,
                     "correct","yes","seed_reference",True,"clean","confirmation",result.components,(),(),(),"QA_SEEDED",
                     POLICY,self.release.id,self.variant))
        apply_evidence(p,Evidence(it.node,it.tags,it.family,session,t,True,"QA_SEEDED",it.id,it.version,a.attempt_id),self.variant)
        self._commit(profile,p)

    def _seed_exposure(self,profile,item_id,at="2026-12-31T08:00Z"):
        it=self.release.historical_item(item_id);p=deepcopy(self.profiles[profile])
        p.exposures.append(Exposure(it.id,it.family,"seed-exposure:"+it.id,"seed-exposure:"+it.id+":A1",utc(at),"serve",source="QA_SEEDED"))
        p.exposures.sort(key=lambda e:e.at)
        self._commit(profile,p)

    def _seed_legacy(self,profile,item_id,activity_id,session="S1",assistance=(),complete=True):
        """Only deliberate negative test injection; not an ordinary release/serve bypass."""
        p=deepcopy(self.profiles[profile]);it=self._active(p,item_id)
        if not it: raise ValueError("legacy_not_active")
        a=Activity(activity_id,it.id,it.version,it.key_version,"LA",profile,session,self.now,it.role,
                   self.release.id,POLICY,assistance=list(assistance),history_complete=complete,source=it.namespace)
        p.activities[a.id]=a
        if complete: p.exposures.append(Exposure(it.id,it.family,a.id,a.attempt_id,self.now,"serve",source="QA_SEEDED"))
        for kind in assistance:
            p.exposures.append(Exposure(it.id,it.family,a.id,a.attempt_id,self.now,"legacy_assistance",kind,source="QA_SEEDED"))
        self._commit(profile,p)

    def _inject_assistance(self,profile,activity,kind):
        p=deepcopy(self.profiles[profile]);a=p.activities[activity];it=self._item(a.item)
        a.assistance.append(kind);a.revision+=1
        p.exposures.append(Exposure(it.id,it.family,a.id,a.attempt_id,self.now,"legacy_assistance",kind,source="QA_SEEDED"))
        self._commit(profile,p)

    def _seed_review(self,profile,anchor,stage,due,*,item_id="QA-R01"):
        it=self.release.historical_item(item_id)
        if it.role!="R": raise ValueError("review_seed_role")
        p=deepcopy(self.profiles[profile]);set_seeded_milestone(p,it.node,utc(anchor),stage,utc(due))
        if self.variant=="S0":
            p.reviews[it.node].completed.update(plus_days(utc(anchor),d) for d in STATIC if d<stage)
        elif stage>1:
            # Exact frozen REV seed: previous completion is due minus stage calendar days.
            p.reviews[it.node].last_completion=utc(due)-timedelta(days=stage)
        self._commit(profile,p);self._seed_exposure(profile,item_id,utc(anchor)+timedelta(hours=8))

    def _seed_form(self,profile,id_,role,expected,node,phase,episode):
        p=deepcopy(self.profiles[profile])
        if role not in OUTCOMES or len(expected)!=(2 if role in ("C7","C30") else 1) or len(set(expected))!=len(expected):
            raise ValueError("form_manifest")
        if any(self._item(x).role!=role or self._item(x).node!=node for x in expected): raise ValueError("form_role")
        p.forms[id_]=Form(id_,role,tuple(expected),node,utc(phase),episode)
        self._commit(profile,p)

    def seal_form(self,actor,profile,id_):
        """Trusted close of preassigned form; outcome evidence applied only here."""
        if not self._auth(actor,profile,True): return _status("denied")
        p=deepcopy(self.profiles[profile]);f=p.forms.get(id_)
        if not f or f.sealed: return _status("conflict")
        for aid in f.assigned.values():
            if not p.activities[aid].closed: return _status("unavailable")
        if p.episodes.get(f.node)!=f.episode: return _status("unavailable")
        f.omitted=tuple(x for x in f.expected if x not in f.responses)
        f.sealed=True;f.sealed_at=self.now
        research_flags(p,f,p.attempts,self.variant,self.now)
        p.traces.append({"event":"form_sealed","form":id_,"at":self.now,"omitted":f.omitted})
        self._commit(profile,p);return _status("recorded")

    def pause_review(self,profile,node):
        p=deepcopy(self.profiles[profile]);p.reviews[node].paused=True;self._commit(profile,p)

    def quarantine(self,profile,item_id,version):
        """Explicit synthetic correction/reprojection; originals retained, no substitute score."""
        p=deepcopy(self.profiles[profile])
        p.quarantine.add((item_id,version))
        historical={k:s.historical for k,s in p.scopes.items()}
        p.scopes={k:Scope() for k in SCOPES}
        for k,(status,count) in p.initial_manual.items():
            p.scopes[k].status=status;p.scopes[k].historical=count
        for event in p.evidence:
            if (event.item,event.version) not in p.quarantine:
                apply_evidence(p,event,self.variant,append=False,schedule=False)
        for k,count in historical.items(): p.scopes[k].historical=max(count,p.scopes[k].historical)
        p.traces.append({"event":"quarantine_reprojection","item":item_id,"version":version,"at":self.now})
        self._commit(profile,p)
