# blender-blockout-kit

A small kit for building a low-poly character **blockout** in Blender from a Python
script, and checking it with numbers before anyone looks at a render.

It is meant for scripted or agent-driven modelling (an LLM writing `bpy` code), where the
usual failure is a model that looks fine from the front but has a hand hovering 3 cm off
the arm or a foot sunk into the floor.

![4-view review sheet of the example mascot](docs/review_4view.jpg)

## What is in it

| File | Purpose | Needs |
|---|---|---|
| `blockout_kit/bl.py` | Helpers: `sphere`, `limb` (tapered cylinder between two points), `box`, `tube`, flat-colour materials, `apply_all`, `ground_check`, `render_views`, `export_glb` | Blender |
| `blockout_kit/ground.py` | The ground-contact check itself, pure Python | nothing |
| `examples/build_mascot.py` | A complete example: 22-part robot mascot, check, GLB, 4 renders | Blender |
| `tools/contact_sheet.py` | Joins renders into one labelled review sheet | Pillow |
| `tools/make_viewer.py` | Wraps a `.glb` in a single HTML file with a 360° viewer | nothing |
| `tools/check_views.py` | Checks reference view images (size, subject fill, blur) before use | numpy, Pillow |
| `SKILL.md` | The workflow written as instructions for an AI agent | |

## Quick start

`blender` below is the Blender executable (use its full path if it is not on PATH).

```
blender --background --python examples/build_mascot.py
python tools/contact_sheet.py examples/out/render_front.png examples/out/render_side.png examples/out/render_top.png examples/out/render_diag.png -o examples/out/review_4view.png
python tools/make_viewer.py examples/out/mascot.glb
```

The build prints and saves the check report:

```
GROUND_CHECK {"tolerance_m": 0.0001, "below_floor": [], "feet_off_floor": [], "floating": [], "min_z": 0.0, "height_m": 0.955, "parts": 22, "errors": 0, "pass": true}
DONE 22 parts
```

Run the deliberately broken variant to see the gate stop the build (exit code 1, no render):

```
blender --background --python examples/build_mascot.py -- --float
GROUND_CHECK {... "floating": ["antenna_tip"], ... "errors": 1, "pass": false}
GROUND_CHECK_FAILED: fix the part positions before rendering
```

## The ground-contact check

With the floor at z = 0 and every part as its own object, three things are counted:

- **below_floor**: a part goes through the floor.
- **feet_off_floor**: a part whose name starts with a foot prefix (default `foot`) does not rest exactly on z = 0.
- **floating**: a part that cannot be reached from the floor through a chain of touching bounding boxes.

`errors` must be 0 before rendering. The check is cheap and catches the common scripted-modelling
mistakes, but it works on **bounding boxes**: two parts whose boxes overlap while their surfaces
do not meet are not caught. That is what the four renders are for.

Use it in your own script:

```python
from blockout_kit import bl

bl.reset_scene()
skin = bl.mat("skin", (1.0, 0.72, 0.56))
bl.sphere("head", (0, 0, 1.0), 0.15, skin)
bl.limb("leg_L", (0.06, 0, 0.0), (0.06, 0, 0.5), 0.04, 0.05, skin)
...
bl.apply_all()
report = bl.ground_check(feet_prefixes=("foot", "boot"), out_path="ground_check.json")
if report["pass"]:
    bl.export_glb("model.glb")
    bl.render_views(".")
```

Outside Blender, `blockout_kit.ground.check({"name": ((min xyz), (max xyz)), ...})` takes plain tuples.

## The review renders

`render_views` renders front, side, top and diagonal with an orthographic camera framed from
the model's bounding box, EEVEE, two white sun lights, a grey world and the Standard view
transform, so flat colours come out as authored and views are comparable between runs.

Things to look for (write down at least three before calling it done):

- front: head-to-body ratio, shoulder width, limb thickness against the reference
- side: long parts cutting through the body, feet pointing forward, back-of-head volume
- top: left/right symmetry
- diagonal: gaps between parts, stair-stepped cut edges, colours blown out by the light

## Tested

- Blender 5.0.1 on Windows 10, headless (`--background`): example build, failing variant, GLB export, renders.
- `make_viewer.py` output opened in Chrome (headless screenshot).
- `python -m unittest discover -s tests` (16 tests; image tests are skipped without numpy/Pillow).
- Blender 4.2-4.5 are **not tested**; the EEVEE engine-name fallback for them is there but unverified.

## Limits

- Blockout only: primitives, flat colours, no UVs, rig or topology clean-up.
- The check assumes a standing model with z up and the floor at 0.
- `check_views.py` thresholds are rules of thumb from a few of our own trials, not a standard.
- The viewer page loads the `<model-viewer>` script from a CDN (the model itself is embedded).

## 한국어 요약

Blender 파이썬 스크립트로 로우폴리 캐릭터 블록아웃을 만들고, 렌더를 보기 전에 숫자로 먼저 검사하는 작은 도구 모음입니다.

- 바닥 접촉 검사: 바닥을 뚫은 파츠, 바닥에서 뜬 발, 어디에도 붙지 않고 떠 있는 파츠를 셉니다. 0개가 아니면 렌더하지 않습니다.
- 4방향 검수 렌더(정면, 측면, 위, 대각선)와 한 장짜리 검수 시트를 만듭니다.
- GLB로 내보내고 더블클릭으로 열리는 360° 뷰어 HTML을 만듭니다.
- 검사는 바운딩박스 기준이라 면이 실제로 붙었는지는 렌더로 확인해야 합니다.
- Blender 5.0.1, Windows 10에서 확인했습니다.

## License

MIT
