"""Framework-independent learning domain for the Intelligent Learning Platform.

Nothing in this package imports Django. Every function is deterministic given its
inputs (including an injected clock), so it can be unit-tested without a database.
The governed mathematics core (``ilp_core`` v0.1.3, vendored unchanged under
``engine/``) supplies item validation and scoring for the early-number skills.
"""
import sys
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parents[1] / "engine"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))
