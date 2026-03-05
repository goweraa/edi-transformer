import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from edi_transformer.parser import tokenize
from edi_transformer.detector import detect_transaction_type
from edi_transformer.errors import UnknownTransactionError

SAMPLE_214 = open(os.path.join(os.path.dirname(__file__), "../samples/sample_214.edi")).read()
SAMPLE_204 = open(os.path.join(os.path.dirname(__file__), "../samples/sample_204.edi")).read()
SAMPLE_990 = open(os.path.join(os.path.dirname(__file__), "../samples/sample_990.edi")).read()


class TestDetectTransactionType(unittest.TestCase):
    def test_detects_214(self):
        segments, _ = tokenize(SAMPLE_214)
        self.assertEqual(detect_transaction_type(segments), "214")

    def test_detects_204(self):
        segments, _ = tokenize(SAMPLE_204)
        self.assertEqual(detect_transaction_type(segments), "204")

    def test_detects_990(self):
        segments, _ = tokenize(SAMPLE_990)
        self.assertEqual(detect_transaction_type(segments), "990")

    def test_raises_when_no_st(self):
        # Segments with no ST
        segments = [["ISA", "00"], ["GS", "QM"]]
        with self.assertRaises(UnknownTransactionError):
            detect_transaction_type(segments)


if __name__ == "__main__":
    unittest.main()
