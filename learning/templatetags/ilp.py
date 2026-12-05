from django import template

register = template.Library()


@register.filter
def get(mapping, key):
    try:
        return mapping.get(key)
    except AttributeError:
        return None


@register.filter
def state_class(projection):
    state = getattr(projection, "state", "not_introduced")
    return {"not_introduced": "st-none", "introduced": "st-intro", "developing": "st-dev", "with_help": "st-help",
            "independent": "st-ind", "retained": "st-ret", "transferable": "st-tr"}.get(state, "st-none")


@register.filter
def kid_label(projection):
    state = getattr(projection, "state", "not_introduced")
    return {"not_introduced": "Not started", "introduced": "Started", "developing": "Learning", "with_help": "Practising",
            "independent": "I can do it on my own", "retained": "I still remember it", "transferable": "I can use it anywhere"}.get(state, "")


@register.filter
def label_of(mapping, key):
    try:
        return mapping[key]
    except (KeyError, TypeError):
        return key


@register.filter
def motif_label(code):
    from learning.catalog import CHESS_MOTIF_LABELS
    return CHESS_MOTIF_LABELS.get(code, str(code).replace("_", " ").capitalize())
