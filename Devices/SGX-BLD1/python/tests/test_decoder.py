import json
import sys
import unittest
from pathlib import Path

PYTHON_DIR = Path(__file__).resolve().parents[1]
DECODER_DIR = PYTHON_DIR / "decoder"

sys.path.insert(0, str(DECODER_DIR))

from sgx_bld1_decode import decode_frame


with (DECODER_DIR / "sgx_bld1.json").open(encoding="utf-8") as f:
    CONFIG = json.load(f)


class TestSGXBld1Decoder(unittest.TestCase):

    def test_decode_valid_frame(self):
        payload = bytes([100, 0, 1, 244, 120, 80, 7, 0])

        result = decode_frame(payload, CONFIG["signals"])

        self.assertEqual(result["temperature"], 45)
        self.assertEqual(result["hydrogen"], 5.0)
        self.assertEqual(result["voltage"], 12.0)
        self.assertEqual(result["humidity"], 40.0)
        self.assertEqual(result["roll_counter"], 7)

    def test_reject_short_frame(self):
        payload = bytes([100, 0, 1, 244])

        with self.assertRaises(ValueError):
            decode_frame(payload, CONFIG["signals"])


if __name__ == "__main__":
    unittest.main()
