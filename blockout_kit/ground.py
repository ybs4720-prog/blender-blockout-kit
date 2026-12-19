"""Ground-contact check for a character built from separate parts.

Pure Python (no bpy), so it can be unit tested outside Blender.

Input: {part name: ((min_x, min_y, min_z), (max_x, max_y, max_z))} in world space,
with the floor at z = 0.

Three kinds of error are reported:
  below_floor     a part goes through the floor (min z < -tol)
  feet_off_floor  a part whose name starts with a foot prefix does not rest on z = 0
  floating        a part that is not connected to the floor through any chain of
                  touching bounding boxes

Limit: this works on bounding boxes. Two parts whose boxes overlap but whose
surfaces do not actually meet are not caught; look at the renders for that.
"""

TOL = 1e-4   # metres
PAD = 0.002  # boxes closer than this count as touching


def touching(a, b, pad=PAD):
    (alo, ahi), (blo, bhi) = a, b
    return all(alo[i] - pad <= bhi[i] and blo[i] - pad <= ahi[i] for i in range(3))


def check(boxes, feet_prefixes=("foot",), tol=TOL, pad=PAD):
    """Return a JSON-serialisable report. report["pass"] is True when errors == 0."""
    feet_prefixes = tuple(feet_prefixes)
    below = [(n, round(lo[2], 5)) for n, (lo, hi) in boxes.items() if lo[2] < -tol]
    feet = [(n, round(lo[2], 5)) for n, (lo, hi) in boxes.items()
            if feet_prefixes and n.startswith(feet_prefixes) and abs(lo[2]) > tol]

    grounded = {n for n, (lo, hi) in boxes.items() if abs(lo[2]) <= tol}
    grew = True
    while grew:
        grew = False
        for n in boxes:
            if n not in grounded and any(touching(boxes[n], boxes[m], pad) for m in grounded):
                grounded.add(n)
                grew = True
    floating = sorted(set(boxes) - grounded)

    report = {
        "tolerance_m": tol,
        "below_floor": sorted(below),
        "feet_off_floor": sorted(feet),
        "floating": floating,
        "min_z": round(min((lo[2] for lo, hi in boxes.values()), default=0.0), 5),
        "height_m": round(max((hi[2] for lo, hi in boxes.values()), default=0.0), 4),
        "parts": len(boxes),
    }
    report["errors"] = len(below) + len(feet) + len(floating)
    report["pass"] = report["errors"] == 0
    return report
