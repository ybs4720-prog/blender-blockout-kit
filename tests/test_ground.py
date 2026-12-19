import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from blockout_kit import ground


def b(x, y, z, X, Y, Z):
    return ((x, y, z), (X, Y, Z))


GOOD = {
    "foot_L": b(0.0, 0, 0.0, 0.1, 0.1, 0.06),
    "foot_R": b(-0.1, 0, 0.0, 0.0, 0.1, 0.06),
    "leg_L": b(0.02, 0.02, 0.05, 0.08, 0.08, 0.5),
    "torso": b(-0.1, 0, 0.49, 0.1, 0.1, 0.9),
    "head": b(-0.1, 0, 0.9, 0.1, 0.1, 1.2),
}


class Ground(unittest.TestCase):
    def test_good_model_passes(self):
        r = ground.check(GOOD)
        self.assertTrue(r["pass"])
        self.assertEqual((r["errors"], r["parts"], r["min_z"], r["height_m"]), (0, 5, 0.0, 1.2))

    def test_floating_part(self):
        r = ground.check({**GOOD, "hat": b(-0.05, 0, 1.3, 0.05, 0.1, 1.4)})
        self.assertEqual(r["floating"], ["hat"])
        self.assertEqual(r["errors"], 1)
        self.assertFalse(r["pass"])

    def test_floating_spreads_to_parts_attached_only_to_it(self):
        r = ground.check({**GOOD, "hat": b(-0.05, 0, 1.3, 0.05, 0.1, 1.4), "feather": b(0, 0, 1.4, 0.01, 0.01, 1.5)})
        self.assertEqual(r["floating"], ["feather", "hat"])

    def test_small_gap_within_pad_counts_as_touching(self):
        r = ground.check({**GOOD, "hat": b(-0.05, 0, 1.2015, 0.05, 0.1, 1.3)})
        self.assertTrue(r["pass"])

    def test_below_floor(self):
        r = ground.check({**GOOD, "foot_L": b(0.0, 0, -0.01, 0.1, 0.1, 0.06)})
        self.assertEqual(r["below_floor"], [("foot_L", -0.01)])
        self.assertEqual(r["feet_off_floor"], [("foot_L", -0.01)])
        self.assertEqual(r["min_z"], -0.01)

    def test_foot_hovering(self):
        boxes = {**GOOD, "foot_R": b(-0.1, 0, 0.003, 0.0, 0.1, 0.06)}
        r = ground.check(boxes)
        self.assertEqual(r["feet_off_floor"], [("foot_R", 0.003)])
        self.assertEqual(r["floating"], [])      # still linked through the other foot's box
        self.assertFalse(r["pass"])

    def test_custom_feet_prefix(self):
        boxes = {"boot_L": b(0, 0, 0.02, 0.1, 0.1, 0.2), "base": b(0, 0, 0, 0.1, 0.1, 0.02)}
        self.assertTrue(ground.check(boxes)["pass"])
        self.assertFalse(ground.check(boxes, feet_prefixes=("boot",))["pass"])

    def test_nothing_on_floor_means_everything_floats(self):
        r = ground.check({"a": b(0, 0, 1, 1, 1, 2), "b": b(0, 0, 2, 1, 1, 3)})
        self.assertEqual(r["floating"], ["a", "b"])

    def test_empty(self):
        self.assertTrue(ground.check({})["pass"])


if __name__ == "__main__":
    unittest.main()
