"""Allowlisted safe typed projections; no raw row/key serialization."""
from .spec import ROLE_MODE, OUTCOMES
def stimulus(item):
    access=item.access
    a=item.args
    if access=="tick":
        return {"kind":"locate","target":a[0],"choices":list(range(21))}
    if access=="order":
        return ({"kind":"between","left":a[0],"right":a[1],"blank":True}
                if item.op=="mid" else {"kind":"next","left":a[0],"blank":True})
    if access=="count":
        return {"kind":"count_objects","objects":["object"]*a[0]}
    if access in ("concept","combined","grouped") and "relation" in item.components:
        # Uncued context facts; no op, tag, expected path or highlighted answer.
        text=f"A group has {a[0]} objects. {a[1]} objects "+("arrive." if item.op=="add" else "leave.")
        return {"kind":"context","text":text}
    if item.role in ("X0","X30"):
        if item.op=="sub":
            return {"kind":"context","text":f"A group has {a[0]} objects. Remove {a[1]} objects. Find how many remain."}
        return {"kind":"context","text":f"Combine a group of {a[0]} objects with a group of {a[1]} objects. Find the total."}
    return {"kind":"expression","text":f"{a[0]} {'+' if item.op=='add' else '−'} {a[1]}"}

def activity_view(item,activity):
    controls={}
    if "scalar" in item.components:
        controls["scalar"]={"kind":"digit_only" if item.access=="single_numeral" else "numeric_value"}
    if "path" in item.components:
        controls["path"]={"kind":"ordered_ticks","choices":list(range(21))}
    if "relation" in item.components:
        controls["relation"]={"kind":"choice","choices":["join","remove"]}
    prompt=stimulus(item)
    # Only the verified offline reviewer type carries a validated presentation.
    from .reviewer_v2 import PresentedItem
    if type(item) is PresentedItem:
        import json
        presentation=json.loads(item.presentation_json)
        prompt=presentation["stimulus"];controls=presentation["response"]
    return {"status":"ready","activity":activity.id,"attempt":activity.attempt_id,
            "revision":activity.revision,"mode":ROLE_MODE[item.role],
            "stimulus":prompt,"response":controls,
            "access":{"keyboard":True,"resize":True,"drag_required":False}}

def receipt_view(item,activity,receipt,status,private_score=None):
    out={"status":status,"activity":activity.id,"receipt":receipt}
    if item.role=="L" and status=="recorded" and private_score is not None:
        out["practice_status"]=private_score
    return out
