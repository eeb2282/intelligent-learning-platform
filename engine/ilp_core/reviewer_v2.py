"""Versioned, offline reviewer-only admission; no oracle or application route.

Original row bytes are retained by the reviewer. Derived bytes are deterministic
and lossless as to item identity, mathematical data and approved presentation.
Both expected digests and all membership are supplied by the trusted operator.
"""
from dataclasses import dataclass, asdict
from types import MappingProxyType
import json, re
from .spec import Item, BINDINGS, load_catalog, verify_frozen, validate_graph, _validate_item_content, sha
from .reviewer import (MAX_MANIFEST, KNOWN_OTHER_FAMILIES, _require, _strings,
                       _unique_object, _invalid_constant, _VERSION)
from .projection import stimulus

NAMESPACE = 'QA_UNSEEN'
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z', re.ASCII)
FIELDS = frozenset('id node tags role op args key components family assets access namespace'.split())
OPTIONAL = frozenset('version key_version stimulus response_format controls path_input tick_choices'.split())
TICKS = list(range(21))

def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')

def _equal(a,b):
    # JSON encoding distinguishes bool/int, float/int and list/object.
    return _canonical(a)==_canonical(b)

def _id(value):
    return (type(value) is str and ID.fullmatch(value) is not None and
            not value.upper().startswith(('QA-DEV','QA-PUBLIC','QA-LEARNER','QA-SEEDED','QA_PUBLIC','QA_SEEDED','DEV','LEARNER','M20-')))

def _bounded_jsonl(raw):
    _require(type(raw) is bytes and len(raw)<=MAX_MANIFEST,'manifest_type_or_size')
    if not raw: return []
    _require(raw.endswith(b'\n') and b'\r' not in raw,'manifest_encoding')
    rows=[]
    for line in raw.decode('utf-8', errors='strict').split('\n')[:-1]:
        _require(0<len(line)<=16384,'row_size')
        try: row=json.loads(line,object_pairs_hook=_unique_object,parse_constant=_invalid_constant)
        except (RecursionError, UnicodeError) as exc: raise ValueError('row_schema') from exc
        _require(type(row) is dict,'row_schema');rows.append(row)
        _require(len(rows)<=4096,'manifest_count')
    return rows

@dataclass(frozen=True)
class PresentedItem(Item):
    # Immutable verified canonical JSON. Only approved release construction creates it.
    presentation_json:bytes=b''

def _controls(it):
    out={}
    if 'scalar' in it.components: out['scalar']={'kind':'digit_only' if it.access=='single_numeral' else 'numeric_value'}
    if 'path' in it.components: out['path']={'kind':'ordered_ticks','choices':TICKS.copy()}
    if 'relation' in it.components: out['relation']={'kind':'choice','choices':['join','remove']}
    return out

def _presentation(it,row):
    # Never publish arbitrary free text, key metadata, preselected options or HTML.
    # Recognized typed context templates expand to the existing uncued stimulus.
    prompt=stimulus(it); controls=_controls(it)
    supplied=row.get('stimulus',prompt)
    if type(supplied) is dict and supplied.get('kind')=='expression' and prompt['kind']=='expression':
        # Allow typed expression operands/operator, or exact safe generated expression text.
        expected={'kind':'expression','operands':list(it.args),'operator':'+' if it.op=='add' else '-'}
        if _equal(supplied,expected): supplied=prompt
        elif _equal(supplied,{'kind':'expression','text':prompt['text'].replace('−','-')}): supplied=prompt
    if type(supplied) is dict and supplied.get('kind')=='context' and prompt['kind']=='context':
        expected={'kind':'context','template':'change' if 'relation' in it.components else 'transfer','initial':it.args[0],'change':it.args[1]}
        if _equal(supplied,expected): supplied=prompt
    _require(_equal(supplied,prompt),'stimulus_construct_or_leak')
    if 'controls' in row: _require(_equal(row['controls'],controls),'response_controls')
    if 'response_format' in row:
        expected={k:v['kind'] for k,v in controls.items()}
        supplied=row['response_format']
        # Scalar shorthand only for exactly scalar-only items.
        if type(supplied) is str and set(expected)=={'scalar'}: supplied={'scalar':supplied}
        _require(_equal(supplied,expected),'response_format')
    if 'path_input' in row:
        _require('path' in controls and _equal(row['path_input'],controls['path']),'path_input')
    if 'tick_choices' in row:
        _require((it.access=='tick' or 'path' in controls) and _equal(row['tick_choices'],TICKS),'tick_choices')
    return {'stimulus':prompt,'response':controls}

def _parse_row(row):
    _require(FIELDS<=set(row)<=FIELDS|OPTIONAL,'row_schema')
    for f in ('id','node','role','op','family','access','namespace'):
        _require(type(row[f]) is str and 0<len(row[f])<=128,'row_type')
    _require(row['namespace']==NAMESPACE and _id(row['id']),'namespace')
    for f in ('tags','components','assets'):
        _require(type(row[f]) is list and _strings(tuple(row[f])),'row_type')
    _require(type(row['args']) is list and len(row['args'])<=2,'row_args')
    _require(type(row['key']) is dict,'row_key')
    keys=dict(row['key'])
    if 'path' in keys:
        _require(type(keys['path']) is list and 1<=len(keys['path'])<=21,'path_key');keys['path']=tuple(keys['path'])
    if 'relation' in keys: _require(type(keys['relation']) is str,'relation_key')
    v=row.get('version','1.0');kv=row.get('key_version','1.0')
    _require(all(type(x) is str and len(x)<=32 and _VERSION.fullmatch(x) for x in (v,kv)),'item_version')
    it=Item(row['id'],row['node'],tuple(row['tags']),row['role'],row['op'],tuple(row['args']),MappingProxyType(keys),tuple(row['components']),row['family'],tuple(row['assets']),row['access'],v,kv,NAMESPACE)
    _validate_item_content(it)
    if it.op in ('loc','next','mid','count'):
        _require(it.access=={'loc':'tick','next':'order','mid':'order','count':'count'}[it.op],'access_construct')
    else:
        _require(it.access not in ('tick','order','count'),'access_construct')
        if it.args[1]==0: _require('relation' not in it.components,'zero_relation_construct')
    present=_presentation(it,row)
    normalized={k:row[k] for k in FIELDS}
    normalized.update(version=v,key_version=kv,presentation=present)
    return PresentedItem(**vars(it),presentation_json=_canonical(present)),normalized

def derive_representation(original):
    """Reviewer-side deterministic derivation, not approval. No oracle accepted.

    Identity mapping is exact; row order preserved. The derived representation
    must itself be independently frozen, not trusted solely because this emits it.
    """
    return b''.join(_canonical(_parse_row(row)[1])+b'\n' for row in _bounded_jsonl(original))

@dataclass(frozen=True)
class ReviewerCaseApproval:
    release_id:str
    original_sha256:str
    derived_sha256:str
    contract_sha256:str
    gold_sha256:str
    reviewer_id:str
    approval_ref:str
    inventory_ref:str
    active:tuple
    history:tuple
    quarantine:tuple
    public_active:tuple
    public_history:tuple
    identifier_mapping:tuple
    other_pool_families:tuple
    other_pool_ids:tuple
    history_alias_pairs:tuple=()

@dataclass(frozen=True,init=False)
class ReviewerCaseRelease:
    id:str
    namespace:str
    active:tuple
    history:frozenset
    quarantine:frozenset
    catalog:object
    provenance:object
    approval_sha256:str
    manifest_sha256:str
    active_namespaces:frozenset

    def __init__(self,original,derived,approval):
        _require(type(approval) is ReviewerCaseApproval,'trusted_approval_required')
        _require(type(original) is bytes and len(original)<=MAX_MANIFEST and type(derived) is bytes and len(derived)<=MAX_MANIFEST,'manifest_type_or_size')
        _require(sha(original)==approval.original_sha256,'unapproved_original_hash')
        _require(sha(derived)==approval.derived_sha256,'unapproved_derived_hash')
        verify_frozen(); validate_graph()
        _require((approval.contract_sha256,approval.gold_sha256)==(BINDINGS['contract'],BINDINGS['gold']),'policy_binding')
        for text in (approval.release_id,approval.reviewer_id,approval.approval_ref,approval.inventory_ref):
            _require(type(text) is str and 0<len(text)<=128 and text.strip()==text,'approval_metadata')
        _require(re.fullmatch(r'QA-M20-UNSEEN/[A-Za-z0-9._/-]+',approval.release_id) is not None,'release_namespace')
        for entries in (approval.active,approval.history,approval.quarantine,approval.other_pool_families,approval.other_pool_ids):
            _require(_strings(entries) and len(entries)<=4096,'approval_membership')
        public=load_catalog(); out={}; normalized=[]
        blocked_ids=set(public)|set(approval.other_pool_ids)
        excluded={x.family for x in public.values()}|KNOWN_OTHER_FAMILIES|set(approval.other_pool_families)
        for row in _bounded_jsonl(original):
            it,norm=_parse_row(row)
            _require(it.id not in blocked_ids and it.id not in out,'cross_pool_or_duplicate_id')
            _require(it.family not in excluded,'cross_pool_family')
            out[it.id]=it;normalized.append(_canonical(norm)+b'\n')
        _require(b''.join(normalized)==derived,'derived_representation_mismatch')
        expected_mapping=tuple((id_,id_) for id_ in sorted(out))
        _require(type(approval.identifier_mapping) is tuple and approval.identifier_mapping==expected_mapping,'identifier_mapping')
        active=set(approval.active); history=set(approval.history); quarantine=set(approval.quarantine)
        _require(active|history|quarantine<=set(out) and not (active|history)&quarantine,'release_membership_or_quarantine')
        def public_refs(refs):
            _require(type(refs) is tuple and len(refs)<=42,'public_reference_schema')
            ids=[]
            for ref in refs:
                _require(type(ref) is tuple and len(ref)==3 and all(type(v) is str for v in ref),'public_reference_schema')
                id_,v,kv=ref;it=public.get(id_)
                _require(it is not None and (it.version,it.key_version)==(v,kv),'public_reference_version')
                _require(id_ not in ids,'duplicate_public_reference');ids.append(id_);out[id_]=it
            return tuple(ids)
        pa=public_refs(approval.public_active);ph=public_refs(approval.public_history)
        active.update(pa);history.update(ph)
        _require(type(approval.history_alias_pairs) is tuple and len(approval.history_alias_pairs)<=4096,'history_alias_config')
        pairs=set()
        for pair in approval.history_alias_pairs:
            _require(type(pair) is tuple and len(pair)==2 and _strings(pair),'history_alias_config')
            a,b=sorted(pair)
            _require((a,b) not in pairs and {a,b}<=active|history and not {a,b}<=active and bool({a,b}&history) and out[a].namespace==out[b].namespace and out[a].family==out[b].family,'history_alias_config')
            pairs.add((a,b))
        used=set();families={}
        for id_ in sorted(active|history):
            for other in families.setdefault(out[id_].family,[]):
                _require(out[id_].namespace==out[other].namespace,'cross_pool_family')
                _require(not {id_,other}<=active,'active_family_collision')
                pair=tuple(sorted((id_,other)))
                _require(pair in pairs,'unapproved_history_family_collision');used.add(pair)
            families[out[id_].family].append(id_)
        _require(used==pairs,'unused_alias_approval')
        # Expose only explicitly bound active/history items to engine. Quarantined
        # and inert novel rows are validated but never enter engine catalog.
        catalog={id_:out[id_] for id_ in sorted(active|history)}
        digest=sha(_canonical(asdict(approval)))
        for k,v in {'id':approval.release_id,'namespace':NAMESPACE,'active':approval.active+pa,'history':frozenset(history),'quarantine':frozenset(quarantine),'catalog':MappingProxyType(catalog),'approval_sha256':digest,'manifest_sha256':approval.original_sha256,'active_namespaces':frozenset(out[x].namespace for x in active)}.items():object.__setattr__(self,k,v)
        object.__setattr__(self,'provenance',MappingProxyType({'namespace':NAMESPACE,'release_id':self.id,'reviewer_id':approval.reviewer_id,'approval_ref':approval.approval_ref,'inventory_ref':approval.inventory_ref,'original_sha256':approval.original_sha256,'derived_sha256':approval.derived_sha256,'approval_sha256':digest,'contract_sha256':approval.contract_sha256,'gold_sha256':approval.gold_sha256,'active':self.active,'history':tuple(sorted(history)),'quarantine':approval.quarantine,'identifier_mapping':approval.identifier_mapping}))

    def active_item(self,id_):
        if id_ not in self.active: raise ValueError('not_active')
        return self.catalog[id_]
    def historical_item(self,id_):
        if id_ not in self.history: raise ValueError('not_history')
        return self.catalog[id_]

def admit_case(original,derived,approval):
    return ReviewerCaseRelease(original,derived,approval)

def new_case_engine(original,derived,approval,variant,now='2027-01-02T12:00Z',expiry='2027-01-31T00:00Z'):
    from .engine import Engine
    return Engine(admit_case(original,derived,approval),variant,now,expiry)
