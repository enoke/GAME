Second task for you as the only programmer of「世界風景生成器」. Your first one is done and accepted: 683 tests pass, the campus was built from it, all 315 doors were reached in the game, frame rates are better than before. Since then the coordinator (Claude) has merged your work and the rules of the one map of 新竹 (region) and builds the region with them.
Goal of the user: the two campuses done well, pictures that look like photographs taken by a person, every house open to explore, and later all of 新竹 as one map.

Where you work
- YOUR COPY: C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/round5 (called R), a git worktree with your round three AND the one-map rules. Everything you change is in R. The folders round3 and round4 beside it are being tested and built: read only.
- THE PROJECT: C:/Users/enoke/Desktop/Program/GAME (called P). Read only for you, but for P/pause/codex/.
- R/data/cache, maps, models are links into P/data, R/data/scenes are hard links: never write, move or delete anything in them. For tests that may touch data/cache use your private copy as last time.

Rules (as before)
- Your quota may end at any moment (about 45 minutes). Work in the order below, finish one step before the next, and after every step add two or three lines to P/pause/codex/progress.md: done what, in which files, tested or not, what comes next. Leave the copy in a state that runs. Do not print long files or logs.
- No internet. Do not look for ways around the sandbox; if something is refused, write it down and go on.
- Commands through Git Bash: "C:\Program Files\Git\bin\bash.exe" -lc "cd /c/... && ...". Python: /c/Users/enoke/Desktop/Program/GAME/.venv/Scripts/python.exe -X utf8 -B, with PYTHONPATH on R and R as the current folder.
- Memory is short: everything above 300 MB or a minute goes through `bash /c/Users/enoke/Desktop/Program/GAME/tools/check.sh COMMAND`. Split long checks into independent parts.
- Do not start the game, no whole build, no git commit/reset/stash/checkout; delete nothing that you did not make; stop no programs but your own. What has to be looked at goes into the progress file (place, direction, hour).
- Plain English in code and comments, Traditional Chinese for texts in the game. General rules rather than repair by hand, except inside worldgen/landmarks/. No recognisable persons, no real company names or logos.

Steps, in this order
1. All 315 houses were walked from the door to the top and back: no real obstacle inside. Two small things are left: 台積館 5F at (-7.7, -12.7) in metres of the house (an obstacle on the way, build of 14:24), and the pavilion that stands on the foot of the main stairs of 學生活動中心. The `tour` stored with 31 houses goes in a straight line through the low wall of a turned porch, or up to 4.5 m beside a turned stair: let the first points of a tour follow the way that K.way_in / m.flights really makes, so that later walks need no exceptions (worldgen/indoors/plan.py or store.py; if it takes more than ten minutes, leave it and go on).
2. What a picture shows different from its photograph. The pairs (photograph left, game right) are P/shots/photo/round3/pairs/*.jpg; look at them yourself (view_image). In order of how much it catches the eye:
   a. c16_hum2: 人社二館 from its garden (488, 358 looking 101 degrees): one dense dark conifer of 5 m stands before the lens; the photograph has clipped round pines on bare stems, box balls, palms, an open lawn.
   b. c08_eng3, c09_eng4: stairs of 工程三館 and 工程四館 are only as wide as the door; in the photograph the whole square is a flight of six steps, 12 m wide, and the name wall is twice as large.
   c. n03_eecs: 資電館, forecourt tiled up to the lens (ours lawn with a tree), red frame of the door missing.
   d. h05, h06, h13: 浩然廣場, single large white squares catch the eye; the photograph shows an even field of small tiles whose lines are only a little paler.
   e. n02b_lib: 旺宏館 east side is white plaster, ours mid-grey concrete.
   f. c06_eic: 電子資訊大樓, towers left and right are wider and lower than ours; its yellow tree is too bright for December.
   g. c10_eng6: trees before 工程六館 have crowns like mats on thin black stems.
   h. c07_sse: the two cloud-pruned pines before 固態電子系統大樓 are ordinary small trees.
   i. P/shots/photo/accept3/spots/lotus_jan.jpg: the lotus pond of 交大 in January is a field of coarse red-brown spikes; near the shore one sees single triangles. A photograph shows thin bent stalks, most of them grey-brown, with small hanging rags, and open water between groups. Fewer and thinner stalks with one bend each look better than many thick ones; keep the triangle count.
   j. P/shots/photo/accept3/spots/yard8ac7.jpg: in the closed yard of 科學三館 the earth lies as a mound up to the windows of the shed 8ac7. A yard inside a building is flat: level closed yards to the lowest door that opens into them.
   k. 成功湖 of 清大: the rail at campus (58, y 416) stands in the water; the level of the lake there is higher than the path beside it (57.11 m). A path along a shore lies above the water: find out whether the level or the path is wrong and correct it by rule (compose/water.py, compose/walks.py) or in landmarks/nthu.
3. Rooms, worldgen/indoors and both rooms.py:
   a. 水木生活中心 2F (2b48): a sales floor of 60 m with nothing but globes and teddy bears. A campus shop sells paper, pens, cups, clothes, bags, snacks, some souvenirs: at most one table with globes in the house, with shelves, a till and signs between the tables.
   b. 教職員宿舍 2F (38de): where a window is above the basin, the mirror goes to the wall beside it.
   c. 浩然: a red form and a dark wall stand between the main door and the ring; square flat lamps in the ceiling of the hall instead of long ones with louvres; granite of the hall floor half as bright (photograph 110 of 255, ours 190 to 220); 5F has an empty strip some 10 m wide.
4. Edges of 15 to 30 cm on ways between roads and doors (P/pause/codex/edges_round3.txt: x, height, z in campus metres, z runs south). The player steps over them since your change, but they are faults of the ground. Group them by cause, repair the largest groups by rule.
5. The grass flickers at noon while walking (2 % of the picture changes from frame to frame, 0.8 % in the evening): grass.gdshader and turf.gdshader. Think of what changes with a high sun (tips as thin bright lines, their shadows) and propose one change that the coordinator can measure.
At the end the tests of the groups you touched: `bash P/tools/check.sh bash R/tests.sh nthu nycu land other` (name only the groups you need).

Final message, short: what changed and in which files; tests with their results as printed; what you did not test; places to look at; what is open.

Notes of the coordinator
- Picture folders: P/shots/photo/round3/pairs (photograph left), P/shots/photo/accept3/spots. Coordinates in your list of last time were metres with y to the north; in the game z = -y.
- Tests at the start of this copy: nthu 102 passed 1 skipped once a scene of the new build is there (test_scenes asks for a closed outer edge, repaired by terrain.keep_edge after the build, so test_scenes::test_package may fail on the old files of the campus: known, not yours), nycu 103, land 181, other 308 passed 21 skipped.
- R/logs/private.py and R/logs/cache are your private copy of the cache of roof stairs.
