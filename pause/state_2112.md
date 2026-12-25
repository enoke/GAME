# State of the work, 25 December 2026, 21:12

Codex writes the code (one session at a time), the coordinator (Claude) runs, looks, checks and puts things into the project. The five Claude agents are not started again. What follows the line further down is the state at the pause of 16:10, kept because the folders of the parts refer to it.

- **Campus, round three: IN THE PROJECT since 20:23 (commit 4f90030, build of 19:11).** 清大 226 houses, 14,986 rooms; 交大 89 houses, 11,296 rooms. Checked in the game: all 315 doors reached from the road, all 315 houses walked to the top storey and back without an obstacle inside; frame rates at 12 places 62.7 to 97.6 on the average, slowest 1 % 47.4 to 63.0; loading 7.1 s. Tests 683 passed, 22 skipped.
  - Known: at the outermost line of the map (2 km out) the near ground misses the backdrop by up to 3.1 m in eight places, because lots were levelled after the edge was closed. The rule is repaired (terrain.keep_edge); the next build of the campus has it. test_scenes fails on the scene until then.
  - What still differs from the photographs: codex/notes_round3.md and codex/task2.md.
- **One map (新竹 with both campuses and their rooms): the whole map is being built since 21:10** in scratchpad/round4 (branch onemap, rules at d8e2d87; copies of the scripts in one-map/scripts). `bash tools/heavy.sh bash .../round4/whole.sh` goes on where it stopped; log round4/logs/whole.log.
  - Checked on the three campus squares: ground, roads and pictures like the campus scene; 10 houses walked from the road to the top and back inside the map, no stop (the way of the map's own houses is needed, logs/regiontours.py: rooms differ a little from the campus scene because the houses stand 0.07 degrees turned); 清大 to 交大 over 清交小徑 walked, both stops were a route drawn through houses (tools/walkroute.py keeps out of them now, new routes in logs/*.txt).
  - Do not run two games of the one map at once: 5 GB of committed memory each, the computer reaches its limit.
  - After the build: regiontours.py and houses.sh 0..14, borders.py, roadnet.py, routes a1 to d, frame rates, 89 houses of 交大 (研三舍 and three flats were missing), then merge onemap, swap data/scenes/新竹 and data/regions/新竹.
- **Codex, second task**: codex/task2.md, works in scratchpad/round5 (up to date with onemap 87fcae9); starts by itself at 23:02.
- After that: other scenes beside photographs, disk below 8 GB (coordinator/disk.md), show the user stage 3 before stage 4.

---

# Paused on 25 December 2026, about 16:10, at the wish of the user

The user wrote 「暫停這個任務 暫時性收尾」. Nothing goes on until the user says so: no agents, no builds, no Codex (it was to start again at 17:34; it does not).
This folder holds what would be lost if the scratchpad of the session were emptied. One folder per part, each with its own README.

**Taken up again at 18:00 by the user with 「調用codex完成任務」.** Codex writes the code now, one session at a time (codex/progress.md); the coordinator runs, looks, checks and puts things into the project. The five Claude agents are not started again. Round three is merged in the git clone scratchpad/round3 (branch round3), task in scratchpad/codex/task1.md, copy in codex/.

## Where things stood at the pause
- **Campus (scene 清華大學與交通大學), build of 14:24 with the patch of 14:40: whole and playable.** Commit 73bc091 is the code it was made with (14:24 build: 87b6056); 53871e4 adds three lines to the walk script. Started once more at the pause (16:09): campus `look` and region 新竹 `walk` both RESULT OK.
  - Tests on the frozen code (14:03 to 14:08): 691 passed, 21 skipped, 1 expected failure that passed on the new scene. After the patch: bridges and walks, 39 passed (15:46).
  - Frame rates at 12 places: all inside the budget, tightest the middle of 交大 with 59.6 average / 44.5 slowest 1 % (pause/fix-light/measurements.md).
  - NOT accepted yet. Of the every-room runs (step 5) s0 to s3 of 29 are done: 942 of 942 rooms entered, no stop. s4 to s28 (5,540 rooms) are open.
  - Changed houses: 107 walked to the top and back, no stop inside; 36 changed ones (c8, c9) and 173 unchanged ones not walked in this build.
  - Doors from the road: 282 of 316 houses open on paper, 34 in doubt (the check is too strict, at least 5 of them were walked). Table: campus-interiors/results/doors.txt, not final.
  - Shut on both paper checks with a cause seen on a map or picture, none tried in the game: 高能光電實驗室, 倉庫 581b, 7fc7, a17a, 8ac7, 交誼廳與自習室, 宿舍附樓 4bfa and 7c30, 實驗附樓 6d11. 14 more have not been looked at.
  - Other known faults: the doors of 體育館 (清大) and 實齋交誼廳 lie in a pit (a way round on paper only); some staff flats and 學生十三舍 need the jump key; hole of 4.7 m in 齋群二路 at 平齋; a pink glass tower of 80 m beside the bell tower of 人文社會館; a shed under the glass barrel at 浩然.
- **Region 新竹 (426 squares, 新竹市 and 新竹縣): walkable and connected, state of last night.** The two campuses are in it WITHOUT rooms, and rooms in the region have never been tried in the game. Conifers thinner than they should be.
- **Round three of the campus** is prepared on copies only (patches here, against 73bc091), never built together, never tested together.
  - fix-walls: written, not complete; the last merge with fix-ground's `K.lift()` and `courts.ramps()` (since 16:04) only parses, its tests never ran; triangles of 清大 last 933,859 against an aim of 900,000.
  - fix-ground: large test group on the last state never ran; the two doors (體育館, 實齋交誼廳) are measured on paper, no picture.
  - fix-light: all of tests/ on the patch not run; its test tool had the camera 1.68 m too high in earlier pictures, and whether the frame rate script has the same fault is not checked.
  - fix-plants: conifer repair baked on the copy only; before/after pictures and flicker are missing.
  - campus-interiors: step.patch passed its own test 5 of 5, the trials in the scene are open. `automatic_in_project.patch` is in already (53871e4), do not apply it again.
- **One map**: campus squares (-8,-6), (-8,-7), (-7,-6) were built on a copy, without rooms and with the old plan and planting, so they must be built again. Ground meets within 3 cm; 41 of 723 road ends have steps above 5 cm (`lift_patch.py` is written for that, never run); only 9 % of the trees stand where they do in the campus scene.
- **Codex** finished its part of round two (in the project since 13:47); its list for round three is in coordinator/inbox/fix-vista.md.

## To take it up again
1. Read this file, coordinator/one-map.md, coordinator/campus-first.md, coordinator/brief.md, then the README of each part.
2. Finish the acceptance: step 5 and the list of doors (campus-interiors/README.md).
3. Merge round three in this order: fix-ground, fix-walls (its apply3.sh checks that nobody else changed its files), fix-plants, campus-interiors (step over edges of 0.3 m, player.gd), fix-light. Then all tests (coordinator/scripts/freeze_tests.sh), one whole build (coordinator/scripts/whole.py "清華大學與交通大學" build, then swap), frame rates, walk, pairs with photographs.
4. The one map: squares of the campuses with rooms, then all 426 squares with the new rules (about 1.5 hours last time), then routes and frame rates.
5. Single scenes (Rome, Moscow, Tokyo, 玉山, 富士山, 日月潭, Skógafoss) after that; soil colour and lots of round three touch them all.
6. At the end the project must be below 8 GB (now about 10.8 GB; see coordinator/disk.md).
7. Show the user stage 3, the region and the rooms before stage 4 (any place from inside the game).

The user allowed 6 workers in all: 5 Claude agents and 1 Codex.

Old tickets and locks in data/.*-queue and data/.*-lock belong to stopped jobs; the next job that waits clears them by itself.
Not examined: in shots/photo/pause/gate.jpg (campus, camera at 33, -298, 11 h) the ground in the lower left is a smooth green patch without grain, with a straight edge.
