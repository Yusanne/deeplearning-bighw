"""Surface-form diagnostics on *raw* reader text. These do not assess entailment."""
import ast
from decimal import Decimal
import re
import unicodedata


# Paragraph numbers inserted by the context builder are not evidence. Split units
# so the last word of one paragraph cannot complete a phrase in another.
MARKER = re.compile(r"(?im)^[ \t]*\[(?:paragraph|page)\s+\d+\][ \t]*(?:\r?\n|$)")
THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?:\D|$))")
TOKEN = re.compile(r"(?<!\w)[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?!\w)|[^\W_]+")
NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)")


def tokens(text):
    text = unicodedata.normalize("NFKC", str(text)).casefold().replace("−", "-")
    return tuple(Decimal(word) if NUMBER.fullmatch(word) else word
                 for word in TOKEN.findall(THOUSANDS.sub("", text)))


def targets(gold, fmt):
    if gold is None:
        return ()
    if str(fmt).casefold() == "list":
        try:
            values = ast.literal_eval(gold) if isinstance(gold, str) else gold
        except (ValueError, SyntaxError):
            return ()
        if not isinstance(values, (list, tuple)) or not values or any(v is None for v in values):
            return ()
    else:
        values = [gold]
    patterns = tuple(tokens(v) for v in values)
    if not all(patterns):
        return ()
    if str(fmt).casefold() in {"int", "float"} and any(
            len(p) != 1 or not isinstance(p[0], Decimal) for p in patterns):
        return ()
    return patterns


def matches(units, gold, fmt="Str"):
    """Return one boolean per answer component. An empty tuple is unscorable."""
    patterns = targets(gold, fmt)
    if not patterns:
        return ()
    passages = [tokens(s) for unit in units for s in MARKER.split(unit)]
    return tuple(any(seq[i:i+len(p)] == p for seq in passages
                     for i, token in enumerate(seq) if token == p[0]) for p in patterns)


def visible(context, gold, fmt="Str"):
    result = matches([context], gold, fmt)
    return bool(result) and all(result)
