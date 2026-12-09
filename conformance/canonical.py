"""Strict JSON loading and the RFC 8785 canonical form for the value types a manifest can hold."""
import codecs
import json

MAX_SAFE_INT = 2 ** 53 - 1


class StrictJsonError(ValueError):
    """Carries a stable machine code: duplicate-key, non-finite, byte-order-mark, not-utf8, invalid-json."""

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


def loads_strict(raw):
    """Parse UTF-8 JSON bytes. Rejects a byte order mark, bad UTF-8, duplicate keys, NaN and infinities."""
    if raw.startswith(codecs.BOM_UTF8):
        raise StrictJsonError("byte order mark", "byte-order-mark")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StrictJsonError("not UTF-8: %s" % exc, "not-utf8")
    try:
        return json.loads(text, object_pairs_hook=_no_duplicates, parse_constant=_reject_constant)
    except json.JSONDecodeError as exc:
        raise StrictJsonError("invalid JSON: %s" % exc)


def load_strict(path):
    with open(path, "rb") as handle:
        return loads_strict(handle.read())


def canonicalize(value):
    """RFC 8785 bytes for objects, arrays, strings, integers, booleans and null.

    Floats are rejected: a manifest contains none, and a full number serializer is not needed here.
    Object members are ordered by UTF-16 code units of the key, as the RFC requires.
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
        raise ValueError("floats are not supported by this canonicalizer")
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(_canon(item) for item in value) + "]"
    if isinstance(value, dict):
        keys = sorted(value, key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + _canon(value[k]) for k in keys) + "}"
    raise ValueError("unsupported type: %s" % type(value).__name__)
