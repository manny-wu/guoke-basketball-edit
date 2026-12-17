import sys
import unittest
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from edit import groups, ff, probe
from design import transition
from scan import scan


class Editor(unittest.TestCase):
    def test_merge_and_group(self):
        events = [
            dict(src=0, t=t, player=p)
            for t, p in [(6, "A"), (10, "B"), (22, "B"), (29.5, "A")]
        ]
        result = groups(events, [(30, True, False)])
        self.assertEqual(
            [(i, j) for _, i, j, _ in result], [(1, 12), (24.5, 30), (17, 24)]
        )
        self.assertEqual(len(result[0][3]), 2)

    def test_multiple_inputs(self):
        hits = [dict(src=i, t=1, player="x") for i in [0, 1]]
        windows = groups(hits, [(8, False, False)] * 2)
        self.assertEqual([g[:3] for g in windows], [[0, 0, 3], [1, 0, 3]])

    def test_invalid_timestamp(self):
        with self.assertRaises(ValueError):
            groups([dict(src=0, t=12, player="A")], [(10, True, False)])

    def test_invalid_source(self):
        with self.assertRaises(ValueError):
            groups([dict(src=2, t=4, player="A")], [(10, True, False)])

    def test_rank(self):
        for k in (0, 9):
            self.assertEqual(next(transition(k)).shape, (1080, 1920, 3))

    def test_empty_court(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "blank.mp4"
            ff(
                "-f",
                "lavfi",
                "-i",
                "color=black:s=320x180:r=30",
                "-t",
                "1",
                "-c:v",
                "libx264",
                path,
            )
            self.assertFalse(probe(path)[1])
            dest = Path(d) / "scan"
            scan(path, dest, 0.5, 0.5, 0.08, 0, 1)
            self.assertEqual((dest / "candidates.json").read_text(), "[]")
