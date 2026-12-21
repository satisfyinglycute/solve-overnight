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

class OfflineChecks(unittest.TestCase):
    def test_math_audit(self):
        from verify import replay
        d = dict(kind="audit", index=0, answer=1,
                 submission=dict(challenge="cover-3-2-2", candidate=[[1,2],[1,3],[2,3]]))
        self.assertIn("answer = 1", replay(d))
        with self.assertRaises(ValueError):
            replay(dict(d,answer=0,verified=True))
        with self.assertRaises(ValueError):
            replay(dict(d,index=-1))

    def test_duplicate_field(self):
        from verify import unique
        with self.assertRaises(ValueError):
            json.loads('{"score":1,"score":2}', object_pairs_hook=unique)

    def test_tours(self):
        from verify import replay
        m = dict(stops=[[0,0],[3,4],[3,0],[0,4]],route=[0,1,2,3],starter=22,optimal=14)
        d = dict(track="world-cup",maps=[m]*3,routes=[[0,2,1,3]]*3,distances=[14]*3,points=3000)
        self.assertIn("3000 / 3000", replay(d))
        with self.assertRaises(ValueError):
            replay(dict(d,points=2999))
        with self.assertRaises(ValueError):
            replay(dict(d,routes=[[0,0,1,3]]*3))
        m.update(starter=18,lower=14)
        self.assertIn("3000 / 3000",replay(dict(d,track="league")))

    def test_fixed_inputs(self):
        from verify import replay
        with self.assertRaisesRegex(ValueError, "inputs"):
            replay(dict(submission=dict(challenge="loop-01",candidate=[list(range(8))]),
                        score=0,data={"stops":[[0,0]]*8}))

    def test_false_scaled_sum(self):
        from verify import replay
        d=json.loads(Path("examples/circles.json").read_text())
        with self.assertRaises(ValueError):
            replay(dict(d,score=0))

    def test_cube(self):
        from verify import replay
        d=dict(submission=dict(challenge="sightlines",candidate=[[0,0,0],[1,1,1]]),score=2)
        self.assertIn("Score = 2",replay(d))
        d["submission"]["candidate"].append([4,4,4])
        with self.assertRaises(ValueError):
            replay(dict(d,score=3))
