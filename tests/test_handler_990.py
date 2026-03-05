import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from edi_transformer.parser import tokenize, parse_envelope
from edi_transformer.handlers.handler_990 import Handler990

SAMPLE = open(os.path.join(os.path.dirname(__file__), "../samples/sample_990.edi")).read()


class TestHandler990(unittest.TestCase):
    def setUp(self):
        segments, sub_sep = tokenize(SAMPLE)
        envelope = parse_envelope(segments)
        self.result = Handler990().transform(segments, envelope, sub_sep)

    def test_transaction_type(self):
        self.assertEqual(self.result["transaction_type"], "990")

    def test_action_code(self):
        self.assertEqual(self.result["response"]["action_code"], "A")

    def test_action_label(self):
        self.assertEqual(self.result["response"]["action_label"], "Accepted")

    def test_scac(self):
        self.assertEqual(self.result["response"]["scac"], "CRTR")

    def test_tender_reference(self):
        self.assertEqual(self.result["response"]["tender_reference"], "LOAD-20230601-001")

    def test_references(self):
        bol = next((r for r in self.result["references"] if r["qualifier"] == "BM"), None)
        self.assertIsNotNone(bol)
        self.assertEqual(bol["label"], "Bill of Lading")

    def test_no_stops(self):
        self.assertEqual(len(self.result["stops"]), 0)


if __name__ == "__main__":
    unittest.main()
