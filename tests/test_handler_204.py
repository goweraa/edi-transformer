import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from edi_transformer.parser import tokenize, parse_envelope
from edi_transformer.handlers.handler_204 import Handler204

SAMPLE = open(os.path.join(os.path.dirname(__file__), "../samples/sample_204.edi")).read()


class TestHandler204(unittest.TestCase):
    def setUp(self):
        segments, sub_sep = tokenize(SAMPLE)
        envelope = parse_envelope(segments)
        self.result = Handler204().transform(segments, envelope, sub_sep)

    def test_transaction_type(self):
        self.assertEqual(self.result["transaction_type"], "204")

    def test_scac(self):
        self.assertEqual(self.result["scac"], "CRTR")

    def test_shipment_id(self):
        self.assertEqual(self.result["shipment_id"], "LOAD-20230601-001")

    def test_weight_value(self):
        self.assertEqual(self.result["weight"]["value"], 42000)

    def test_weight_unit(self):
        self.assertEqual(self.result["weight"]["unit"], "LB")

    def test_references(self):
        bol = next((r for r in self.result["references"] if r["qualifier"] == "BM"), None)
        self.assertIsNotNone(bol)
        self.assertEqual(bol["value"], "BOL123456")

    def test_stops_count(self):
        self.assertEqual(len(self.result["stops"]), 2)

    def test_first_stop_is_pickup(self):
        self.assertEqual(self.result["stops"][0]["type_code"], "LD")
        self.assertEqual(self.result["stops"][0]["type_label"], "Pickup")

    def test_second_stop_is_delivery(self):
        self.assertEqual(self.result["stops"][1]["type_code"], "UL")
        self.assertEqual(self.result["stops"][1]["type_label"], "Delivery")

    def test_first_stop_has_order(self):
        orders = self.result["stops"][0]["orders"]
        self.assertEqual(len(orders), 1)
        self.assertEqual(orders[0]["order_id"], "ORD-001")
        self.assertEqual(orders[0]["quantity"], 24)

    def test_first_stop_party(self):
        parties = self.result["stops"][0]["parties"]
        self.assertEqual(len(parties), 1)
        self.assertEqual(parties[0]["role_label"], "Ship From")

    def test_second_stop_party(self):
        parties = self.result["stops"][1]["parties"]
        self.assertEqual(len(parties), 1)
        self.assertEqual(parties[0]["role_label"], "Ship To")


if __name__ == "__main__":
    unittest.main()
