"""Strict JSON loading and the RFC 8785 canonical form for the subset of values a manifest can hold."""
import codecs
import json
import math
import re

MAX_SAFE_INT = 2 ** 53 - 1
# Deepest array/object nesting the loader accepts (RFC 8259 section 9 lets a parser limit it). Far above any
# manifest or record, and low enough that the schema check and canonicalize never reach the recursion limit.
MAX_DEPTH = 64

_STRING = re.compile(r'"(?:[^"\\]|\\.)*"', re.DOTALL)
_BRACKET = re.compile(r"[\[\]{}]")
_SURROGATE = re.compile("[\ud800-\udfff]")


class StrictJsonError(ValueError):
    """Carries a stable machine code: duplicate-key, non-finite, byte-order-mark, not-utf8, invalid-json,
    lone-surrogate."""

    def __init__(self, message, code="invalid-json"):
        super().__init__(message)
        self.code = code


def _no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise StrictJsonError("duplicate key: %s" % key, "duplicate-key")
        out[key] = value
    return out


def _reject_constant(name):
    raise StrictJsonError("non-finite number: %s" % name, "non-finite")


def _finite_float(text):
    value = float(text)
    if not math.isfinite(value):
        raise StrictJsonError("number outside binary64: %s" % text[:32], "non-finite")
    return value


def _too_deep(text):
    depth = 0
    for match in _BRACKET.finditer(_STRING.sub('""', text)):
        depth += 1 if match.group() in "[{" else -1
        if depth > MAX_DEPTH:
            return True
    return False


def _reject_lone_surrogates(value):
    """RFC 8785 needs I-JSON: a \\uD800-\\uDFFF escape that is not part of a pair is not a character."""
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            stack.extend(item)
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
        elif isinstance(item, str) and _SURROGATE.search(item):
            raise StrictJsonError("lone UTF-16 surrogate in a string", "lone-surrogate")


def loads_strict(raw):
    """Parse UTF-8 JSON bytes. Rejects a byte order mark, bad UTF-8, duplicate keys, NaN, infinities and numbers
    that overflow binary64, nesting deeper than MAX_DEPTH, integers too long to convert, and lone surrogates.
    Raises only StrictJsonError."""
    if raw.startswith(codecs.BOM_UTF8):
        raise StrictJsonError("byte order mark", "byte-order-mark")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StrictJsonError("not UTF-8: %s" % exc, "not-utf8")
    if _too_deep(text):
        raise StrictJsonError("nesting deeper than %d" % MAX_DEPTH)
    try:
        value = json.loads(text, object_pairs_hook=_no_duplicates, parse_constant=_reject_constant,
                           parse_float=_finite_float)
    except StrictJsonError:
        raise
    except (ValueError, RecursionError) as exc:  # JSONDecodeError, or an integer too long to convert
        raise StrictJsonError("invalid JSON: %s" % str(exc)[:200])
    _reject_lone_surrogates(value)
    return value


def load_strict(path):
    with open(path, "rb") as handle:
        return loads_strict(handle.read())


def canonicalize(value):
    """RFC 8785 bytes for a subset of JSON values; conformance/README.md ("Canonical form") states the subset.

    Inside the subset the output equals full RFC 8785: objects (members ordered by the UTF-16 code units of the
    name, section 3.2.3), arrays, strings (section 3.2.2.2 escapes), true, false, null, integers with magnitude
    at most 2**53 - 1, and integral floats in that range (written as their digits, -0.0 as 0), with no whitespace.
    Outside it, ValueError is raised instead of writing bytes: non-integral numbers and numbers beyond that range
    need the section 3.2.2.3 number serializer, which is not implemented because a manifest holds no such number.
    Lone surrogates are refused earlier, by loads_strict (I-JSON).
    """
    return _canon(value).encode("utf-8")


def _canon(value):
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        if abs(value) > MAX_SAFE_INT:
            raise ValueError("integer outside the exactly representable range")
        return str(value)
    if isinstance(value, float):
        # JSON has one number type and JSON Schema counts 76.0 as an integer, so a schema-valid manifest can hold
        # one. RFC 8785 writes an integral value in the safe range as plain digits, exactly like the integer.
        if value.is_integer() and abs(value) <= MAX_SAFE_INT:
            return str(int(value))
        raise ValueError("floats are not supported by this canonicalizer")
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(_canon(item) for item in value) + "]"
    if isinstance(value, dict):
        keys = sorted(value, key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + _canon(value[k]) for k in keys) + "}"
    raise ValueError("unsupported type: %s" % type(value).__name__)
