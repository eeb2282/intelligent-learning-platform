"""Reading bank: the bulk of the Grade 1-6 passages (target 100 per grade with the core set).

Each module ``g<grade><part>.py`` (for example g1a.py, g1b.py) exports:
* PASSAGES: built with content.P / content.Q, ids R<grade><part><nn> (e.g. R1a07), each with grade=<grade>
* UNITS: curriculum units (ids RE-G<grade>-<PART><nn>) whose refs are "passage:<id>"
Modules are discovered automatically, so new parts can be added without editing this file.
"""
import importlib
import pkgutil

BANK_PASSAGES, BANK_UNITS = [], []
for _m in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
    if _m.name.startswith("g") and _m.name[1:2].isdigit():
        _mod = importlib.import_module(f"{__name__}.{_m.name}")
        BANK_PASSAGES.extend(getattr(_mod, "PASSAGES", []))
        BANK_UNITS.extend(getattr(_mod, "UNITS", []))
