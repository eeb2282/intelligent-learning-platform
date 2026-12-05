"""Bounded exact arithmetic and component-wise scoring (no fixture-specific answers)."""
from dataclasses import dataclass
from fractions import Fraction
import re

WS = " \t\r\n"
LIT = r"[0-9]+(?:\.[0-9]+)?"
EXPR = re.compile(rf"({LIT})(?:[ \t\r\n]*([+\-−*×/÷])[ \t\r\n]*({LIT}))?", re.ASCII)
NUMERAL = re.compile(r"[0-9]+", re.ASCII)
PRIORITY = ("START_MISMATCH","ADD_DIRECTION","SUB_DIRECTION","STEP_SIZE",
            "STEP_COUNT","END_MISMATCH","WRONG_OPERATION_CONTEXT","UNKNOWN_ERROR")

def parse_scalar(raw, single=False):
    """Return exact integer 0..20, or None for invalid format/domain."""
    if type(raw) is not str or len(raw)>64:
        return None
    s = raw.strip(WS)
    if single and not NUMERAL.fullmatch(s):
        return None
    m = EXPR.fullmatch(s)
    if not m:
        return None
    a, op, b = m.groups()
    if any(len(x.replace(".",""))>6 for x in (a,b) if x is not None):
        return None
    x=Fraction(a)
    if op:
        y=Fraction(b)
        if op=="+": x+=y
        elif op in ("-","−"): x-=y
        elif op in ("*","×"): x*=y
        else:
            if y==0: return None
            x/=y
    return int(x) if x.denominator==1 and 0<=x<=20 else None

def valid_path(raw):
    return (type(raw) is list and 1<=len(raw)<=21 and
            all(type(x) is int and 0<=x<=20 for x in raw))

def mathematical_key(op, args):
    if op=="add": return args[0]+args[1]
    if op=="sub": return args[0]-args[1]
    if op in ("count","loc"): return args[0]
    if op=="next": return args[0]+1
    if op=="mid": return (args[0]+args[1])//2
    raise ValueError("unsupported_operation")

def path_evaluation(op, args, path, scalar, grouped=False):
    start, operand=args
    sign=1 if op=="add" else -1
    endpoint=mathematical_key(op,args)
    deltas=[b-a for a,b in zip(path,path[1:])]
    errors=set()
    if path[0]!=start: errors.add("START_MISMATCH")
    if any(d*sign<0 for d in deltas):
        errors.add("ADD_DIRECTION" if sign==1 else "SUB_DIRECTION")
    if grouped:
        if any(d==0 for d in deltas): errors.add("STEP_SIZE")
        if sum(abs(d) for d in deltas)!=operand: errors.add("STEP_COUNT")
    else:
        if any(abs(d)!=1 for d in deltas): errors.add("STEP_SIZE")
        if len(deltas)!=operand: errors.add("STEP_COUNT")
    path_correct = not errors and path[-1]==endpoint
    if scalar is not None and path[-1]!=scalar: errors.add("END_MISMATCH")
    # A discrepancy with the scalar is not a failure of an otherwise valid path.
    return path_correct, tuple(e for e in PRIORITY if e in errors)

@dataclass(frozen=True)
class Score:
    status: str
    components: tuple=()
    failed_tags: tuple=()
    violations: tuple=()

def tag_for(item, component):
    if item.node=="M20-N1": return item.tags[0]
    prefix = "ADD" if item.op=="add" else "SUB"
    return prefix + {"scalar":"_RESULT","path":"_LINE","relation":"_CONCEPT"}[component]

def score(item, body):
    """Only declared essential components are evaluated. Invalid is never wrong."""
    if type(body) is not dict:
        return Score("invalid")
    vals={}
    if "scalar" in item.components:
        vals["scalar"]=parse_scalar(body.get("scalar"),item.access=="single_numeral")
        if vals["scalar"] is None: return Score("invalid")
    if "path" in item.components:
        p=body.get("path")
        if not valid_path(p): return Score("invalid")
        vals["path"]=p
    if "relation" in item.components:
        r=body.get("relation")
        if type(r) is not str or r not in ("join","remove"): return Score("invalid")
        vals["relation"]=r
    result={}
    errors=set()
    if "scalar" in vals: result["scalar"]=vals["scalar"]==item.key["scalar"]
    if "path" in vals:
        result["path"],violations=path_evaluation(item.op,item.args,vals["path"],
                                      vals.get("scalar"),item.access=="grouped")
        errors.update(violations)
    if "relation" in vals:
        result["relation"]=vals["relation"]==item.key["relation"]
        if not result["relation"]: errors.add("WRONG_OPERATION_CONTEXT")
    if not all(result.values()) and not errors: errors.add("UNKNOWN_ERROR")
    status=("correct" if all(result.values()) else
            "partial" if result.get("scalar") is True else "incorrect")
    failed=tuple(tag_for(item,c) for c,ok in result.items() if not ok)
    return Score(status,tuple(result.items()),failed,
                 tuple(e for e in PRIORITY if e in errors))
