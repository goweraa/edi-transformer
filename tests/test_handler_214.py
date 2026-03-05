import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from edi_transformer.parser import tokenize, parse_envelope
from edi_transformer.handlers.handler_214 import Handler214

SAMPLE = open(os.path.join(os.path.dirname(__file__), "../samples/sample_214.edi")).read()


class TestHandler214(unittest.TestCase):
    def setUp(self):
        segments, sub_sep = tokenize(SAMPLE)
        envelope = parse_envelope(segments)
        self.result = Handler214().transform(segments, envelope, sub_sep)

    def test_transaction_type(self):
        self.assertEqual(self.result["transaction_type"], "214")

    def test_status_code(self):
        self.assertEqual(self.result["status"]["code"], "X3")

    def test_status_label(self):
        self.assertEqual(self.result["status"]["label"], "Delivered")

    def test_status_date(self):
        self.assertEqual(self.result["status"]["date"], "2023-06-03")

    def test_status_time(self):
        self.assertEqual(self.result["status"]["time"], "14:30")

    def test_location_city(self):
        self.assertEqual(self.result["location"]["city"], "Indianapolis")

    def test_location_state(self):
        self.assertEqual(self.result["location"]["state"], "IN")

    def test_references_count(self):
        self.assertGreaterEqual(len(self.result["references"]), 1)

    def test_bol_reference(self):
        bol = next((r for r in self.result["references"] if r["qualifier"] == "BM"), None)
        self.assertIsNotNone(bol)
        self.assertEqual(bol["label"], "Bill of Lading")
        self.assertEqual(bol["value"], "BOL123456")

    def test_parties_count(self):
        self.assertEqual(len(self.result["parties"]), 2)

    def test_shipper_party(self):
        shipper = next((p for p in self.result["parties"] if p["role_code"] == "SH"), None)
        self.assertIsNotNone(shipper)
        self.assertEqual(shipper["role_label"], "Shipper")
        self.assertEqual(shipper["name"], "Acme Corp")
        self.assertEqual(shipper["city"], "Chicago")
        self.assertEqual(shipper["state"], "IL")

    def test_consignee_party(self):
        consignee = next((p for p in self.result["parties"] if p["role_code"] == "CN"), None)
        self.assertIsNotNone(consignee)
        self.assertEqual(consignee["role_label"], "Consignee")
        self.assertEqual(consignee["city"], "Indianapolis")

    def test_envelope_sender(self):
        self.assertIn("CARRIER", self.result["envelope"]["sender_id"])

    def test_dates(self):
        self.assertGreaterEqual(len(self.result["dates"]), 1)


if __name__ == "__main__":
    unittest.main()
