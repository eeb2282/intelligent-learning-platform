"""Offline QA_UNSEEN admission. Trusted reviewer config, never a learner/API route.

The host supplies the expected independently frozen digest and membership, NOT
an oracle. Python host trust is not cryptographic identity/authentication.
"""
from dataclasses import dataclass, asdict
from types import MappingProxyType
import json, re
from .spec import (Item, BINDINGS, load_catalog, verify_frozen, validate_graph,
                   _validate_item_content, sha)

NAMESPACE = "QA_UNSEEN"
MAX_MANIFEST = 1024 * 1024  # conservative admission sublimit of the 100 MiB lane
_ID = re.compile(r"QA-[A-Za-z0-9][A-Za-z0-9._-]{0,119}\Z",re.ASCII)
_VERSION = re.compile(r"[0-9]+(?:\.[0-9]+){1,3}\Z",re.ASCII)
_FIELDS = frozenset("id node tags role op args key components family assets access namespace".split())
_OPTIONAL = frozenset(("version","key_version"))

def _require(condition,reason):
    if not condition: raise ValueError(reason)

def _strings(values):
    return type(values) is tuple and all(type(x) is str and 0<len(x)<=256 for x in values) and len(values)==len(set(values))

def _unique_object(pairs):
    result={}
    for k,v in pairs:
        _require(k not in result,"duplicate_json_key")
        result[k]=v
    return result

def _invalid_constant(_): raise ValueError("nonfinite_json")

@dataclass(frozen=True)
class ReviewerApproval:
    """Separate trusted operator record, not read from the fixture file.

    Additional excluded families/IDs cover other independently maintained pools.
    inventory_ref identifies the reviewer-checked cross-pool inventory; the
    host is responsible for its completeness, provenance and actual approval.
    History alias pairs authorize only explicit negative/history scenarios.
    """
    release_id:str
    manifest_sha256:str
    contract_sha256:str
    gold_sha256:str
    reviewer_id:str
    approval_ref:str
    inventory_ref:str
    active:tuple
    history:tuple
    quarantine:tuple
    other_pool_families:tuple
    other_pool_ids:tuple
    history_alias_pairs:tuple=()

# Existing D08 T08 TR v1.1, §3.3, 50 candidate rows (IDs/fingerprints only).
# Six known DEV/learner collisions are included; no learner items are loaded.
KNOWN_OTHER_FAMILIES = frozenset(('F0:11:11', 'F10:10:20', 'F2:3:5', 'F2:4:6', 'F2:6:8', 'F2:7:9', 'F2:9:11', 'F3:11:14', 'F3:3:6', 'F3:4:7', 'F3:5:8', 'F3:8:11', 'F3:9:12', 'F4:11:15', 'F4:12:16', 'F4:13:17', 'F4:14:18', 'F4:6:10', 'F4:7:11', 'F4:8:12', 'F4:9:13', 'F5:13:18', 'F5:6:11', 'F5:7:12', 'F5:8:13', 'F5:9:14', 'F6:6:12', 'F6:7:13', 'F6:8:14', 'F6:9:15', 'F7:11:18', 'F7:13:20', 'F7:7:14', 'F7:8:15', 'F7:9:16', 'F8:11:19', 'F8:12:20', 'F8:8:16', 'F8:9:17', 'F9:9:18', 'N1:count11', 'N1:count5', 'N1:loc13', 'N1:loc4', 'N1:mid14:16', 'N1:mid16:18', 'N1:mid1:3', 'N1:mid7:9', 'N1:next6', 'N1:prev10'))

@dataclass(frozen=True, init=False)
class ReviewerRelease:
    """Validated immutable separate release; construct only with raw bytes + approval."""
    id:str
    namespace:str
    active:tuple
    history:frozenset
    quarantine:frozenset
    catalog:object
    provenance:object
    manifest_sha256:str
    approval_sha256:str

    def __init__(self, raw:bytes, approval:ReviewerApproval):
        _require(type(approval) is ReviewerApproval,"trusted_approval_required")
        _require(type(raw) is bytes and 0<len(raw)<=MAX_MANIFEST,"manifest_type_or_size")
        _require(type(approval.manifest_sha256) is str and sha(raw)==approval.manifest_sha256,"unapproved_manifest_hash")
        verify_frozen()
        _require((approval.contract_sha256,approval.gold_sha256)==(BINDINGS["contract"],BINDINGS["gold"]),"policy_binding")
        for text in (approval.release_id,approval.reviewer_id,approval.approval_ref,approval.inventory_ref):
            _require(type(text) is str and 0<len(text)<=128 and text.strip()==text,"approval_metadata")
        _require(re.fullmatch(r"QA-M20-UNSEEN/[A-Za-z0-9._/-]+",approval.release_id) is not None,"release_namespace")
        for entries in (approval.active,approval.history,approval.quarantine,approval.other_pool_families,approval.other_pool_ids):
            _require(_strings(entries) and len(entries)<=4096,"approval_membership")
        validate_graph()
        public=load_catalog()
        public_families={i.family for i in public.values()}
        excluded=public_families|KNOWN_OTHER_FAMILIES|set(approval.other_pool_families)
        blocked_ids=set(public)|set(approval.other_pool_ids)
        _require(raw.endswith(b"\n") and b"\r" not in raw,"manifest_encoding")
        out={}
        for line in raw.decode("utf-8",errors="strict").splitlines():
            _require(bool(line) and len(line)<=16384,"row_size")
            row=json.loads(line,object_pairs_hook=_unique_object,parse_constant=_invalid_constant)
            _require(type(row) is dict and _FIELDS<=set(row)<=_FIELDS|_OPTIONAL,"row_schema")
            for field in ("id","node","role","op","family","access","namespace"):
                _require(type(row[field]) is str and 0<len(row[field])<=128,"row_type")
            _require(row["namespace"]==NAMESPACE and _ID.fullmatch(row["id"]) is not None,"namespace")
            _require(not row["id"].startswith(("QA-DEV","QA-PUBLIC","QA-LEARNER","QA-SEEDED")),"namespace")
            _require(row["id"] not in blocked_ids and row["id"] not in out,"cross_pool_or_duplicate_id")
            _require(row["family"] not in excluded,"cross_pool_family")
            for f in ("tags","components","assets"):
                _require(type(row[f]) is list and _strings(tuple(row[f])),"row_type")
            _require(type(row["args"]) is list and len(row["args"])<=2,"row_args")
            _require(type(row["key"]) is dict,"row_key")
            keys=dict(row["key"])
            if "path" in keys:
                _require(type(keys["path"]) is list and 1<=len(keys["path"])<=21,"path_key")
                keys["path"]=tuple(keys["path"])
            if "relation" in keys: _require(type(keys["relation"]) is str,"relation_key")
            v=row.get("version","1.0");kv=row.get("key_version","1.0")
            _require(all(type(x) is str and len(x)<=32 and _VERSION.fullmatch(x) for x in (v,kv)),"item_version")
            it=Item(row["id"],row["node"],tuple(row["tags"]),row["role"],row["op"],tuple(row["args"]),
                    MappingProxyType(keys),tuple(row["components"]),row["family"],tuple(row["assets"]),
                    row["access"],v,kv,NAMESPACE)
            # No namespace rewriting or public validator bypass: use the same
            # content checks only after the separate trusted admission guard.
            _validate_item_content(it)
            if it.op in ("loc","next","mid","count"):
                _require(it.access=={"loc":"tick","next":"order","mid":"order","count":"count"}[it.op],"access_construct")
            else:
                _require(it.access not in ("tick","order","count"),"access_construct")
                if it.args[1]==0: _require("relation" not in it.components,"zero_relation_construct")
            out[it.id]=it
        _require(0<len(out)<=4096,"manifest_count")
        active=set(approval.active);history=set(approval.history);quarantine=set(approval.quarantine)
        _require(active|history|quarantine<=set(out) and not (active|history)&quarantine,"release_membership_or_quarantine")
        _require(type(approval.history_alias_pairs) is tuple and len(approval.history_alias_pairs)<=4096,"history_alias_config")
        pairs=set()
        for pair in approval.history_alias_pairs:
            _require(type(pair) is tuple and len(pair)==2 and _strings(pair),"history_alias_config")
            a,b=sorted(pair)
            _require((a,b) not in pairs and {a,b}<=active|history and not {a,b}<=active and
                     bool({a,b}&history) and out[a].family==out[b].family,"history_alias_config")
            pairs.add((a,b))
        used=set();families={}
        for id_ in sorted(active|history):
            for other in families.setdefault(out[id_].family,[]):
                _require(not {id_,other}<=active,"active_family_collision")
                pair=tuple(sorted((id_,other)))
                _require(pair in pairs,"unapproved_history_family_collision")
                used.add(pair)
            families[out[id_].family].append(id_)
        _require(used==pairs,"unused_alias_approval")
        # Quarantined rows cannot be selected or seeded; other catalog rows
        # remain inert unless explicitly active/history in this approval.
        object.__setattr__(self,"id",approval.release_id)
        object.__setattr__(self,"namespace",NAMESPACE)
        object.__setattr__(self,"active",approval.active)
        object.__setattr__(self,"history",frozenset(history))
        object.__setattr__(self,"quarantine",frozenset(quarantine))
        object.__setattr__(self,"catalog",MappingProxyType(out))
        object.__setattr__(self,"manifest_sha256",approval.manifest_sha256)
        digest=sha(json.dumps(asdict(approval),sort_keys=True,separators=(",",":"),ensure_ascii=True).encode())
        object.__setattr__(self,"approval_sha256",digest)
        object.__setattr__(self,"provenance",MappingProxyType({"namespace":NAMESPACE,"release_id":self.id,
            "reviewer_id":approval.reviewer_id,"approval_ref":approval.approval_ref,"inventory_ref":approval.inventory_ref,
            "manifest_sha256":self.manifest_sha256,"approval_sha256":digest,
            "contract_sha256":approval.contract_sha256,"gold_sha256":approval.gold_sha256}))

    def active_item(self,id_):
        if id_ not in self.active: raise ValueError("not_active")
        return self.catalog[id_]

    def historical_item(self,id_):
        if id_ not in self.history: raise ValueError("not_history")
        return self.catalog[id_]


def admit_unseen(raw,approval):
    """Reviewer-only offline admission. Do not call from any application adapter."""
    return ReviewerRelease(raw,approval)


def new_engine(raw,approval,variant,now="2027-01-02T12:00Z",expiry="2027-01-31T00:00Z"):
    """Fresh isolated synthetic state; no public or learner profile import."""
    from .engine import Engine
    return Engine(admit_unseen(raw,approval),variant,now,expiry)
