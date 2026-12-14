import json
import unittest
from pathlib import Path

PYTHON_DIR = Path(__file__).resolve().parents[1]


class TestSGXBld1Configuration(unittest.TestCase):

    def load_json(self, relative_path):
        path = PYTHON_DIR / relative_path
        with path.open(encoding="utf-8") as f:
            return json.load(f)

    def test_decoder_configuration(self):
        config = self.load_json("decoder/sgx_bld1.json")

        self.assertEqual(config["device"], "SGX-BLD1")
        self.assertEqual(config["can"]["id"], 598)
        self.assertEqual(config["can"]["interface"], "can0")

        expected_signals = {
            "temperature",
            "hydrogen",
            "voltage",
            "humidity",
            "roll_counter",
        }
        self.assertEqual(set(config["signals"]), expected_signals)

    def test_general_configuration(self):
        config = self.load_json("config/sgx_bld1.json")

        self.assertEqual(config["sensor"]["name"], "SGX-BLD1")
        self.assertEqual(config["sensor"]["can_id"], "0x256")
        self.assertEqual(config["epics"]["prefix"], "SGX:BLD1")


if __name__ == "__main__":
    unittest.main()
