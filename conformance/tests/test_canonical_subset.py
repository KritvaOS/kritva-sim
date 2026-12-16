"""The RFC 8785 subset that conformance/canonical.py implements, pinned by tests (KCI-SIM-06).

conformance/README.md ("Canonical form") states the subset. In it the output must equal full RFC 8785; outside
it canonicalize() raises ValueError rather than write bytes a full implementation would not write."""
import unittest

from conformance.canonical import MAX_SAFE_INT, StrictJsonError, canonicalize, loads_strict

ESC = "\\"  # one backslash, as it appears inside a JSON string
U = ESC + "u"


class InsideTheSubset(unittest.TestCase):
    def test_rfc8785_string_and_literal_example_without_numbers(self):
        # RFC 8785 section 3.2.2 input with its "numbers" member left out (non-integral numbers are outside
        # the subset). Escapes: euro sign, U+000F, newline, B, quotation mark, reverse solidus, solidus.
        source = ('{"string": "' + U + '20ac$' + U + '000F' + U + "000aA'" + U + '0042' + U + '0022' + U
                  + '005c' + ESC + ESC + ESC + '"' + ESC + '/", "literals": [null, true, false]}')
        expected = ('{"literals":[null,true,false],"string":"\N{EURO SIGN}$' + U + '000f' + ESC + "nA'B"
                    + ESC + '"' + ESC + ESC + ESC + ESC + ESC + '"/"}')
        self.assertEqual(canonicalize(loads_strict(source.encode("utf-8"))), expected.encode("utf-8"))

    def test_rfc8785_property_sorting_example(self):
        # RFC 8785 section 3.2.3: members ordered by the UTF-16 code units of their names, so U+1F600
        # (surrogates D83D DE00) sorts before U+FB33.
        names = ["\N{EURO SIGN}", "\r", "\N{HEBREW LETTER DALET WITH DAGESH}", "1", "\N{GRINNING FACE}", "\x80",
                 "\N{LATIN SMALL LETTER O WITH DIAERESIS}"]
        written = [ESC + "r", "1", "\x80", "\N{LATIN SMALL LETTER O WITH DIAERESIS}", "\N{EURO SIGN}",
                   "\N{GRINNING FACE}", "\N{HEBREW LETTER DALET WITH DAGESH}"]
        expected = "{" + ",".join('"%s":0' % name for name in written) + "}"
        self.assertEqual(canonicalize({name: 0 for name in names}), expected.encode("utf-8"))

    def test_control_characters_use_short_or_lower_case_escapes(self):
        value = "\x08\x09\x0a\x0c\x0d\x00\x1f\x7f\N{LINE SEPARATOR}"
        expected = ('"' + ESC + "b" + ESC + "t" + ESC + "n" + ESC + "f" + ESC + "r" + U + "0000" + U + "001f"
                    + "\x7f\N{LINE SEPARATOR}" + '"')
        self.assertEqual(canonicalize(value), expected.encode("utf-8"))

    def test_integers_in_the_safe_range_and_integral_floats_are_plain_digits(self):
        self.assertEqual(canonicalize([0, -1, MAX_SAFE_INT, -MAX_SAFE_INT]),
                         b"[0,-1,9007199254740991,-9007199254740991]")
        self.assertEqual(canonicalize([76.0, -0.0, float(MAX_SAFE_INT)]), b"[76,0,9007199254740991]")

    def test_no_whitespace_and_nested_values(self):
        self.assertEqual(canonicalize({"b": [{"d": None, "c": True}], "a": {}}), b'{"a":{},"b":[{"c":true,"d":null}]}')


class OutsideTheSubset(unittest.TestCase):
    def test_non_integral_numbers_are_refused(self):
        for value in (1.5, -0.25, 1e-7, 4.5e15 + 0.5):
            with self.assertRaises(ValueError, msg=repr(value)):
                canonicalize({"a": value})

    def test_numbers_beyond_the_safe_integer_range_are_refused(self):
        for value in (MAX_SAFE_INT + 1, -(MAX_SAFE_INT + 1), 10 ** 30, float(2 ** 53), 1e300):
            with self.assertRaises(ValueError, msg=repr(value)):
                canonicalize([value])

    def test_lone_surrogates_never_reach_the_canonicalizer(self):
        # I-JSON (RFC 7493), which RFC 8785 requires, has no lone surrogates; the loader refuses them.
        with self.assertRaises(StrictJsonError):
            loads_strict(('{"a": "' + U + 'd800"}').encode("ascii"))


if __name__ == "__main__":
    unittest.main()
