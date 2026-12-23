import io, json, random, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import portalpass as pp
from PIL import Image

def noisy(path, w=900, h=1200):
    rnd = random.Random(42)
    img = Image.new("RGB", (w, h))
    img.putdata([(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)) for _ in range(w*h)])
    img.save(path, quality=95)
    return path

class PortalPassTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.photo = noisy(self.dir / "photo.jpg")
    def test_exact_pixels_and_ceiling(self):
        out = self.dir / "out.jpg"
        r = pp.process(self.photo, out, "square-profile", dict(pp.PRESETS["square-profile"]))
        self.assertTrue(r.passed); self.assertEqual((r.width, r.height), (400, 400))
        self.assertLessEqual(out.stat().st_size, 100*1024)
        with Image.open(out) as im: self.assertEqual(im.size, (400, 400))
    def test_strict_20kb(self):
        r = pp.process(self.photo, self.dir/"o.jpg", "strict-20kb", dict(pp.PRESETS["strict-20kb"]))
        self.assertTrue(r.passed); self.assertLessEqual(r.size_kb, 20)
    def test_signature_whitening(self):
        sig = Image.new("RGB", (800, 300), (210, 205, 190))
        for x in range(100, 700):
            for y in range(140, 160): sig.putpixel((x, y), (20, 20, 60))
        p = self.dir/"sig.jpg"; sig.save(p)
        out = self.dir/"sig-out.jpg"
        r = pp.process(p, out, "signature", dict(pp.PRESETS["signature"]))
        self.assertTrue(r.passed)
        with Image.open(out) as im:
            self.assertEqual(im.size, (300, 80))
            self.assertGreater(im.getpixel((5, 5))[0], 230)  # paper near white
    def test_check_detects_wrong_size(self):
        r = pp.check(self.photo, "square-profile", dict(pp.PRESETS["square-profile"]))
        self.assertFalse(r.passed); self.assertIn("pixels", r.detail)
    def test_check_passes_ready_file(self):
        out = self.dir/"ready.jpg"
        pp.process(self.photo, out, "square-profile", dict(pp.PRESETS["square-profile"]))
        self.assertTrue(pp.check(out, "square-profile", dict(pp.PRESETS["square-profile"])).passed)
    def test_no_junk_padding_for_floor(self):
        spec = dict(width=200, height=200, max_kb=500, min_kb=400, fmt="JPEG", mode="crop")
        r = pp.process(self.photo, self.dir/"o.jpg", "custom", spec)
        self.assertFalse(r.passed); self.assertIn("no junk padding", r.detail)
    def test_exif_stripped(self):
        out = self.dir/"o.jpg"
        pp.process(self.photo, out, "avatar", dict(pp.PRESETS["avatar"]))
        with Image.open(out) as im: self.assertEqual(len(im.getexif()), 0)
    def test_png_avatar(self):
        out = self.dir/"o.png"
        r = pp.process(self.photo, out, "avatar", dict(pp.PRESETS["avatar"]))
        self.assertEqual(out.suffix, ".png")
        with Image.open(out) as im: self.assertEqual(im.format, "PNG")
    def test_batch_cli_json(self):
        batch = self.dir/"in"; batch.mkdir()
        noisy(batch/"a.jpg", 300, 300); noisy(batch/"b.jpg", 300, 300)
        res = subprocess.run([sys.executable, str(Path(pp.__file__)), "batch", str(batch),
                              "--preset", "square-profile", "--json"],
                             capture_output=True, text=True)
        data = json.loads(res.stdout)
        self.assertEqual(len(data), 2); self.assertTrue(all(d["passed"] for d in data))
    def test_presets_cli(self):
        res = subprocess.run([sys.executable, str(Path(pp.__file__)), "presets"],
                             capture_output=True, text=True)
        self.assertIn("passport-photo", res.stdout); self.assertEqual(res.returncode, 0)
    def test_custom_spec_cli(self):
        out = self.dir/"c.jpg"
        res = subprocess.run([sys.executable, str(Path(pp.__file__)), "fit", str(self.photo),
                              "--width", "300", "--height", "400", "--max-kb", "50",
                              "--out", str(out)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        with Image.open(out) as im: self.assertEqual(im.size, (300, 400))
        self.assertLessEqual(out.stat().st_size, 50*1024)

if __name__ == "__main__":
    unittest.main()
