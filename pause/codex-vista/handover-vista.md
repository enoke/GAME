# Handover of fix-vista to codex-vista (written 2026-12-25, 12:37 to 12:50)

Words used here
- PROJECT = C:/Users/enoke/Desktop/Program/GAME
- V = C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista   (my trial folder. I moved it here at 12:36 from scratchpad/vista, because you may write only in PROJECT and in the folder photo. I corrected the paths in all scripts and checked their syntax with `bash -n`, but I have NOT run them since the move. If one says "no such file", look for a left-over `scratchpad/vista`.)
- INBOX = C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/inbox
- TESTED = I ran it or saw it in the game. PAPER = only computed or drawn, never seen in the game. UNTESTED = never run.

State at the moment of handover: nothing of mine runs, I have no ticket in any queue. The project files are all in a finished state; no edit is half done. Everything unfinished lies in V and not in the project. Nothing is committed (the coordinator commits).

---------------------------------------------------------------------------

## 1. Files

Yours, all in PROJECT:
- Rooms: worldgen/indoors/ furnish.py, pieces.py, fabric.py, layers.py, groups.py, strips.py, check.py, prints.py, paintings.py, props.py, themes.py, fittings.py, machines.py, homes.py, exhibits.py, places_nthu.py, places_dorms.py, places_reactor.py, places_beam.py, places_museum.py, places_service.py, places_homes.py; worldgen/landmarks/nthu/rooms.py, worldgen/landmarks/nthu/lake.py
- Water: worldgen/compose/water.py, worldgen/compose/falls.py, tests/test_water.py; godot/shaders/ lake.gdshader, river.gdshader, fall.gdshader, water.gdshaderinc; godot/scripts/ lakes.gd, streams.gd, waterfalls.gd; the WATER branch of godot/shaders/indoors.gdshader, godot/shaders/pane.gdshader
- Distance: worldgen/compose/skyline.py; godot/scripts/skyline.gd, distance.gd; godot/shaders/ring.gdshader, box.gdshader

Not yours (write to INBOX/NAME.md with the exact lines):
- campus-interiors: worldgen/indoors/ plan.py, store.py, programme.py, intruders.py, places_nycu.py; worldgen/landmarks/nycu/rooms.py; godot/scripts/indoors.gd; tests/test_indoors.py. In your nthu/rooms.py the table LISTED and the function _dormitory(k, name) are his.
- fix-light: worldgen/indoors/light.py, daylight.gd, all light in indoors.gdshader, sunlight.gdshaderinc, backdrop.gdshader, far_land.gdshaderinc, haze, film. fix-walls: outsides of houses, town.*, gate.*, town.land and skyline.land (do not make these yourself). fix-ground: ground, walks, stones, rock (crags, ground shaders). fix-plants: plants.

Lines that others asked to keep in your files:
- furnish.py: `against` slides loose things away from doors (`_beside_doors`); `dorm` and `_lofts` obey style["each"] (beds in a room) and style["single"]. (campus-interiors)
- fabric.py `_wall`: opens EVERY piece of an inner wall that a door reaches over, not only the one with the middle of the door. (campus-interiors)
- indoors.gdshader: `polish = SPECULAR;` stays the last line of fragment(). Do not make materials brighter or yellower to repair light. New nodes inside a house get `layers = Daylight.ROOMS`. (fix-light)
- Rules for rooms: no storey floor below its height; nothing in a doorway; equal input gives equal output (`turn` is the only source of chance); names of shops general; no real posters, logos, advertisements or persons.
- places_*.py: every file worldgen/indoors/places_*.py is joined automatically through its tables ROOMS, KINDS, MAKE, SPREAD, VIEWS.
- Photographs are references only and never go into the game.

---------------------------------------------------------------------------

## 2. Patch for the 22 dormitories of 清大, and the hall of 浩然圖書館 (round two)

What it is: four small edit scripts in V/second/. They change text in the rules; each stops with an assertion if the place it looks for has changed.
- s1_pieces.py  -> pieces.py, places_dorms.py (chairs on black legs, booths of 齋K, stalls with wood grain, four bedroom doors, pane above a door, electricity meter)
- s2_rooms.py   -> nthu/rooms.py, fabric.py, fittings.py, furnish.py, places_dorms.py, themes.py (cream walls, worn beige tiles, pipes, plainer corridors)
- s3_shader.py  -> indoors.gdshader (the floor of 30 cm tiles). It would also add the four door names cream, louvre, blue, cherry to store.py and indoors.gd, but campus-interiors put them in himself at 12:23; the script sees that and skips it.
- s4_library.py -> copies V/second/places_library.py to worldgen/indoors/places_library.py (new file, room kind "rotunda": white ring with downlights, four granite posts, curved desk, after the photograph C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/ref_lib/h14.jpg)

The copy to try it on: V/next (rules, shaders, pieces and a trial scene data/scenes/_rooms). It is a copy of the project of 12:29 with the four edits applied, pieces made at 12:34.

Put it into the project, ONLY after "round two starts" in all.md AND after campus-interiors has written that his patch is in (order: fix-walls, campus-interiors, you, fix-ground, fix-plants):

    "C:\Program Files\Git\bin\bash.exe" -lc 'cd /c/Users/enoke/Desktop/Program/GAME && V=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista && for e in s1_pieces s2_rooms s3_shader s4_library; do bash $V/apply.sh $V/second/$e.py || break; done'

apply.sh makes a copy of the project (V/try), runs the edit there, imports the rules, and only then runs the same edit in the project. "loads" must appear once per script. Then:
1. `./.venv/Scripts/python.exe -X utf8 -m worldgen.indoors.pieces` (makes godot/assets/indoors/pieces.land; without it all new pieces are simply missing in the game, no error)
2. `bash tools/check.sh ./.venv/Scripts/python.exe -W ignore -X utf8 -m pytest -q tests/test_indoors.py`
3. one game run with `import` as fourth argument of tools/game.sh.
4. The insides of the houses are made by the one whole build of round two, not by you.
5. nycu/rooms.py (campus-interiors) needs one line for the hall, zone(2, "rotunda", x0, x1, y0, y1), at least 10.4 x 10.4 m behind the main door on 2F. I told him (INBOX/campus-interiors.md, 12:00 and 12:38). Without the line the new file does nothing.

Before that, when campus-interiors' patch is in: run `bash V/second/fresh.sh` (new copy with the edits; an assertion there tells which place has moved) and `bash tools/check.sh bash V/second/test.sh`.

Tests, last result: TESTED 12:09 to 12:12 on the copy with all four edits: 419 pieces, 243,812 triangles, tests/test_indoors.py 37 passed (154 s). That was before campus-interiors' round two patch.
Pictures: the 22 dormitories were seen in the game on the copy, no shader or script errors (sheet PROJECT/shots/photo/fix-vista/rooms_8.jpg, photograph left, game right; the floor was made plainer after that sheet and seen once more).
NOT looked at: the library hall. My first run (shots/photo/fix-vista/lib1) had the old pieces file, so ring, desk and posts were missing; the pieces are made again, the second run was taken out of the queue. Command for it (needs the game queue):

    V=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista; K=c9ee24dd
    LIMIT=140 bash $V/second/trial.sh shots/photo/fix-vista/lib1 "l_front,$K,1,13.4,7.2,1.6,-90,4;l_corner,$K,1,20.4,5.0,1.6,-139,6;l_back,$K,1,6.2,-6.0,1.6,34,6;l_desk,$K,1,13.4,1.2,1.6,-90,-14;l_up,$K,1,13.4,2.8,1.6,-90,32"

(from PROJECT; the hall stands there in the present lowest storey of 浩然, only for the trial. fresh.sh deletes that trial: run `bash $V/second/run.sh lib.py` and the pieces once more after it.)
In lib1 the floor of the hall looked pale and dull; on the photograph it is speckled granite that mirrors the lamps. Look at that first.

---------------------------------------------------------------------------

## 3. Rooms of 清大

How a room comes about: nthu/rooms.py (USES: kind, storeys, wishes of each house) -> plan.py lays out -> programme.py -> themes.py (who uses it) -> furnish.py -> groups.py / strips.py (middle of large rooms, long rooms) -> fittings.py (switches, signs) -> store.py writes. Tests: tests/test_indoors.py.

Done, with rooms of their own made after photographs or maps: 旺宏館 (總圖書館), 千紫游泳館, 體育館, 大禮堂, 合勤演藝廳, 風雲樓, 水木生活中心, 原子爐 (reactor hall), 加速器館, 名人堂, 捷英文物館, 宏亮美術館, 藝術工坊, 陶藝教室, 醫輔中心, 清華會館, all 22 dormitories, homes of the teachers, scooter halls.
Done by rule, with their own list of rooms on every storey, but without a single place that one would recognise: 第一 to 第四綜合大樓, 創新育成中心, 科儀中心, 工程一館, 工程三館, 工程四館, 材料實驗館, 動機化學實驗室, 化學館, 化工館, 物理館, 工科館, 生物科技館, 生醫工程與環境科學館, 生命科學一館 and 二館, 綠色低碳能源大樓, 清華實驗室, 台達館, 劉炯朗館, 教育館, 人文社會館, 台積館, 竹師教育學院大樓. These are the "plain" ones.
Plainest: houses without a name (function plain() in nthu/rooms.py: offices, sheds, 倉庫), 合金實驗館, 電工房, 駐衛警察隊.
Walk of 12:21 (campus-interiors): 315 of 317 houses entered, top storey reached in all 315. Ground above floors: 0 of 317 houses.

What still looks artificial, worst first (from my own pictures rooms_1 to rooms_8.jpg and lib1; the ranking is my judgement):
1. Large halls are too empty and too clean: an even pale floor to the horizon, one type of lamp in rows, no vents or loudspeakers in the ceiling, no stands with notices, queue posts, bins, boxes, umbrella stands. (lib1, foyers and commons)
2. Walls are one flat colour without marks: no scuffs at chair height, no old tape, no cable ducts, no repairs, no dado. On photographs of 清大 nearly every wall has something every 2 m.
3. Floors reflect too little: on photographs polished granite, terrazzo and vinyl show blurred bright streaks of lamps and windows. (light is fix-light's, roughness of the material is yours)
4. The same things in every house: football table, globe, tent, vending machine, magazine shelf, posters of one style. Eleven kinds of groups in groups.py for 226 houses; give each kind of house its own.
5. Chairs and tables stand in perfect rows with one colour per room; real rooms have two or three generations of furniture mixed.
6. Long rooms behind other rooms (strips.py) read as corridors with furniture; 清齋 9F room 985 is an empty strip of 35 x 2 to 3 m (campus-interiors cuts such strips up in his patch).
7. Bookshelves: backs of books have only a few colours and heights.
8. Entrance halls of the plain houses carry no directory of the storeys, no name of the institute in large letters, no awards case. This is the cheapest gain for the ten houses in your order of work.
Seen on the walk by random standpoints: do `V/peek.py` (section 6) first, it shows quickly which kinds of rooms are weakest now. `V/bare2.py` measures how full rooms are (420 s per campus, through tools/check.sh; UNTESTED since the move).

Open letters in INBOX/fix-vista.md: none that needs work. Those without "-> done" are information, or were done without the mark: fix-walls 06:22 (成功湖 on the lawn of the 三角鐘) was repaired in worldgen/compose/lakes.py, I did not look at the clock again in the scene of 11:31. Waiting for others: campus-interiors for the line of the rotunda (12:00); fix-ground for wet rock that shines like water at Skógafoss (12:31).

---------------------------------------------------------------------------

## 4. Water, Skógafoss, sea

### 4a. Rivers (worldgen/compose/water.py, falls.py) - IN THE PROJECT since 11:52
Rules: rivers are shallower where they run fast (0.35 to 1.5 m); the foot of a waterfall lies where the river flows on, because spray had made the survey 9 m too high; the river gathers to its narrowest width behind the ledge; mapped gravel before a fall is flat; foam no longer spreads across a ledge. tests/test_water.py: 12 passed (TESTED on exactly this state).

"Rivers checked" is NOT written in all.md yet. The letter of 11:52 there asks that no scene with a river be built before it. What V/rivers.py found (TESTED 12:0x, old rules beside new ones, on paper):

| place | bank cells lower than the water beside them | river course without water |
|---|---|---|
| skogafoss | before 1.90 %, now 1.83 % | 77 -> 78 of 5,993 points |
| 日月潭 | 10.07 %, unchanged | 4 of 687, unchanged |
| campus creek | 1.68 %, unchanged | 0 of 1,672 |
| 新竹 square -10,9 | 8.81 %, unchanged | 1 of 2,801, unchanged |

So the new rules make nothing worse and lay no river dry, but the condition "no river may stand above its banks" is NOT proven: the percentages were there before. Part of them is surely the measure itself (beside a steep brook the bank a few metres downstream is lower than the water upstream), I do not know how much. To find out: `bash tools/check.sh ./.venv/Scripts/python.exe -W ignore -X utf8 V/paper.py 日月潭 清華大學與交通大學 新竹:-10,9` (make the folder V/paper first; about 95 s) and then `V/hang.py 日月潭 清華大學與交通大學 新竹_-10,9` (compares each bank with the slope of the water and lists the worst places). Both UNTESTED. Suspicion: where a brook falls into a lake, `_dig` of the lake cuts the banks within 24 m down to the level of the lake while the brook keeps its height; worst places 日月潭 (2040, -1920) 3.8 m, 新竹 (-190, -1020) 5.6 m.

### 4b. Skógafoss
Scene data/scenes/skogafoss: built 11:55 with the rules above, seen in the game 12:23 (shots/photo/fix-vista/sk1, no errors). Better than before beside the photographs in V/ph (gje.jpg, s1318.jpg, s1330.jpg): height of the foot, black gravel plain, dark flat pool, narrow curtain. The older scene lies in V/keep/skogafoss (52 MB); delete it when the coordinator agrees that the new one is better.
Still wrong: (1) curtain much too white: brightness at 5/25/50/75/95 % 196/223/231/237/242, sunny photograph 113/167/203/232/253; (2) in the calm river the ripples repeat every 17 x 9 m when seen from above, and white water repeats every 6.5 m; (3) flat white plate with hard corners above the ledge; (4) walls beside the fall are one vertical fold like corrugated sheet; (5) bright shards at the foot on the left: traced, they are NOT water, wet rock of fix-ground, letter written; (6) wet banks nearly white against the sun: fix-ground.

Remedies, all in V/shade, none in the project:
- V/shade/edit.py (river.gdshader, fall.gdshader; for 1, 2 and part of 3). PAPER: curtain on paper 101/175/202/218/233 (V/curtain.jpg: present, new, two photographs), foam without lattice (V/foamtop.jpg). The replacements fit the present files (tried on a copy). The shaders themselves were never compiled: UNTESTED in the game.
- V/shade/walls.py (falls.py: walls lean back with bays and beds; water.py: less white above the ledge; for 3 and 4). The replacements fit; the rule has NEVER been run. Its helper _part() can go if you call beds(height, grid)[box] on the whole grid. Try it in V/fc: copy worldgen there, run walls.py in V/fc, then `cd V/fc && PYTHON -W ignore -X utf8 V/scape.py V/scape1.jpg V/sko.npy` (draws the walls on paper, took 150 s, so through tools/check.sh; V/scape0.jpg is the present state) and tests/test_water.py. Then one build of skogafoss (command in section 6), 2 minutes. Ask fix-ground first if he has rules that need the same build.

### 4c. Sea at the coast of 新竹
In all coastal squares of the region the water is missing in the project: one walks on a brown sea bed up to the edge of the loaded squares. The remedy lies in V/sea: sea.gd, sea.gdshader (new files) and edit.py (world.gd, region_world.gd, ring.gdshader). Nothing in the project. The replacements still fit the project of 12:03 (tried on a copy).
- TESTED on the copy V/play/godot: open sea, breakers that follow the shore, foam, brown water near the beach (sheet shots/photo/fix-vista/sea_1.jpg); 新竹漁港 and the mouths of 頭前溪 and 鳳山溪 meet the sea without a seam; strip at x = -24576 gone. Frame times with the sea 12.0 to 14.1 ms at the coast, without it 9.9 to 10.3 ms; campus 13.7 with, 15.1 without.
- Written after the last picture, so UNTESTED: calmer water in lagoons (sea.gd, _openness()), mud rule in ring.gdshader with four samples 400 m aside. `bash V/sea/go8.sh` takes the four pictures that are missing (into shots/photo/fix-vista/sea9).
- UNTESTED: 東京鐵塔 and skogafoss with the sea.
- To put it in (only when the coordinator says so): `cd PROJECT && ./.venv/Scripts/python.exe -X utf8 V/sea/edit.py`, then one error run each of the campus, a coastal square, skogafoss and 東京鐵塔, and the frame time with and without. No rebuild, no import. Tell the others in all.md, the three files are shared.
- Wish of the coordinator already answered in the shader: breakers with more gaps and different lengths.

### 4d. Later
富士山, 河口湖, 日月潭: waters never compared with photographs. Scenes with waterfalls need a rebuild for the new curtain. Other scenes in Taiwan need the skyline.

---------------------------------------------------------------------------

## 5. Distance
In the project since 10:05: skyline.py, skyline.gd, box.gdshader (34,175 near and 112,498 far houses for the region, 22 triangles each). TESTED in the game, sheet shots/photo/fix-vista/distance_1.jpg. Costs 0.4 ms on the card on average (measured with the older 12 triangles per house, not again since). Left: through a long lens the far houses are still plain boxes.

---------------------------------------------------------------------------

## 6. Exact commands (Git Bash, from PROJECT; V as above, PYTHON = C:/Users/enoke/Desktop/Program/GAME/.venv/Scripts/python.exe)

Pictures outdoors: standpoints ONLY through EXTRA; a fourth argument `--at=` is ignored. Format: name, x, height above ground, z, look-at x, height, z, hour, weather, month, field of view. z points south (z = -y).

    EXTRA="--clean --at=gravel,-93,1.7,190,-40,8,60,11,1,7,50;mid,-88,1.7,132,-12,28,14,12,0,7,60" LIMIT=150 bash tools/game.sh skogafoss look shots/photo/fix-vista/sk2

All my Skógafoss standpoints: gravel and mid as above; near,-36,1.7,51,-12,22,14,12,0,7,68; pool,45,1.7,45,-60,20,70,14,0,7,60; far,-175,1.7,266,-12,26,14,12,0,7,40. (`stairs` and `edge` of my run stood badly, take others.)

Pictures in rooms of the real campus: name, house key, storey, x, y, height, direction, pitch in metres and degrees of the house (0 = its +x):

    S=$(./.venv/Scripts/python.exe -X utf8 $V/peek.py 20 7); EXTRA="--clean --inside=$S" LIMIT=200 bash tools/game.sh 清華大學與交通大學 inside shots/photo/fix-vista/p1

(peek.py COUNT SEED [LABEL...] draws rooms by lot, seen from their doors. EXTRA is split at blanks, so the list must hold none.)

Rooms on the trial copy, the project stays as it is:
    bash $V/second/fresh.sh                          (new copy of the rules with the edits of V/second; deletes V/next)
    cd $V/next && PYTHON -W ignore -X utf8 -m worldgen.indoors.pieces     (never forget)
    cp -rn PROJECT/godot/. $V/next/godot/ ; mkdir -p $V/next/data/scenes ; cp -r PROJECT/data/scenes/_rooms $V/next/data/scenes/
    bash $V/second/run.sh houses.py 台達館 工程一館   (insides of these houses into the trial scene _rooms)
    bash $V/second/trial.sh OUT "SPOTS"               (pictures, through the game queue)
  `bash $V/second/all.sh` does all of this for the 22 dormitories, NAMES="..." for others.
Draw one storey on paper: `./.venv/Scripts/python.exe -W ignore -X utf8 $V/draw.py nthu 台達館 -spec 2` -> V/draw.png (add a storey at the end). Draw pieces: `bash $V/second/show.sh NAMES` -> V/second/show.png.

Build of one scene (used for skogafoss at 11:55, 118 s): `bash tools/heavy.sh ./.venv/Scripts/python.exe -X utf8 -W ignore -m worldgen build skogafoss`; region squares: `bash tools/heavy.sh ./.venv/Scripts/python.exe -X utf8 tools/squares.py 新竹 c,r`, at most three. Never the whole region, never wide.npz without asking.

---------------------------------------------------------------------------

## 7. Traps
- A game run without "SHADER ERROR" and "SCRIPT ERROR" in its output is the only proof for a shader or script; search for both words every time.
- New pieces without a new pieces.land: they are missing silently. New GDScript classes: load them with `const X := preload("res://scripts/x.gd")`, then no import is needed.
- Re-read a file right before you edit it, others work in the same folder. Write it in one go.
- data/.*-lock: never delete. Tickets renew themselves; one that is older than a minute is thrown away by the others.
- "FIRST=1" is not for you. While fix-light measures, nothing may run.
- V/houses.pkl (what the shells tell the insides) is of 10:01, older than the campus of 11:31, and round two changes the houses again. `houses.py` without names makes it new; that is heavy, so through tools/check.sh.
- V/next and V/play hold their own godot folder with an import cache; do not run the editor on them.
- Python started from a here-document cannot make processes: scripts that call store.write need `if __name__ == "__main__":`.
- Pillars are called "column" in the plan, not "pillar".
- The film of 12:02 makes shade darker and lights brighter: pictures of before are not to be compared with new ones.

## 8. To delete at the very end
V as a whole (1.3 GB, V/play is the largest), data/scenes/_rooms, in shots/photo/fix-vista: a_sko, c_sko, dist, lib1, sea5, sea8, sea9, sk1, ponds.sh, views.sh, ref_fall.jpg. The sheets rooms_1 to 8, ponds_after, distance_1 and sea_1 stay.
