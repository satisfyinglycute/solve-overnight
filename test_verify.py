import json
import unittest
from pathlib import Path
from verify import verify

class CheckReceipt(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((Path(__file__).parent/"examples/circles.json").read_text())
    def test_replay(self):
        self.assertEqual(verify(self.data), self.data["unitScore"])
    def test_overlap(self):
        rows=self.data["submission"]["candidate"]
        rows[0]=rows[1]
        with self.assertRaisesRegex(ValueError, "overlap"):
            verify(self.data)
    def test_wrong_score(self):
        self.data["unitScore"]="2"
        with self.assertRaisesRegex(ValueError,"score"):
            verify(self.data)
    def test_legacy(self):
        self.assertEqual(verify(json.loads(Path("examples/starter.json").read_text())), "2.54")
    def test_boundary(self):
        self.data["submission"]["candidate"][0][0]="0"
        with self.assertRaisesRegex(ValueError,"outside"):
            verify(self.data)
