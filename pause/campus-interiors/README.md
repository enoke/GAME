# campus-interiors: rooms of 清華大學 and 交通大學, state at the pause (2026-12-25, 16:10)

## In the project
- All code of the rooms (worldgen/indoors, nycu/rooms.py, places_nycu.py, indoors.gd, tests/test_indoors.py: 43 passed), committed in 87b6056 / 73bc091. Scene built 14:07 to 14:23: 清大 226 houses, 695 storeys, 14,968 rooms, 33.8 MB; 交大 90 houses, 383 storeys, 11,238 rooms, 26.3 MB; no room lost. Rooms per house before and after: results/table.txt.
- godot/scripts/automatic.gd is changed and NOT committed. It is whole: three lines in `_indoors()` (at a jump of a tour the world follows first, and two steps of physics pass, so that the floor carries). All walks since 14:42 ran with it. The same as patches/automatic_in_project.patch. It can be committed.

## Ready, not in the project
- patches/step.patch (made by scripts/e94.py TARGETDIR, which tests its places): the player steps over edges up to 0.3 m, a task `kerb` tests it, and every task prints edges above 15 cm as a fault. Tried only in the task `kerb`: 5 of 5 right (results/r2t_kerb.txt). NOT tried: the five houses, stairs of 浩然 and 旺宏館, the walk between the campuses. Goes in only after the every-room runs (coordinator, 15:42). The line in the main README of the project is not written yet.
- patches/flats.patch (scripts/e93.py): the towers 24cc, be7c, 63c9 beside 交大 are flats, no service stations of nine storeys. Laid out and stored on paper: 163, 150 and 73 rooms, none lost. Only after "accepted" (third round).
Both patches apply to 73bc091 plus the change of automatic.gd above (checked with git apply --check).

## Walks through the new build (results/)
- Step 2, changed houses, from the road through the house to the top and back: runs n0, n1, c0 to c7 done, 107 houses, no script error. Inside no stop. Outside, 10 houses stopped the walker before the door (he was put behind the stop and went on): 生物科技館, 校務辦公室, 資電館, 學生十三舍, 學生活動中心, 體育館 (清大), 實齋交誼廳, 實齋, 宏亮美術館, one 教職員宿舍 (4b80, free in g1). NOT run: c8, c9 (36 houses), r0 to r6 (173 houses whose rooms did not change), g2 (the stopped houses again by better ways).
- Step 5, every room of the 26 much visited houses: s0 to s3 of s0 to s28 done, 942 of 942 rooms, stuck 0 times: 綜合一館 429, 工程四館 of 交大 467, 校友體育館 20, 體育館 of 交大 26. Not run: s4 to s28, 5,540 rooms (every one has a way on paper). scripts/walks/w_s*.json holds the ways.
- Pictures of rooms of both campuses: shots/indoors/y1, d1, n1 (rooms), o1 (from the doors). Seen in y1/y7: leaves of a tree in a room of 中正堂; 51 crowns reach more than 0.4 m into 41 houses (results/crowns.txt, letter to fix-plants).

## List of doors (results/doors.txt) is not final
The flood over the ground (scripts/reach.py) finds 282 of 316 houses open. 34 need a look: it is stricter than the game, 816d, da63, 145e, 851e and 人社三館 were walked in the game although it calls them shut. The closer run (reach3.sh: as now, with a step, with a jump) was stopped before it began.
- Shut for a reason seen on the map or in a picture: 高能光電實驗室 8d32, 倉庫 581b, 倉庫 7fc7 (flight against the neighbour), 倉庫 a17a (between the walls of another flight), 交誼廳與自習室 8f71, 宿舍附樓 4bfa and 7c30, 倉庫 8ac7 (closed yards), 實驗附樓 6d11 (between two walls). Rule for kit.way_in: letter to fix-walls of 15:47.
- 體育館 (清大) and 實齋交誼廳: door in a pit, earth steeper than 52 degrees before it. A way round exists on paper (reach2.json), not walked.
- Not looked at: 捷英文物館 ed92, 教職員宿舍 e1a0, 3031, bf46, b82b, 19fb, 6991, b483, be65, 437e, 倉庫 6354, 87f9, f9ef, 辦公室 367c.
- 學生活動中心: a pavilion stands on the foot of the main stairs; one walks round it (seen in a picture, not walked).

## Open, in this order
1. Runs s4 to s28 (scripts/roomrun.sh s4 s5 ..., 4 minutes each), then c8, c9, r0 to r6, g2 (walkrun.sh). 2. reach3.sh, then doorlist.py, then walk the doubtful ones; final table to the coordinator. 3. step.patch: its three trials, then into the project with the README line. 4. After "accepted": flats.patch; fix-ground lifts 69 houses by up to 1.6 m: walk them and their back doors first, then 人社一館, 人社二館, 資訊技術服務中心, 第二餐廳, 管理一館, 固態, 平齋, 浩然. 5. Crowns again. 6. Rooms in the region 新竹 (never tried there). 7. Final report with the numbers asked for in messages A to G.
Weak points known: 浩然 5F has an empty strip some 10 m wide; a red form and a dark wall stand between its main door and the ring; 22 rooms are too large for their use; 0.24 % of the floor belongs to no room.

## How to take it up again
- Scripts expect C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/indoors with a folder dev10 (= worldgen of 73bc091, with scripts beside it) and the pickles of houses/ (fin_*.pkl, tower.pkl). If the scratchpad is empty: put scripts/*, scripts/walks/*, results/reach*.json and houses/* there and copy worldgen to dev10/worldgen.
- Ways are made for this build. After a new build: alltours.py OUT.json (all houses), houses_r.py for new pickles, allrooms.py for every room, split.py and runs.py for parts of 4 minutes.
- trialgame.sh runs a copy of the scripts: indoors/game/godot, whose .godot, addons, assets, shaders and ../data are JUNCTIONS into the project. Remove those with rmdir only, never with rm -rf.
