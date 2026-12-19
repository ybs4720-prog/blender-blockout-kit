import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import make_viewer

try:
    import numpy as np
    from PIL import Image, ImageFilter
    import check_views, contact_sheet
    HAVE_IMG = True
except ImportError:
    HAVE_IMG = False


class Viewer(unittest.TestCase):
    def test_embeds_glb(self):
        with tempfile.TemporaryDirectory() as d:
            glb, out = os.path.join(d, "m.glb"), os.path.join(d, "v.html")
            with open(glb, "wb") as f:
                f.write(b"glTF" + bytes(20))
            self.assertEqual(make_viewer.build(glb, out, "a <b>"), 24)
            with open(out, encoding="utf-8") as f:
                page = f.read()
            self.assertIn("data:model/gltf-binary;base64,Z2xURg", page)
            self.assertIn("a &lt;b&gt;", page)

    def test_rejects_non_glb(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "m.glb")
            with open(p, "wb") as f:
                f.write(b"nope")
            with self.assertRaises(ValueError):
                make_viewer.build(p, os.path.join(d, "v.html"))


@unittest.skipUnless(HAVE_IMG, "numpy and Pillow not installed")
class Images(unittest.TestCase):
    def make(self, d, name, size=1024, subject=0.8, blur=0):
        rng = np.random.default_rng(1)
        a = np.full((size, size, 3), 255, np.uint8)
        s = int(size * subject)
        o = (size - s) // 2
        a[o:o + s, o:o + s] = rng.integers(0, 200, (s, s, 3), dtype=np.uint8)
        im = Image.fromarray(a)
        if blur:
            im = im.filter(ImageFilter.GaussianBlur(blur))
        p = os.path.join(d, name)
        im.save(p)
        return p

    def levels(self, p, **kw):
        return [k for k, _ in check_views.check(p, **kw)[2]]

    def test_good_image(self):
        with tempfile.TemporaryDirectory() as d:
            fill, detail, out = check_views.check(self.make(d, "front.png"))
            self.assertEqual(out, [])
            self.assertAlmostEqual(fill, 0.8, places=2)

    def test_small_subject_fails(self):
        with tempfile.TemporaryDirectory() as d:
            msgs = check_views.check(self.make(d, "front.png", subject=0.4))[2]
            self.assertTrue(any("fills" in m for _, m in msgs))

    def test_small_image_fails(self):
        with tempfile.TemporaryDirectory() as d:
            msgs = check_views.check(self.make(d, "front.png", size=512))[2]
            self.assertTrue(any("shorter side" in m for _, m in msgs))

    def test_blurry_fails(self):
        with tempfile.TemporaryDirectory() as d:
            msgs = check_views.check(self.make(d, "front.png", blur=6))[2]
            self.assertTrue(any("blurry" in m for _, m in msgs))

    def test_contact_sheet_size(self):
        with tempfile.TemporaryDirectory() as d:
            ps = [self.make(d, f"{n}.png", size=64) for n in ("a", "b", "c")]
            out = os.path.join(d, "sheet.png")
            self.assertEqual(contact_sheet.sheet(ps, out, cols=2, height=100), (200, 200))
            self.assertTrue(os.path.isfile(out))


if __name__ == "__main__":
    unittest.main()
