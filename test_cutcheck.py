"""Run from a clean unpack with python3 -I -B test_cutcheck.py."""
import platform, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cutcheck as c


class Tests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)

    def test_time(self):
        self.assertEqual(c.clock(61.125), "00:01:01,125")

    def test_escape(self):
        p = self.root/"job.json"
        c.write(p,dict(fps=24,shots=[dict(video="../outside.mp4",frames=1)]))
        with self.assertRaises(ValueError):
            c.preflight(p)

    def test_no_overwrite(self):
        p = self.root/"job.json"
        c.write(p,{"a":1})
        with self.assertRaises(FileExistsError):
            c.write(p,{"a":2})

    def test_smoke(self):
        # Synthetic frames and non-musical test noise only.
        c.run(*c.FF,"-loglevel","error","-f","lavfi","-i","testsrc2=size=704x1248:rate=24",
              "-f","lavfi","-i","anoisesrc=color=pink:amplitude=0.12:sample_rate=48000:seed=22",
              "-t",2,"-c:v","libx264","-threads",2,"-pix_fmt","yuv420p","-c:a","aac",self.root/"a.mp4")
        job=self.root/"job.json"
        doc=dict(fps=24,shots=[dict(video="a.mp4",frames=24,captions=[[1,22,"One"]]),
                               dict(video="a.mp4",start=24,frames=24,captions=[[0,23,"Two"]])])
        c.write(job,doc)
        preview=self.root/"preview"
        r=c.build(job,preview)
        self.assertFalse(r["errors"])
        self.assertTrue((preview/"cut000_1.jpg").is_file())
        self.assertTrue(r["encoding"]["faststart"])
        self.assertFalse(r["publish"])
        for name in ("cut000_0.jpg", "cut000_1.jpg", "review.html"):
            self.assertGreater((preview/name).stat().st_size, 0)
        subtitles = (preview/"master.srt").read_text("utf8")
        self.assertIn("00:00:00,042 --> 00:00:00,917\nOne", subtitles)
        self.assertIn("00:00:01,000 --> 00:00:01,958\nTwo", subtitles)
        final = self.root/"final"
        result = c.build(job, final, preview)
        self.assertEqual(result["size"], [1080, 1920])
        self.assertEqual(result["errors"], [])
        self.assertEqual((final/"master.srt").read_text("utf8"), subtitles)
        check = self.root/"recheck"
        check.mkdir()
        report = c.audit(final/"master.mp4", check, (48, 24, 1080))
        self.assertEqual(report["sha256"], result["sha256"])
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["review"], [])
        self.assertEqual(report["status"], "REVIEW")
        print("E2E", platform.system(), platform.release(), platform.python_version(),
              "1080x1920 48 frames 24 fps", report["sha256"], flush=True)
        doc["gain_db"]=-1
        c.write(self.root/"changed.json",doc)
        with self.assertRaisesRegex(ValueError,"changed"):
            c.build(self.root/"changed.json",self.root/"refused",preview)
        doc["shots"][0]["captions"]=[[0,19,"a"],[18,21,"b"]]
        c.write(self.root/"bad.json",doc)
        with self.assertRaisesRegex(ValueError,"Caption"):
            c.preflight(self.root/"bad.json")


if __name__ == "__main__":
    unittest.main()
