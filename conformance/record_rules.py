"""Rules of the scenario record contract (KOS-SIM-002) that JSON Schema cannot express (its section 8),
and the Motion float-millisecond conversion (its section 4)."""
from decimal import Decimal, localcontext

U64_MAX = 2 ** 64 - 1


def ms_to_ns(value):
    """Convert a Motion now_ms (binary64) to a decimal-string nanosecond value, or raise ValueError.

    The decimal form is the shortest round-trip digit string of the binary64 value. This relies on CPython's
    repr producing those digits (checked by tests on a fixed seeded sample; not an independent ECMAScript
    number serializer, and not a proof for every binary64 value); it is multiplied by 1,000,000 in exact decimal arithmetic and must be a whole
    number in 0..2^64-1. Negative zero is zero. Nothing is rounded.
    """
    if not isinstance(value, float):
        raise ValueError("a binary64 value is required")
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError("not finite")
    if value == 0:
        return "0"
    if value < 0:
        raise ValueError("negative")
    with localcontext() as ctx:
        ctx.prec = 80
        product = Decimal(repr(value)) * 1000000
        if product != product.to_integral_value():
            raise ValueError("not a whole number of nanoseconds")
        whole = int(product)
    if whole > U64_MAX:
        raise ValueError("beyond uint64")
    return str(whole)


def check_record(record):
    """Rule codes for a record that already passed the schema. Empty list means conforming."""
    codes = set()
    for key, seq_code, time_code, dup_code in (("inputs", "R_SEQUENCE_INPUTS", "R_TIME_ORDER_INPUTS", "R_DUPLICATE_INPUT_ID"),
                                               ("outputs", "R_SEQUENCE_OUTPUTS", "R_TIME_ORDER_OUTPUTS", "R_DUPLICATE_OUTPUT_ID")):
        entries = record[key]
        if [e["sequence"] for e in entries] != list(range(1, len(entries) + 1)):
            codes.add(seq_code)
        times = [int(e["at"]) for e in entries]
        if any(b < a for a, b in zip(times, times[1:])):
            codes.add(time_code)
        ids = [e["id"] for e in entries]
        if len(ids) != len(set(ids)):
            codes.add(dup_code)
    streams = [s["stream_id"] for s in record["seeds"]]
    if len(streams) != len(set(streams)):
        codes.add("R_DUPLICATE_STREAM_ID")
    input_ids = {e["id"] for e in record["inputs"]}
    for out in record["outputs"]:
        if any(ref not in input_ids for ref in out.get("caused_by", [])):
            codes.add("R_CAUSED_BY_UNKNOWN")
    return sorted(codes)
