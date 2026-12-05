"""Grammar drill bank: about 100 drills per grade so each topic has enough fresh items for practice,
independent checks and later memory checks (mastery needs new items, not repeats).

Each module ``g<grade>.py`` exports DRILLS (ids D<grade><nnn>, e.g. D3017), TOPIC_NOTES
({topic: {"rule": str, "examples": [str, ...]}}) and UNITS (ids WR-G<grade>-G<nn>, refs "drill:<id>").
"""
import importlib
import pkgutil

BANK_DRILLS, BANK_UNITS, TOPIC_NOTES = [], [], {}
for _m in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
    if _m.name.startswith("g") and _m.name[1:].isdigit():
        _mod = importlib.import_module(f"{__name__}.{_m.name}")
        BANK_DRILLS.extend(getattr(_mod, "DRILLS", []))
        BANK_UNITS.extend(getattr(_mod, "UNITS", []))
        for _topic, _note in getattr(_mod, "TOPIC_NOTES", {}).items():
            TOPIC_NOTES[(int(_m.name[1:]), _topic)] = _note
