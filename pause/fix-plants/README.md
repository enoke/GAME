# fix-plants, pause of 25 Dec 2026, 16:06

Tasks: "one map" (新竹 with both campuses, `one-map.md`) and the plants of the third round. All patches are against commit 73bc091 and pass `git apply --check`.
S = scratchpad (`C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad`). It may be emptied; everything that is needed again is in this folder, except built squares, the plan of the region and the grown plant models, which are made again by the commands below.

## In the project (committed in 73bc091)
Only `tools/borders.py` (reads road tiles) and `tools/roadnet.py` (tracks with asphalt count as by car; not run since that change). Nothing of mine is half written into worldgen/, godot/ or data/. `godot/scripts/automatic.gd` shows as changed; that is not mine.

## Ready on the copy, NOT in the project
1. `onemap/region_with_plants.patch`: rules of the region and, merged into them, the plants of round three.
   - sites, landmarks and moved ways ("wall", `courts.aside()`) are the same in every square; ground at borders kept without loss (`rim`), gaps in the survey filled from Copernicus, brooks run in pipes under roads (pipes nearer than 4 m joined), roads cross ponds on dams, tone and level of water for ponds, roads as tiles, kerbs, chance of the planting hangs on the place (`Dice`).
   - Do NOT take over: `config.py`, `region/__init__.py`, `WORKERS`, and the lines marked `COPY ONLY` (NOROOMS in `region/build.py`). They point to the scratchpad.
   - `onemap/before_plants/`: the same files before the plants were merged in, if the region is to go first.
   - Tests: region/walks "brook or dam or lake or water" 5 passed (15:51). Planting 23 passed, 1 failed only because the copy has no godot/ folder. The whole test files were not run after the last merge; those of 交大 not at all.
2. `onemap/game.patch`: lakes and rivers (shaders, `region_world.gd`), squares that keep their place in Terrain3D (`_sit()`), plus the plants' part of the game. `scene_package.gd` is COPY ONLY. Seen: 12 pictures of the campus without script or shader error, 成功湖 and 竹湖 look the same as before (15:58); the region at one standpoint shows no holes. An earlier ride of 1,400 m had 97.4 / 51.6 frames with a longest stop of 60 ms, but that was before the last change of `_sit()`; ride again.
3. `plants/round3_plants.patch` (alone, without the region): seasons and `winter` (weakened near the equator, as fix-ground asked), colour of leaves, 小葉欖仁 and 海棗, crowns that end before rooms, 人社二館, 固態, lotus of the winter pond, and the CONIFER REPAIR (twigs at all angles, one line in `plants/growth.py`). Tests on that copy: planting 23 passed; the new neighbour test failed there by a slip in the test itself, which is corrected and passes on the region copy, here not run again. After that only two clipped trees before 固態 were moved.
   The library was baked on the copy (72 trees, 16:00), not in the project. Order later: grow the models (`plants/scripts/grow3.py`), bake, then the rules.
   After the pictures of 15:58 the blue of the leaves was too strong (some trees teal); it is weaker now (`0.92 - hue * 0.28`), NOT looked at again.

## Written, never run
`onemap/scripts/lift_patch.py`: at a border both squares lift roads and paths by the same amount. It is the likely cause of nearly all steps in the list below; found by reading, not proved. Not applied to the copy.

## Built on the copy
- Campus squares (-8,-6), (-8,-7), (-7,-6): finished 15:44 to 15:46, WITHOUT rooms, with the plan before joined pipes and dams, and with the old planting. They have to be built again. No campus square with rooms has been built.
- (-7,-7) and (-6,-6): 13:43, still older rules.
- New plan of the region with joined pipes and dams: 15:59, finished (4,365 pipes).
- The campus as its own scene in the frame of the region, for a comparison cell by cell (`scene.py`): stopped in step 3 of 4, no result.
- Pictures and flicker of the conifers (Kremlin wall, 落羽松, 南洋杉, cedars): not taken, job stopped.

## Numbers so far (`results/`)
- Borders of these 5 squares (`borders_5_squares.json`): where two new squares meet, their ground differs by 3 cm at most. Roads: 723 ends, 41 with a step above 5 cm (largest 1.10 m, at a kerb between lanes, not on the lane; on lanes 0.19 m), 27 end without road before them against 33 at lines inside, so no road is cut off. Of the 261 "ends without another side" reported earlier, 234 were only divided at another place. Paths: 8 steps, largest 0.245 m, 12 ends. Rivers and bridges no fault, no house double.
- Campus in the region against its own scene (`log_same1.txt`): ground median 2 mm, 95 % within 0.32 m, places with 1 to 2 m; equal number of trees, but only 9 % at the same place. Probable causes: chance hung on the order of calls and on the origin of the grid (first is repaired), and the scene has older rules. Not proved.
- Road net (`log_net1.txt`): 313 squares with a road, 304 reached by car. The gaps at (2,2) and (-3,10) are none (service ways at the end of a track; asphalt track), (-5,6) only cuts the corner of the region.
- Open: 0.236 m in the ground at (-15638, 12288), 4 m long, cause unknown.

## Open, in order
1. Apply `lift_patch.py`, run the whole of test_region, test_walks, test_planting and the tests of both campuses.
2. Build the campus as a scene in the frame of the region and the three squares anew, compare (`same.py`), explain what is left. Then the three squares with rooms, look at the ring around the landmarks and at the 12 standpoints (`cams_region.txt`).
3. Conifers: pictures before/after and flicker (`job_con.sh`); above 1 % tell the coordinator before it goes in. Look at the leaf colour again (`try.sh after2`).
4. After "accepted": tell all in all.md what a square file holds now, merge into the project (region, lakes with pictures of 成功湖 and 竹湖, seats with a ride, plants after the bake), then parts B, C (all 426 squares) and D (routes in `routes/`, points through the doors to be added by hand; 55/30 frames, stops, memory).
5. Files get larger: a campus square has 15 to 22 MB, the region may grow by about 0.5 GB or more; data/ is at its limit of 8 GB already.

## Taking it up again
If S still exists, `S/onemap/root` (region), `S/onemap/game` (copy of the game with the campus scene), `S/plants/r3/root` (plants) are as the patches say. Otherwise copy worldgen/, tests/ and tools of the project into `S/onemap/root`, apply `region_with_plants.patch` there; the scripts have these paths at their top.
    .venv/Scripts/python.exe -X utf8 S/onemap/lift_patch.py S/onemap/root apply
    bash S/onemap/tests.sh "brook or dam or lake or water"
    bash tools/heavy.sh bash S/onemap/job5.sh                                    # plan and comparison scene, about 15 minutes
    NOROOMS=1 bash tools/heavy.sh .venv/Scripts/python.exe -X utf8 S/onemap/root/squares.py 新竹 -8,-6 -8,-7 -7,-6
    .venv/Scripts/python.exe -X utf8 S/onemap/root/borders.py 新竹               # newer than tools/borders.py, also here in onemap/borders.py
    .venv/Scripts/python.exe -X utf8 S/onemap/same.py S/onemap/made/scenes 新竹  # its line "home" has to name the comparison scene in made/own
    bash S/onemap/job_con.sh                                                     # conifers and leaf colour, takes the game queue
The lock data/.build-lock belonged to my stopped job; the next one who waits clears it by himself (tools/queue.sh).
