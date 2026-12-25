# fix-walls: outsides of the campus houses, state of the pause (25 December, 16:10)

## In the project
Round two of the houses (commits 87b6056 and 73bc091, build of 14:24). Nothing of round three is in the project; no file was half written.

## Ready on the copy, not in the project: round three
`code/` holds the 16 landmark files, mesh.py, surface.gdshader, models.gd and 3 test files as whole files; `round3.patch` is the same as a patch against 73bc091. The copy itself is scratchpad/walls/r3.
- New after photographs: 人社一館, 人社二舘 (humanities.py), 資訊技術服務中心, 第二餐廳, 管理一館, forecourt of 固態, glass barrel and square of 浩然, 九思亭, colours and seams of 中正堂, name wall of 北大門, yellow bird and its square before 蒙民偉樓, door from 齋群二路 into 平齋.
- Faults: pink tower beside 人文社會館 and shed before 浩然 are gone; shore stones off the roads; concrete beams on steep banks (slopes.py); weaker waves in window glass; tiles on floors no longer mirror the sky.
- Doors that nobody reached: stairs keep 1.5 m clear of the next house or turn to the side, closed yards get no main door. 高能光電實驗室 opens to the south, 學生活動中心 to 環校道路, 科學三館 has a back door into its yard.

Tests:
- All three test files: 44 passed, 9 skipped, BEFORE the rules for doors and stairs, 學生活動中心, 九思亭 and the last colours.
- After those only parts: doors, steps and humps 15 passed, 1 skipped; the two new tests of stairs and yards passed.
- Rooms of 學生活動中心 (332), 高能光電實驗室 (37), 科學三館 (595): none lost.
- NOT RUN AT ALL: the code since 16:04, that is K.lift() and courts.ramps() of fix-ground in kit.py and both `site()`, and their tests merged into my test files. It only parses.

## Begun
- Triangle count of both campuses on the copy: stopped while it waited, no result. Last known (14:32): 清大 933,859 (aim 900,000), 交大 644,223.
- The full run of the three test files: stopped before it began.

## Open, in order
1. Run the three test files on the copy, with fix-ground's courts.py, terrain.py, walks.py, plots.py and package.py beside it (pause/fix-ground).
2. Run `scripts/budget.py ROOT nthu nycu`: triangles, MB, shortened and turned stairs. Save triangles if 清大 is above 900,000. Look whether 倉庫 581b, 7fc7, a17a, 教職員宿舍 bdc9 and da63, 交誼廳與自習室, both 宿舍附樓 and 實驗附樓 6d11 (a hut of 13 m2 in a notch of 電子資訊大樓) have doors one can reach.
3. Tell campus-interiors the path of the copy, for the flood over all doors.
4. One look in the game: the new yellow of the bird (was too pale: 222,194,160 against 242,186,93 in the photograph) and the rough floor tiles. Neither has been seen.
5. scripts/cams.py: n03_eecs stands too near; take about (-190 to -196, z -501), looking 266. Then a sheet of the pairs for the coordinator, and "round three: complete".
6. After "accepted" and after fix-ground: `bash pause/fix-walls/apply.sh`, then `… go`, tests of both landmarks, whole build of the campus (site() changes the ground), pairs again.
7. Later, after the campus: ordinary houses of 新竹, roads and street things, mapped houses of single scenes, 新竹 landmarks; repeated rows in the stone of the colosseum, polished stone and gold of the Kremlin, night light of 東京鐵塔.

## How to take it up again
- `bash pause/fix-walls/apply.sh` says whether code/ still fits the project (merges line by line against 73bc091) and stops until courts.py of fix-ground has `ramps()`. Tried dry at 16:10: that was the only thing it named. The part that writes has not been tried.
- Without the scratchpad: copy worldgen/, tests/ and tools/ to a folder, lay fix-ground's files and then code/ over them, and run the tests there with PYTHONPATH on that folder, through tools/check.sh.
- The scripts in `scripts/` name the old scratchpad path (`W=…/scratchpad/walls`); change it when it is gone. Main ones: view_r3.py and shots3.sh (single houses as pictures), check2_r3.py (lost rooms), photo.sh with cams.py and pairs.py (pairs with photographs), crowns.py (trees before a standpoint).
- `notes/` has the lists of the photographs (sources, no pictures) and all letters to me.
- data/.check-lock.pid still names 382136, my stopped count. tools/queue.sh clears it by itself when the next job comes; I deleted nothing.
