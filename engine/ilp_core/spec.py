"""Frozen input verification, immutable item catalog, graph and case release validation."""
import hashlib, json
from pathlib import Path
from dataclasses import dataclass
from types import MappingProxyType
from .math_rules import mathematical_key, path_evaluation, tag_for

FROZEN=Path(__file__).resolve().parents[1]/"frozen"
BINDINGS={
"parent":"e481bf0f82612a96387f9650834db6c57d64813f37bbe8c291281d075610571b",
"manifest":"460f78ef40742025cace9927ef28e583d6a86a7ae2e10552550e69bfef1d42d1",
"contract_overlay":"0d2fb0a5ed628e02f31ec037bcf90091102e75672b684e7ae9f2bd3ad8485865",
"gold_overlay":"f4528c634235991b84116d307e8661b4644a552004c338ad38c351eb18982427",
"contract":"0e54055d8a58e2e26bac3d3acfa806856a5c22acf153502ea9699f538e4d0260",
"gold":"710ec140a6902d6ac5ad2d55c38ec809334e4547483b6a4a2ee660dc8d6df3bc"}
POLICY="ILP-ASMT-001-v0.1+INT01-v1.2"
CURRICULUM="M20-v1.0"
NODES=("M20-N1","M20-N2","M20-N3","M20-N4A","M20-N4S")
TAGS={
NODES[0]:frozenset(("COUNT","LOC","ORDER")),
NODES[1]:frozenset(("ADD_CONCEPT","ADD_LINE","ADD_RESULT")),
NODES[2]:frozenset(("SUB_CONCEPT","SUB_LINE","SUB_RESULT")),
NODES[3]:frozenset(("ADD_RESULT",)),NODES[4]:frozenset(("SUB_RESULT",))}
EDGES=((NODES[0],NODES[1]),(NODES[0],NODES[2]),(NODES[1],NODES[3]),(NODES[2],NODES[4]))
OPTIONAL=((NODES[3],NODES[4]),)
ACADEMIES=MappingProxyType({
 "math":("English","ltr",True),
 "reading":("English","ltr",False),
 "writing":("English","ltr",False),
 "arabic":("MSA","rtl",False),
 "chess":("English","ltr",False)})
ROLE_MODE={"K":"independent","L":"practice","R":"routine_review","C7":"delayed_check",
           "C30":"delayed_check","X0":"transfer_check","X30":"transfer_check"}
OUTCOMES=frozenset(("C7","C30","X0","X30"))
ASSETS=frozenset(("NEUTRAL","GENERIC","DIRECTION","STEP","SOLUTION"))
def sha(b): return hashlib.sha256(b).hexdigest()
def between(b,start,end): return b.split(start,1)[1].split(end,1)[0]
def verify_frozen(directory=FROZEN):
    parent=(directory/"ILP_P001_Core_Contract_and_Gold_Delta_v1.0.md").read_bytes()
    revised=(directory/"D03_MR02_INT01_Closure_Delta_v1.2.md").read_bytes()
    blocks={
        "manifest":between(revised,b"```jsonl\n",b"```\n"),
        "contract_overlay":between(revised,b"<!-- BEGIN CONTRACT OVERLAY -->\n",b"<!-- END CONTRACT OVERLAY -->"),
        "gold_overlay":between(revised,b"<!-- BEGIN GOLD OVERLAY -->\n",b"<!-- END GOLD OVERLAY -->")}
    for name,file in (("manifest","manifest.jsonl"),("contract_overlay","contract_overlay.md"),
                      ("gold_overlay","gold_overlay.md")):
        if blocks[name]!=(directory/file).read_bytes(): raise ValueError("frozen_copy_mismatch")
    actual={"parent":sha(parent),**{k:sha(v) for k,v in blocks.items()}}
    data=(f"parent_sha256={actual['parent']}\nmanifest_sha256={actual['manifest']}\n"
          f"contract_overlay_sha256={actual['contract_overlay']}\n").encode()
    actual["contract"]=sha(data)
    actual["gold"]=sha(data+f"gold_overlay_sha256={actual['gold_overlay']}\n".encode())
    if actual!=BINDINGS: raise ValueError("frozen_binding_mismatch")
    return actual

@dataclass(frozen=True)
class Item:
    id:str
    node:str
    tags:tuple
    role:str
    op:str
    args:tuple
    key:object
    components:tuple
    family:str
    assets:tuple
    access:str
    version:str
    key_version:str
    namespace:str="QA_PUBLIC"

def family_for(op,args):
    if op in ("add","sub"):
        a,b=args
        parts=(a,b) if op=="add" else (b,a-b)
        lo,hi=sorted(parts)
        return f"F{lo}:{hi}:{lo+hi}"
    return "N1:"+op+":".join(map(str,args))

def validate_item(item):
    if item.namespace!="QA_PUBLIC" or not item.id.startswith("QA-"): raise ValueError("namespace")
    _validate_item_content(item)

def _validate_item_content(item):
    """Shared mathematical/construct checks; caller must enforce namespace admission first."""
    if item.node not in TAGS or item.role not in ROLE_MODE: raise ValueError("node_or_role")
    if not item.components or len(set(item.components))!=len(item.components): raise ValueError("components")
    if set(item.components)!=set(item.key) or not set(item.components)<={"scalar","path","relation"}:
        raise ValueError("key_components")
    if item.op not in {"add","sub","loc","count","mid","next"}: raise ValueError("op")
    size=2 if item.op in ("add","sub","mid") else 1
    if len(item.args)!=size or not all(type(a) is int and 0<=a<=20 for a in item.args): raise ValueError("args")
    if item.op=="mid" and item.args[1]-item.args[0]!=2: raise ValueError("midpoint")
    if item.node=="M20-N1" and item.op not in ("loc","count","mid","next"): raise ValueError("node_op")
    if item.node in (NODES[1],NODES[3]) and item.op!="add": raise ValueError("node_op")
    if item.node in (NODES[2],NODES[4]) and item.op!="sub": raise ValueError("node_op")
    answer=mathematical_key(item.op,item.args)
    if not 0<=answer<=20: raise ValueError("domain")
    if "scalar" in item.components and (type(item.key["scalar"]) is not int or item.key["scalar"]!=answer):
        raise ValueError("scalar_key")
    if "path" in item.components:
        p=item.key["path"]
        if not (item.op in ("add","sub") and 1<=len(p)<=21 and all(type(n) is int and 0<=n<=20 for n in p)
                and path_evaluation(item.op,item.args,p,answer,item.access=="grouped")[0]):
            raise ValueError("path_key")
    if "relation" in item.components and item.key["relation"]!=("join" if item.op=="add" else "remove"):
        raise ValueError("relation_key")
    expected_tags=({{"loc":"LOC","count":"COUNT","mid":"ORDER","next":"ORDER"}[item.op]}
                   if item.node==NODES[0] else {tag_for(item,c) for c in item.components})
    if set(item.tags)!=expected_tags or not expected_tags<=TAGS[item.node]: raise ValueError("tag_mapping")
    if item.family!=family_for(item.op,item.args): raise ValueError("family")
    if item.access not in ("scalar","single_numeral","tick","order","count","combined","concept","grouped"):
        raise ValueError("access")
    if item.access=="combined" and "path" not in item.components: raise ValueError("access_components")
    if item.access=="concept" and item.components!=("relation",): raise ValueError("access_components")
    if item.access=="grouped" and "path" not in item.components: raise ValueError("access_components")
    if item.access in ("scalar","single_numeral","tick","order","count") and item.components!=("scalar",):
        raise ValueError("access_components")
    if not set(item.assets)<=ASSETS or "NEUTRAL" not in item.assets: raise ValueError("assets")
    if item.role in {"K",*OUTCOMES} and set(item.assets)!={"NEUTRAL"}: raise ValueError("reserved_assets")
    if item.role=="R" and not set(item.assets)<={"NEUTRAL","SOLUTION"}: raise ValueError("routine_assets")
    if item.role=="L" and "DIRECTION" in item.assets and "path" not in item.components: raise ValueError("direction_asset")

def load_catalog():
    verify_frozen()
    out={}
    for line in (FROZEN/"manifest.jsonl").read_text(encoding="utf-8").splitlines():
        row=json.loads(line)
        v="1.1" if row["id"] in ("QA-B06","QA-R01","QA-Z01","QA-Z03") else "1.0"
        kv="1.1" if row["id"] in ("QA-Z01","QA-Z03") else "1.0"
        keys={k:tuple(x) if k=="path" else x for k,x in row["key"].items()}
        item=Item(row["id"],row["node"],tuple(row["tags"]),row["role"],row["op"],
                  tuple(row["args"]),MappingProxyType(keys),tuple(row["components"]),row["family"],
                  tuple(row["assets"]),row["access"],v,kv)
        validate_item(item)
        if item.id in out: raise ValueError("duplicate_id")
        out[item.id]=item
    if len(out)!=42: raise ValueError("catalog_count")
    return MappingProxyType(out)

def validate_graph(versions=None,edges=EDGES,optional=OPTIONAL):
    versions=dict.fromkeys(NODES,CURRICULUM) if versions is None else dict(versions)
    if set(versions)!=set(NODES) or any(v!=CURRICULUM for v in versions.values()):
        raise ValueError("missing_or_wrong_version")
    edges=tuple(edges)
    if len(edges)!=len(set(edges)): raise ValueError("duplicate_edge")
    for a,b in (*edges,*optional):
        if a not in versions or b not in versions or a==b: raise ValueError("invalid_edge")
    graph={n:[] for n in versions}
    for a,b in edges: graph[a].append(b)
    visiting=set(); done=set()
    def visit(n):
        if n in visiting: raise ValueError("cycle")
        if n in done: return
        visiting.add(n)
        for c in graph[n]: visit(c)
        visiting.remove(n);done.add(n)
    for n in graph: visit(n)
    if set(edges)!=set(EDGES): raise ValueError("hard_edge_contract")
    if any(set(x)!={NODES[3],NODES[4]} for x in optional): raise ValueError("optional_edge")
    return True

class Release:
    """Only explicit per-case active rows; separate references for QA seed replay."""
    namespace="QA_PUBLIC"
    def __init__(self, catalog, case, active=(), history=(), *, versions=None, edges=EDGES, optional=OPTIONAL):
        validate_graph(versions,edges,optional)
        self.id="QA-M20-PUBLIC-v1.2-REVIEW/"+case
        self.active=tuple(active)
        self.history=frozenset(history)
        if len(set(self.active))!=len(self.active) or not set(self.active+self._history_tuple())<=set(catalog):
            raise ValueError("release_membership")
        # Public releases remain bound to the exact frozen catalog; history-only
        # references must not become an alternate admission path for unseen/DEV.
        canonical=load_catalog()
        if any(id_ not in canonical or item!=canonical[id_] for id_,item in catalog.items()):
            raise ValueError("unapproved_public_catalog")
        families=set()
        for id_ in self.active:
            it=catalog[id_];validate_item(it)
            if it.family in families: raise ValueError("active_family_collision")
            families.add(it.family)
        self.catalog=MappingProxyType(dict(catalog))
    def _history_tuple(self): return tuple(self.history)
    def active_item(self,id_):
        if id_ not in self.active: raise ValueError("not_active")
        return self.catalog[id_]
    def historical_item(self,id_):
        if id_ not in self.history: raise ValueError("not_history")
        return self.catalog[id_]
