# fix-light: light, sky, exposure, lens, light in rooms. State of 25 December 2026, 16:10

Paths without a drive are relative to the project. S = C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light (may be gone after a restart; everything needed again is in tools/ here).

## In the project (commit 73bc091, round two, tested and accepted)
Film table, shade map with heights, panes that mirror houses, lamps of polished floors drawn in their own size, shadow splits, own light meter, haze, clouds. Frame rates of the build of 14:24: measurements.md (copy of shots/photo/audit-motion/table.md), 12 places within the budget, the middle of 交大 59.6 fps, slowest 1 % 44.5.

## Ready on my copy, NOT in the project (round3.patch, whole files in changed/)
| file | what | seen in the game |
|---|---|---|
| godot/scripts/daylight.gd | rooms are exposed as in photographs: the own meter works indoors, too (ROOM_SHADE 120, share 0.8); less ice in a clear sky (ICE 0.15 / 0.2 / 0.1) | rooms with 114 instead of 120: q3, with 120: q5, no errors; sky with the final values: q3/clock_now.jpg |
| godot/shaders/lake.gdshader (belongs to codex-vista) | ponds take shadows and less light under trees; before, water under trees looked like milk | q6, before/after, no errors, about +0.5 ms at three of four places, -0.6 at the fourth |
| godot/shaders/indoors.gdshader | polished floors: small discs of the lamps, broken by the grain, posts and furniture as dim long shapes; lamps twice as bright | small discs and shapes: q5, no errors. NOT RUN YET: the last two changes, `pow(..., 1.6)` (finer steps near the foot of things, against the dotted rim) and lamps 28 instead of 14 |
| worldgen/indoors/light.py | lamps with a louvre are mirrored weaker | 浩然 alone built with it (65 rooms, none lost), q5. Needs a build of the rooms |

The patch passes `git apply --check` on 73bc091. No tests of tests/ have been run on it.
Pictures (shots/photo/fix-light/): q3 rooms, pond, sky; q3o the same rooms with the project as it is; q5 hall of 浩然 (h14_now.jpg against the photograph); q6 water before/after (s.jpg); q4 日月潭 (made, not yet looked at).

Tones, measured with tools/midrooms.py (brightness 5/25/50/75/95 %, mean):
- 25 photographs of rooms: 29/75/115/151/203, mean 115
- 12 rooms on my copy with 114: 44/85/125/149/180, mean 118. Before, from too high a camera: medians up to 192. The same rooms from the right height in q3o have not been measured.
- hall of 浩然: photograph 43/95/112/132/186, mean 115; my copy 68/106/125/153/187, mean 128.

A fault of my test tool, cured now: runner.gd put the camera 1.68 m too high (EYE counted twice). Pictures of rooms before q3 in this tool are taken from too high; places outside, too. The frame rates of campus_all.sh come from another script (motion.gd); whether that one counts EYE twice has not been checked.

## Begun
- skogafoss and 東京鐵塔 with the newest film and sky: not run (tools/rq4.sh). 日月潭 ran without errors.
- One sheet before/after for the third round: not made.

## Open, in this order
1. Run rq7.sh (rooms with the last two changes of indoors.gdshader): look for SHADER ERROR, dotted rims at the plant pot of 浩然, too strong halos around lamps. If they disturb, take 14.0 and the straight steps back.
2. rq4.sh, look at 日月潭, skogafoss, 東京鐵塔.
3. Sheet from q3o and q7, three lines to the coordinator, wait for "accepted", then `git apply pause/fix-light/round3.patch`, tell the owner of the lake shader, run one picture at once, tests/test_indoors.py and tests/test_night.py if it exists.
4. After the build of round three: measure again (campus_all.sh), look at the glass roofs of 浩然 (never seen since the vaults are white).
5. After the last change of a shader delete the pipeline cache once: C:/Users/enoke/AppData/Roaming/Godot/app_userdata/世界風景/vulkan/pipelines*.cache
6. Tidy: data/scenes/_light, S/play (hard links to the scenes, a real copy of godot/), test pictures q1 to q7, r1, me, o1 to o3, m5, S/dl_rooms.

Idea for codex-vista: the photograph of 浩然 (h14) shows square flat lamps in the ceiling of the hall, ours has long ones with louvres (`_lamp` in worldgen/indoors/fabric.py).

## What still looks artificial
Lamps of the ring in 浩然 light the ceiling grey, not warm; rooms have less contrast than photographs (dark parts 44 against 29); a fine pattern of dots in dark reflections and wide soft shadows at 高; no true mirror image of furniture at 高 (costs 6 ms); far ridges with a smooth outline; haze towards a low sun rather yellow; windows of some courts brighter than in photographs.

## How to take it up again
    mkdir -p S/play/data/scenes; cp -r godot S/play/godot                      # own copy of the game
    cp -rl data/scenes/清華大學與交通大學 S/play/data/scenes/                      # hard links, read only
    bash S/put3.sh S/play/godot                                                # the changes of round three into the copy
    bash S/rq7.sh                                                              # pictures, waits in the queue of all games
Copy tools/* back to S first; the scripts hold S as a fixed path. hao.py and hao3.py also need scratchpad/indoors/hao.pkl of campus-interiors and photo/vista/next/data/scenes/_rooms of codex-vista.
