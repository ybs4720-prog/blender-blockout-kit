---
name: blender-blockout
description: Build a low-poly character blockout in Blender from a turnaround sheet using a re-runnable Python script, gate it with a ground-contact check, review four orthographic renders, then export a GLB and a 360° HTML viewer. Use when asked for a quick 3D blockout, a proportion study from a front/side/back sheet, or a GLB preview of a simple character.
---

# Blender blockout: reference sheet -> primitives -> check -> 4-view review -> GLB

## Rules

- Write the acceptance criteria first: 3-5 things that can be seen or measured (for example
  "about 3 heads tall", "feet flat on the floor", "no part floating", "under 20k triangles").
  "Make it look good" is not a criterion. Put them at the top of the report.
- Work inside one output folder. Do not touch existing .blend files, Blender preferences or add-ons.
- The build script starts from an empty scene and overwrites only its own outputs, so it can be re-run.
- Do not reproduce an existing copyrighted character. Practise on an original design.
- If the ground-contact check reports any error, fix the numbers. Do not render first.

## Steps

1. **Reference.** One sheet with front / side / back at the same scale, on the same ground
   line, A-pose, flat colours, plain background. If it comes as separate images, run
   `python tools/check_views.py <folder>` first.
2. **Read proportions.** Measure pixel heights on the front view (top of head, chin, shoulder,
   hip, knee, floor). Choose a total height in metres and convert with metres-per-pixel.
   Put those numbers at the top of the script as named constants.
3. **Block out** with `blockout_kit.bl`: `sphere`, `limb(a, b, r1, r2)`, `box`, `tube`.
   One object per part, one flat material per colour, character faces -Y, floor at z = 0.
   Name foot parts with a common prefix (`foot_L`, `foot_R`).
   - Feet: put the sole exactly at z = 0 (a box of height h has its centre at h / 2).
   - A hair cap is a sphere slightly larger than the head with the face-side faces deleted
     plus a Solidify modifier; use at least 64x32 segments or the cut edge is stair-stepped.
4. **Apply and check.** `bl.apply_all()` then `bl.ground_check(...)`. Required: `errors == 0`.
5. **Render** with `bl.render_views(out_dir)` and join them: `python tools/contact_sheet.py ... -o review_4view.png`.
6. **Look at the sheet yourself.** List at least three things that look wrong
   (front: proportions; side: parts cutting through the body; top: symmetry; diagonal: gaps,
   jagged edges, washed-out colours). Fix what you can, re-run, look again. At least one fix round.
7. **Export.** `bl.export_glb(path)` (character parts only), then `python tools/make_viewer.py model.glb`.
8. **Report** the acceptance criteria with pass/fail, the numbers from `ground_check.json`
   (parts, height, min z, errors), what was fixed, and what is still off.

## Running Blender

Headless: `blender --background --python build_x.py` (add `-- --flag` for script arguments).
One run of the example took about 15 seconds on our desktop, including four renders. If a live Blender
connection is not available, use headless mode instead of waiting for it.

## Known pitfalls

- Strong lights wash flat colours out to white. Keep the sun around 2 and the world below 1,
  and author colours slightly darker than the reference.
- Very thin limbs on a stylised (2-3 heads tall) character read as a stick figure; a leg radius
  of 1/4 to 1/3 of the head radius is a reasonable start.
- The check uses bounding boxes. Overlapping boxes with a real gap between surfaces pass the
  check; only the renders show that.
