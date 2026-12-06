"""Complete, model-driven export of one learner's records (Charter §17).

Every model in the project that points (directly, or through another owned record such as a writing
submission) at LearnerProfile is exported with ALL of its stored fields, so a model added later is
included automatically. Deleting the profile cascades over the same relations.
"""
from django.apps import apps
from django.utils import timezone

from .models import LearnerProfile

PROFILE_FIELDS_SKIPPED = {"household"}


def _fk_targets(model):
    return [f for f in model._meta.concrete_fields if f.is_relation and f.many_to_one]


def owned_models():
    """Return {model: (export_key, orm_lookup_to_learner)} for every learner-owned model."""
    found, pending = {}, [m for m in apps.get_models() if m is not LearnerProfile]
    changed = True
    while changed:
        changed = False
        for m in list(pending):
            for f in _fk_targets(m):
                tgt = f.remote_field.model
                if tgt is LearnerProfile:
                    found[m] = (f.remote_field.get_accessor_name() or m._meta.model_name, f.name)
                elif tgt in found:
                    found[m] = (f.remote_field.get_accessor_name() or m._meta.model_name, f"{f.name}__{found[tgt][1]}")
                else:
                    continue
                pending.remove(m)
                changed = True
                break
    return found


def _row(obj, fields):
    return {f.attname: getattr(obj, f.attname) for f in fields}


def export_learner(learner):
    profile = {f.attname: getattr(learner, f.attname) for f in LearnerProfile._meta.concrete_fields
               if f.name not in PROFILE_FIELDS_SKIPPED}
    data = {
        "exported_at": timezone.now().isoformat(),
        "note": "Synthetic demo record" if learner.is_synthetic else "Learner record",
        "profile": profile,
    }
    for model, (key, lookup) in sorted(owned_models().items(), key=lambda kv: kv[1][0]):
        fields = model._meta.concrete_fields
        qs = model.objects.filter(**{lookup: learner}).order_by("pk")
        data[key] = [_row(o, fields) for o in qs]
    return data
