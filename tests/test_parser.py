import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from edi_transformer.parser import tokenize, parse_envelope
from edi_transformer.errors import EDIParseError

SAMPLE_214 = open(
    os.path.join(os.path.dirname(__file__), "../samples/sample_214.edi")
).read()


class TestTokenize(unittest.TestCase):
    def test_returns_segments_and_sub_sep(self):
        segments, sub_sep = tokenize(SAMPLE_214)
        self.assertIsInstance(segments, list)
        self.assertIsInstance(sub_sep, str)
        self.assertEqual(sub_sep, ":")

    def test_first_segment_is_isa(self):
        segments, _ = tokenize(SAMPLE_214)
        self.assertEqual(segments[0][0], "ISA")

    def test_segment_count(self):
        segments, _ = tokenize(SAMPLE_214)
        ids = [s[0] for s in segments]
        self.assertIn("ST", ids)
        self.assertIn("GS", ids)
        self.assertIn("IEA", ids)

    def test_raises_on_short_input(self):
        with self.assertRaises(EDIParseError):
            tokenize("ISA*short")

    def test_raises_on_non_isa_start(self):
        with self.assertRaises(EDIParseError):
            tokenize("X" * 110)


class TestParseEnvelope(unittest.TestCase):
    def setUp(self):
        self.segments, _ = tokenize(SAMPLE_214)

    def test_sender_id(self):
        env = parse_envelope(self.segments)
        self.assertIn("CARRIER", env.sender_id)

    def test_receiver_id(self):
        env = parse_envelope(self.segments)
        self.assertIn("SHIPPER", env.receiver_id)

    def test_interchange_date_format(self):
        env = parse_envelope(self.segments)
        self.assertRegex(env.interchange_date, r"\d{4}-\d{2}-\d{2}")

    def test_interchange_time_format(self):
        env = parse_envelope(self.segments)
        self.assertRegex(env.interchange_time, r"\d{2}:\d{2}")

    def test_functional_group(self):
        env = parse_envelope(self.segments)
        self.assertEqual(env.functional_group, "QM")


if __name__ == "__main__":
    unittest.main()
