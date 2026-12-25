# fix-ground: state at the pause, 25 December 2026, 16:10

My part: the ground of both campuses (lawns, paving, asphalt, soil under trees, squares before doors, paths and steps), later the ground of 合歡山, 玉山 and Skógafoss.

## In the project
Round two: `worldgen/compose/walks.py`, `bridges.py`, `package.py` with their tests, all in commits 87b6056 and 73bc091. Nothing of mine is uncommitted, nothing is half written.

## Ready on the copy, NOT in the project (round three)
Made against commit 73bc091; `git apply --check` passes for both patches. `files/` holds the same files whole.

`round3_worldgen.patch`
- `compose/terrain.py`: `level_sites()` knows "wall" (a cut beside a deep house leaves the road whole) and "ramp" (climbs evenly from place to place).
- `landmarks/nthu/kit.py`: `lift()`: where the earth 2.5 to 5.5 m before the main door is more than 35 cm above the floor, the floor goes up to it, by at most 1.6 m (69 of 313 houses). Left out: 劉炯朗館 and the houses in fix-walls' LEVELS of nycu.
- `landmarks/nthu/courts.py`: `aside()`, `beside()`, `approach()`, `ramps()`: squares rise by 10 % at most, the rest is climbed by steps with walls, banks at the sides.
- `landmarks/nthu/__init__.py`, `nycu/__init__.py`: `site()` calls `K.lift()` after `K.cuts()`, builds the houses again, and has `+ courts.ramps(features, NAME)` before `+ exact`.
- `compose/plots.py` (new) and one line in `package.py` after `lay_paths()`: parking lots and courts become planes and bend towards the roads at their edges.
- `compose/walks.py`: tiles of 浩然廣場, floors before doors as photographs show them (FLOORS, LOOKS), step height.
- `nycu/grounds.py`: lawns. `materials.py`: soil 1.32 times as light, for ALL scenes.

`round3_godot.patch`: walk.gdshader (new floors), ground/grass/turf shaders and ground_look (bare soil, straw and leaves under trees), winter lawns with the parameter "winter" (project.godot, daylight.gd). The daylight.gd line of fix-plants, with the factor for the latitude, is the better one: take his.

Tests
- test_plots: 3 passed in its final form.
- test_walks: 33 passed (15:30). test_landmark_nthu, only `-k "square or door or aside or road"`: 14 passed (15:46), and the new door test passed (15:57). Both are OLDER than plots.py, the change in `beside()` and the names left out of `lift()`.
- NOT run on the present state: the whole group walks, bridges, relief, ground, terrain, nthu, nycu (`tools/t_copy.sh`). It never left the queue and was stopped.

Numbers, all measured on the ground on paper, not in the game
| | before | after |
|---|---|---|
| 體育館, 1 to 11 m before the door | up 4.5 m, 2.9 m of it within 2 m | square, then steps 3.6 m long, 2.8 m up, 11 m away |
| 實齋交誼廳, 1 to 19 m before the door | up 7.8 m, 2.7 m of it within 2 m | square, two flights of 4.3 m with a landing, footway to the road |
| 276 squares, p90 slope over 12 / 25 / 50 % | 103 / 47 / 11 | 79 / 23 / 1 |
| 148 lots and courts, more than 0.6 m off a plane | 56 | 22 (29 after the floors of the houses) |
| the same, p95 slope over 25 % | 25 | 9 (13) |

## Begun
- Short build with all of this (`tools/step4.py`) for pictures of both doors. It never started; there is NO picture of 體育館 or 實齋交誼廳 after the rules. The order of 15:42 is therefore answered with numbers only.
- `lift()`, `ramps()` and `plots.py` have not been seen in the game at all, nor walked.
- Winter lawns: written, shader compiles, never looked at.
- Asphalt: looks lighter and browner than in nd_04, nd_14, nd_32 by eye; not measured.

## Open, in this order
1. `t_copy.sh`, then step4, `play_put4.py`, pictures: both doors from inside and from the road, 華齋 (24 m of steps), 行政大樓 (交大), 化學館, 游泳館, 浩然廣場, lawns in January and July.
2. Letter of 15:42: show the coordinator both doors with the slope numbers above.
3. fix-walls merges my lines in kit.py and both `site()` (order agreed: my files first, then his). His kit.py is newer than the one in my patch: take only `LIFTED`, `lift()`, `cuts()`/BESIDE/CLOSE from mine. My flights should be added to his `m.flights`.
4. fix-plants: his square.py needs `near = plots.level(near, grid, features)` after `lay_paths()`; not told to him yet.
5. After "accepted": put round three in, build (coordinator), walk again. Doors on the lower side of lifted houses can stand up to 1.6 m above the ground.
6. 24 doors have a road nearer than their porch and keep the old rule. Bicycle parking (-90, 168) is still a slope of about 150 %.
7. Asphalt, grass pavers under trees (nd_43), tufts (`turf_edit.py`), rail at pipes.
8. 合歡山 (hh12), 玉山 (ys12), Skógafoss: numbers against three photographs each.
9. The region and all single scenes need a rebuild with these rules. `godot/assets/terrain/ground037_*` and `rock023_*` are not used any more.
10. Cleaning up: my scratch folder and the test pictures in `shots/photo/fix-ground/`.

## How to take it up again
The working copy is `scratchpad/ground` (r2 = worldgen and tests, play = game and scene). If it is gone:
1. `git apply pause/fix-ground/round3_worldgen.patch` and `round3_godot.patch`, on a copy of the project, not in it.
2. Trial on paper: `tools/nat.py` writes the ground before `site()`, `tools/pit_try2.py OUT` applies the rules (43 s), then `lots.py`, `courts_steep.py`, `hang.py OUT` and `way_slope.py OUT "nthu 體育館"` measure it.
3. `PYTHONPATH=COPY bash tools/check.sh python -P -X utf8 step4.py OUT`, then `play_put4.py`, then `play.sh SCENE FOLDER "VIEWS"`.
The scripts have the path of the scratch folder in them.

## Refused by the safety check of Claude Code, not repeated
- 12:27 one Bash command (a colour measurement with a stray line pointing outside the project).
- 15:16 `rm -f tmp_p/*`: the temporary pictures are still there.

Sheets: `shots/photo/fix-ground/groves.jpg` (soil under trees: before, after, photograph), `squares.jpg` (squares before doors beside a photograph).
