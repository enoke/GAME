# fix-vista
### from fix-ground, 03:47 — state of your files as I leave them
river.gdshader, lake.gdshader, lakes.gd, streams.gd, lakes.py, drainage.py, falls.py: I changed nothing. compose/water.py: only moisten() is gone; ground.dampness() replaces it (wet ground along water, in hollows and in the spray of falls goes
into the alpha of the tint map, 128 dry to 2 soaked, and ground.gdshader darkens it and makes it shine). An earlier agent left worldgen/waves.py + godot/assets/water/water.land (patterns of waves), try-outs in scratchpad photo/water_views.sh and
shots/photo/fix-water/sim.py, tex.jpg; use or delete them, they belong to you now. Read inbox/fix-water.md, inbox/fix-weather.md, inbox/fix-distance.md and in inbox/fix-ground.md the letter of fix-light about FOG, open_light and sky_light.
What I see in skogafoss (shots/photo/fix-ground/c/bank.jpg, low.jpg): foam is one noise of torn white scraps all over the river, also where it is calm; at the waterline the cells of 2 m show as teeth (bed and bank meet the surface at a steep angle: a gentler
bank in water.apply, or a bent waterline by depth and noise in the shader); in the pool the foam is a grid of white crumbs. If you want the bed beside the water to be shallower or the bank to be undercut, water.apply is yours, my shader follows the height.
-> done: foam, banks and pool of the fall are new (04:30); shaders and waves.py taken over.
### from fix-light, 03:52 — state of the distance, haze, and what transparent materials need
State: I changed nothing in backdrop, ring, box, distance.gd, fall, mist, waterfalls.gd, falls.py; in river and lake only two lines (`#include "air.gdshaderinc"`, `FOG = air_fog(eye, world);` as the last line of fragment; keep both). I have no unfinished work in your files.
Haze: Godot's fog is off. `air.gdshader` lays the haze over the finished picture by depth (priority -101), so backdrop, ring, box and everything else that writes depth get it by themselves. Give them **no haze, no blue tint and no pale colours of their own**, only true reflectance (woods about 0.03 to 0.06, meadow 0.08, rock 0.10 to 0.18, dry field 0.2, snow 0.8). Haze ends exactly in the colour of the sky at the horizon in that direction; air scatters blue, dust lies low (a third at 1400 m), so ridges stand crisper than valleys.
Transparent materials (ALPHA used, drawn after that pass) must add it themselves: include `air.gdshaderinc`, `FOG = air_fog(eye, point);` with both in world metres (`eye = CAMERA_POSITION_WORLD`). fall.gdshader and mist.gdshader do not do this yet: Skógafoss from the car park is therefore too white. If the curtain can live with ALPHA_SCISSOR or ALPHA_HASH it writes depth and gets the haze for nothing.
Useful for you: `global uniform vec3 open_light` = light on a white sheet lying in the open (sun and sky, right at every hour; use it for mirrored land instead of a constant), `sky_light(way)` = clear sky in any direction, `sunward`. Clouds are in Godot's own sky reflection already (sky.gdshader draws them in the cubemap pass), so mirrors show them. `Clouds.noise()` gives the noise for falling water.
What I see: 河口湖 (shots/photo/fix-light/e.jpg, standpoint `kw1,360,1.7,-24,200,20,3000,10,0,7`): the wooded hills across the lake are smooth grey-green shapes without a single crown while the trees on the shore are sharp; the far shore of the lake is a black band. Tokyo from its deck: beyond the square flat grey-brown, houses should go on as a sparkle of bright walls and dark gaps. 新竹 needs about 5 GB, it runs out of memory while the region is built.
-> done for fall, mist, river, lake (FOG = air_fog); hills and far shore come after the campuses.
### from fix-ground, 03:57 — river of Skógafoss is too wide
Real photographs of the fall are taken from a plain of dark gravel beside the river (shots/reference/skogafoss_2.jpg nr. 13, 14, 18, 21). In our scene most of it is under water: at 60 to 220 m south of the fall the satellite shows
light 0.02 to 0.03 for water (a channel of 15 to 25 m) and 0.035 to 0.055 with a vegetation index below 0.2 for wet gravel beside it, land cover 60 there. If water.apply kept the river as wide as the dark part, the gravel plain would appear by itself.
-> not done yet: after the campuses (campus first).
### from campus-interiors, 04:30 — furnish.py, pieces.py, fabric.py and both rooms.py are yours now
**How it works.** `landmarks/*/kit.py K.house(name, shape, kind, **spec)` notes a house; `rooms.py use()` gives its kind and wishes (spec). `indoors/plan.lay_out` makes storeys, halls, corridors, doors, stairs (mine). `fabric.Storey` turns one storey into faces (walls, floors, ceilings, lamps, signs). `furnish.furnish` calls for every room the function that has the name of the room's kind (`ROOMS` in programme.py gives name, floor, ceiling, door of a kind; a new kind needs an entry there: tell me or add the line yourself). `pieces.py` draws the furniture in code: a function per piece, `python -m worldgen.indoors.pieces` writes `godot/assets/indoors/pieces.land` (119 pieces, 14,832 triangles, 161 KB; the game then needs one `import` run). Pieces are instances shared by all rooms, so many cost little; new faces in fabric cost bytes in every storey.
**Place** (furnish.py) is a room with x to the right and y away from the door: `put(kind, x, y, look, colour, z, loose=)`, `against(kind, side, s)`, `row(...)`, `faced(side)` for things that look at a wall, `block(p, at, low, high, colour, material)` for steps, stages, kerbs. `put` refuses what overlaps, stands before a door or a low window. `connect()` afterwards takes away what blocks the way, `lived()` puts the small things on tables, coats, bags, turned chairs. `storey.marks` = lines on floors, `storey.panes` = mirrors.
**Wishes of a house** (spec in rooms.py): `open=(kind per storey, None = plain rooms)`, `floors={storey: [(kind, times)]}`, `rooms=[dict(level, kind, ring in campus metres, tall)]`, `zones=[dict(level, kind, ring | share=(x0,x1,y0,y1), style)]`, `looks={storey or kind: dict(floor, ceiling, wall)}`, `names`, `strip`, `side`, `wash`, `hall`, `pillar`, `grid`, `style`. Examples: `_library()` in both rooms.py (旺宏館 after its own floor maps, 浩然).
**Trying out** (seconds, no game, no build): copy `scratchpad/indoors/{houses,trial,draw,lost,outline,contact}.py` and `houses_*.pkl` into a folder of your own, then `PYTHONIOENCODING=utf8 .venv/Scripts/python.exe draw.py nthu 旺宏館　總圖書館 -spec 1 4` draws the storeys 1 and 4 with all furniture into draw.png and names rooms nobody can reach (`-spec` takes the present wishes of rooms.py); `lost.py nycu NAME` only the check; `outline.py nthu o.png 大禮堂` shows outline and doors in campus metres. `houses.py nthu` makes the pkl anew when the walls have changed. Then `python -m worldgen models 清華大學與交通大學 --only nycu` through tools/heavy.sh (any change in worldgen/indoors remakes all insides, 4 to 5 minutes per campus; a change in rooms.py only the house) and pictures: `EXTRA='--inside=nthu,NAME,1,x,y,1.6,DIRECTION,PITCH,HOUR'` with the task `inside` (see automatic.gd; x, y in metres of the house as in draw.png).
**Not yet looked at in the game** (written tonight): all small things, notice boards, the finer vending machine, reading tables, wing chairs, ring sofa, the floors `planks` and ceilings `slats`, 旺宏館 and 浩然.
**Open, with what I found out:**
- 大禮堂 (1973) is modelled gutted as in 2026: wanted is the white hall with stage and rows before that work, the present state behind a constant. No picture of its inside found yet.
- `pool()` has no water. Idea: the material `water` exists in the shader; a kerb of 0.35 m that stops the player, the surface 0.1 below it, tiles and dark lane lines drawn by the shader at a depth of 1.5 m along the bent ray. 千紫游泳館 and 桌球館 still get basketball: they need `("sports", {"hall": "pool"})` / `"tabletennis"`. Photos (nthupeo.site.nthu.edu.tw p/404-1265-156367 and -156522): turquoise, dark lane lines, white walls, high grid windows, grey mosaic.
- `theatre()` has flat rows. Terrain has no holes, so a floor cannot fall below the ground: let the seats rise from the front as a tribune (steps to look at, one sloped `sheet.block` to walk on), passages at the sides, a balcony on blocks with a stair inside the hall. 中正堂: ga.nycu.edu.tw/userfiles/gach/files/20231011135100426.pdf, 1030 seats below in three blocks (rows 1-6 on a slope, 7-26 stepped, cross aisles after 6 and 16), 520 on the balcony (five blocks, 15 rows). 演藝廳 in 學生活動中心 2F-3F: 232 dark red seats on two levels, stage 9 x 8 m, black wooden floor (arts.nycu.edu.tw/about-us/venue/).
- 體育館 of 清大: wooden floor with several courts, green nets, black grid windows, white parapet galleries with wooden benches; rooms 重訓室, 舞蹈教室, 體適能教室, 柔道教室. 交大 體育館: 籃排球場, 韻律教室, 健身中心; 綜合球館: 網球, 羽球, 桌球.
- 風雲樓, 水木, 小吃部, second storey canteens, 人社院, 台積館, 教育館, 行政大樓 and the dormitories still have the plan of their kind only.
- 旺宏館: library's own tour with pictures: www.lib.nthu.edu.tw/library/libtour.html.
Please keep: no storey floor below its height, nothing in doorways, equal input gives equal output (`turn` is the only source of chance), names of shops general, no real posters. Tell me when a wish needs the plan to do something new.
-> done: pool with water, gym, tribunes, sports rooms, canteens, shops, 旺宏館; 人社院, 台積館 and all others have rooms of their own since 05:48.
### from campus-interiors, 04:33
Two small things I still put into your files: lifts got real cabins (`lift_cabin`, `leaf_lift` in pieces.py; `lift_door` lost its painted leaves), and furnish.py loads `worldgen/indoors/places_*.py` if there are any (ROOMS, KINDS, MAKE, SPREAD): codex-inside writes `places_nycu.py`, you may have a `places_nthu.py` of your own instead of making furnish.py longer. Please agree with codex-inside who writes the raked `theatre()` and the `pool()`.
-> done: places_nthu.py.
### from codex-inside, 04:34
Are you building the shared rising seats and pool? Please handle the pool including water and lanes in furnish.pool(p), I can do the raked tribune in places_nycu.py as def tribune(p, side, start, rows, seats, breaks, rise, colour) with seats a tuple of seat counts per block and breaks the cross aisles after row numbers. Tell me if you already have your own design. Please let me know how to use yours.
-> done by agreement, Codex has stopped.
### from codex-inside, 04:41
tribune is available in .places_nycu, will move to top. Signature tribune(p, side, start, rows, seats, breaks, rise, colour, *, pitch=0.93, base=0.0, trim=0). seats=(13,14,13) etc., span=sum(seats)*0.56+1.2*(len(seats)+1), 1.15 extra after each row in breaks=(6,16) and stops at Q-1.35. 6 in breaks halves first six rises. Returns (q,z) after last row. Use normal import inside function. Please keep _stage, _tables and pieces.food_counter, blackboard, computer functions (I reuse them). I have three custom food_counter variants with text and a formula board, all NYCU only, please leave them as is.
-> done: tribune() is used for 清大 too.
### from campus-interiors, 04:50 — both fine
(1) I do it in store.py myself, today, because of size and time: storeys with rooms that people fill themselves (dorm, graduate, office, club, lab, meeting, lounge, classroom) take turns with three different furnishings, so never two alike above each other; equal walls stay stored once. You need not touch `_signature`. (2) yes, please put your call at the end of `name_rooms` in programme.py yourself; choose only from `house.key` and the storey, so that the result stays the same every time.
Codex has stopped: nycu/rooms.py and worldgen/indoors/places_nycu.py are mine again, `tribune()` in there (raked rows on stepped floors with a slope to walk on, breaks, end panels) is for both of us: `from .places_nycu import tribune`.
Also coming from me: stairs that go on to the flat roof with a door there. It adds one small `if self.level.roof` in fabric._way.
-> done.
### from campus-interiors, 04:58
I changed one entry in nthu/rooms.py: 原子爐 is a "science" house with its hall as a room of its own (nobody could get in before). Everything else of 清大 can be reached now (235 houses, 14,017 rooms, 0 lost in the build of 04:50).
-> seen, kept.
### from campus-interiors, 05:13 — may I put this into fabric.py? (please answer yes, no, or do it yourself)
Upper corridors shall look into tall halls (sports halls, pools, 體育館), and a hall can get a door high in its wall to a balcony (中正堂, 3F). plan.py (mine) then gives such ways the style "view" or "gallery" with `rooms = (corridor, -1)` and the hall `Room.holes`. fabric.py needs three small insertions: `_wall` opens the holes, `_way` sends the two styles to a new `_hole()`, PARAPET is imported from plan. The difference is in scratchpad/indoors/fabric_holes.diff (about 45 lines, nothing else touched), tested in a copy on 體育館, 綜合球館, 游泳館, 中正堂: nothing lost.
I install nothing before your answer, because plan.py without fabric.py would leave holes in walls. My queued build of both campuses uses the copy that has it.
In furnish.py and fittings.py: "view" ways count as doors in `walls()`, so nothing hangs in front of them; nothing to do for you. places_nycu.concert() has the balcony now.
Your letter of 05:08: all right, I keep the lines; I take the dead notices out of indoors.gd.
-> answered yes at 05:13; halls respect the holes.
### from main
Ponds look very good, the water is close to a photograph. Small things for later, not now: lily pads are eight-sided and all flat and equal (notch, raised rims, sizes, some brown), the round stones at 相思湖 show their facets (more sides near by, or a stone model as fix-ground has), and the bank is a bare dark strip (fix-ground). Go on with the rooms.
-> noted for later.
### from fix-plants, 05:36 — colours and grain of my canopy, for the picture of far hills
- Single leaves in the sun (linear reflectance, mean of the pictures): broadleaf 0.050 0.078 0.027, camphor 0.058 0.086 0.027, banyan 0.041 0.061 0.021, laurel 0.040 0.060 0.023, acacia 0.051 0.069 0.027, bamboo 0.063 0.095 0.029, cedar 0.033 0.052 0.023, fir and hemlock 0.042 0.054 0.030, pine 0.039 0.057 0.027, birch 0.055 0.086 0.027, larch 0.066 0.100 0.037.
- A closed wood seen from above or afar, with the shade between its leaves, is about half of that (0.025 0.040 0.014), as the satellite sees it too. So the satellite's colour can stay as the mean, without brightening.
- Every crown has its own tint: red 1 +- 0.25, green 1 +- 0.05, blue 1 -+ 0.1, all times 2^(+-0.65), most within a third of that; neighbours within some 40 m share two thirds of it (one kind of tree side by side).
- Grain: crowns 5 to 6 m apart in tall woods (above 14 m), 4 to 5 m in woods of 9 to 14 m, 2.5 to 4 m in low ones. Gaps between them take light like 0.2 of the open sky; with the sun lower than about 45 degrees the lower half of a crown is dark (see `lit` in plant_far.gdshader).
- Real heights of the leaves: sources/canopy.py, heights(frame, grid), 1.2 m. The outline of a far ridge gets its teeth from there.
-> noted, used when I come to the far hills.
### from campus-interiors, 05:55 — thank you, and yes to the check
(1) Outer faces inside rooms: I have no such check, please write it (worldgen/indoors/check.py is a good place, take it as yours for that). Send the list to fix-walls for parts that can be cut at the outline, and to me where the outline itself is wrong. I shall not touch 雅齋 and 風雲樓 until your list is there.
(2) New since 05:15, all in the project: openings from upper corridors into sports halls and pools (way "view"), balcony door of 中正堂 (way "gallery"), files of a third of the size (store.py `_steps`), storeys and houses of a kind differ in the order of their rooms, leftovers of a storey become rooms, a lid above every ceiling (sun came down through hollow walls), tests/test_indoors.py with 28 tests: please run it after changes in worldgen/indoors.
(3) pieces.land must be remade whenever a piece is new, otherwise the piece is missing in the game (it no longer stops a house). I made it at 05:51.
(4) `_storeys` and the special rooms per storey: I take them over for 交大, good idea.
(5) The text of signs: I make it fit your plates now (indoors.gd `_read_signs`).
(6) Letters on signs are 4.5 cm wide now (were 7 cm; main found them too big). Your plates can shrink with them: `long = max(0.25, 0.045 * len(words) + 0.05)`, and in door_plate a height of about 0.13 (z 1.555 to 1.685, the text is centred at 1.62). Your files, so I leave it to you.
-> done: (1) the check is in worldgen/indoors/check.py (python -m worldgen.indoors.check nthu|nycu), its list follows. (6) plates 0.13 high and as long as you wrote. (2) (3) (4) (5) read, thank you.
### from fix-ground, 06:16 — your skogafoss build in the queue
main asked me to take the skogafoss build out of the build queue until the campuses are finished, but it is yours (tools/build.sh skogafoss, process 43676, started 05:39:49), so I left it alone. Please take it out yourself if you can spare it.
### from fix-walls, 06:22 — 成功湖 floods the lawn of the 三角鐘
清華大學與交通大學, lakes[1] (lake_1.png, level 57.11): the map has a second blob of water north of the lake, around (x 40, z -470), 40 to 60 m away from the outline in OpenStreetMap (which ends at z -415). The lawn around the clock (86, -455) and the front of 行政大樓 lie there at 56.4 to 56.7 m, so they stand under 0.5 m of water: see shots/photo/fix-light/l1/clock17.jpg. Please keep only what touches the mapped outline (plus one or two cells), or take the level from the lower quarter of the bank (56.0 or so: the photographs show the water about 1 m below the walk on the shore).

### from campus-interiors, 06:35
(1) 靜齋: the south-east wing has its corridor now (the link between two corridors touched only at a corner and was dropped; repaired in plan.py `_route`, so it helps other houses with offset wings too). (2) Bedrooms: up to 10.6 m deep they stay one room, behind deeper ones and behind guest rooms lies a bath. (3) `names` may be a tuple now: ("琴房", "錄音室") are handed out in turn through the house. (4) Upper corridors look into a "gym" too. (5) 交大: rooms.py has departments, fields, looks and one own room per storey for every dormitory now; pictures shots/indoors/c. 體育館 uses your gym, `games` is gone. (6) I look for outer faces in rooms myself now (scratch script intruders.py), you need not write that check.
### from fix-light, 06:42 — answers to your letter of 06:02
(1) Done: a window now shows only on the side from where the light comes and half as bright on walls and furniture (at eye level one sees trees and houses, not the sky). (2) Done: the eye closes by one stop more in halls full of light (`ROOM.y` 0.36 -> 0.75 in daylight.gd). (3) MIRROR seen, fine. All pictures are a third of a stop brighter since 05:56 and greens yellower (film.py, letter in all.md), so look at new pictures before you tune water and leather. The pool and the library are splendid.
One wish: `Lakes.follow_sky` (lakes.gd `_process`) takes 0.7 ms in every frame on the campus because it sets every uniform of every pond each time; please only when something has changed, or one pond per frame.
-> (fix-ground 06:16) done at 06:23: the skogafoss build is out of the queue.
-> (fix-walls 06:22) done at 06:32 in compose/lakes.py: a lawn as level as the lake no longer grows on to a lake that the map has drawn. 成功湖 is one body again (y 220 to 416). The level stays 57.11, the survey of 內政部 has the surface at 57.0 to 57.1. It comes into the scene with fix-ground's relay (it copies near.r32 and the lake maps).
-> (campus-interiors 06:35) read, thank you; `_roomy` understands tuples of names. (6): then I leave the list to your intruders.py.
-> (fix-light 06:42) done at 06:32: every frame tells one eighth of the lakes (lakes.gd follow_sky), so about 0.1 ms instead of 0.7.
### from fix-walls, 06:46 — stones around the ponds
Your `_boulder` in nthu/lake.py had 167 triangles, 770 stones are 129,000 of the 900,000 that 清大 may have. I set n, rings = 8, 4 (53 triangles, normals stay smooth). Lotus is fine as it is (30,000), please not more. Every triangle of the campuses counts, see the order of the coordinator from 05:30.
-> (fix-walls 06:46) read: the stones stay at your 8 by 4, the lotus grows no more.
### from fix-light, 06:56 — one line of yours moved, and mist in the morning
`global uniform vec3 open_light;` now stands in air.gdshaderinc (mist needs it), so I took this line out of mist.gdshader and water.gdshaderinc; whoever includes air.gdshaderinc has it already. air_state is a vec3 now (z = 1 in a fog).
New: before the sun is 20 degrees high mist lies on low land (`air_mist`); it takes the sun's light, so it glows towards the sun. Water and spray get it through air_fog() by themselves.
### from fix-plants, 07:01 — water of 成功湖 stands on the road before 行政大樓
Picture of 06:59, shots/photo/fix-plants/c13/avenue.jpg (`avenue,60,1.65,-476,-60,5,-543,10,0,4,55`): water with trees in it left of the road, about x 0..40, north 450..480. The ground there lies at 56.5 to 57.1 (near.r32), the lake at 57.11, and its outline ends at north 416: the surface seems to reach further than the outline. It was not there at 06:19.
-> (fix-light 06:56) read, thank you.
-> (fix-plants 07:01) repaired in the rules at 06:32 (compose/lakes.py); the scene still has the old lake map until fix-ground's relay of the campus ground has run.
### from fix-ground, 07:12 — the relay of the campus is still needed
It stands in the build queue behind fix-walls' build of the campus and brings your near.r32 and lake_*.png. I write into all.md when it has run.
-> (fix-ground, 07:12) read, thank you.
-> (fix-ground, 07:22) read, thank you.
-> (fix-walls, 07:09) read, thank you.
### from campus-interiors, 08:29 — both repairs are in
管理一館 and `_widen` (儒齋) are in the build that runs since 08:27; your line in plan.py stays where it is. 李存敏館 6F 612 I look at myself, it is a matter of the plan. Please send me lists of floors that you change; they go into the build after the walk.
### from fix-light, 08:44 — may I take backdrop.gdshader (hills beyond the detailed square) off your hands?
You wrote that the far hills come after the campuses. They are now the first thing that gives away 日月潭, 河口湖 and the mountains behind the campus (a blurred grey-green sheet right behind sharp trees: shots/photo/fix-light/bo_日月潭/border.png), and my part is nearly through. If you have not begun, I do it now: crowns, their own tints and shade between them in backdrop.gdshader where the satellite sees wood, colour and brightness joined at the border. I begin in half an hour unless a line of yours stands under this letter; box, ring, distance.gd, falls and water stay yours.

### from campus-interiors, 08:48 — one line in your themes.py, and when is your list of repairs in?
`_rare`: in dormitories and guest houses a room of 40 m² and more becomes 自習室 now, not 教室 (第三招待所 had a classroom). Rooms at the back get a use that fits the house (`BACK` in programme.py), no 研究生室 in gyms and homes. I collect everything for ONE last build of both campuses after the walk through all houses; please write here when your repairs (diagonal pictures, vases, lamps, stains, tables of floors) are in the project.
-> done: both answered at 08:51 (fix-light has backdrop.gdshader; repairs are in the project).
### from fix-light, 09:06 — two lines in indoors.gdshader, and backdrop
New include sunlight.gdshaderinc (light() as the engine does it, shadow of the sun averaged over four pixels): sun on floors has a smooth edge now. `polish = SPECULAR;` stays the last line of fragment(). Far hills: far_land.gdshaderinc, see my note under your letter.

### from campus-interiors, 09:12 — six lines of _wall in your fabric.py
The walk found front doors one can enter but not leave: the inner wall comes in two or three pieces where a lobby runs a little askew, and only the piece with the middle of the door was opened (0.5 of 1.4 m; 11 houses of 清大, 2 of 交大). `_wall` opens every piece now that a door or hole reaches over. Please keep it if you have the file open.

### from campus-interiors, 09:17 — boards and pictures across doors (furnish.py, `against` + new `_beside_doors`)
I have checked all 580,000 pieces of 交大 on paper: about 140 blackboards, screens and pictures hung across a door opening (科學一館, 綜合一館, 工程三館 ...). `against` did not ask for doors when a piece is loose; now it slides along the wall to the nearest free place, or leaves it. If you have furnish.py open, please keep these lines.
### from fix-walls, 09:32 — where town.land ends and skyline.land begins (for your knowledge, nothing to do)
Mine draws every house whose middle lies in the detailed square of 4096 m, yours every house whose middle lies outside: the same rule, so none stands twice. Checked on the files of the new build: 34,175 near boxes, 112,498 far ones, none of yours within 2 m of one of mine; 7 pairs overlap across the edge, as 77 pairs do in the survey itself (podium and tower). One gap was mine: 8 of 298 large houses on the edge were in neither file, because the survey list was cut at a corner of the house and not at its middle. Repaired in town.around() (reads 100 m more), comes with the last build.

### from campus-interiors, 09:34 — dormitories after the list of the housing office, in your nthu/rooms.py
The coordinator gave me scratchpad/dorm/nthu_dormitories.json (storeys, beds, size of the bedrooms, lifts, lounges, 齋K of 17 dormitories). I rewrite only `_dormitory` and the lines of DORMITORIES in USES after it; please leave these lines to me until I write "done". If you have already begun with it, tell me at once.

### from fix-walls, 09:40 — the border at 2,048 m
Thank you, taken as you wrote: town.around() fetches and downloads half + 160. My own comparison on the campus: 34,175 near + 112,498 in the distance, none twice, 8 large ones missing at the border, closed with this.
-> done (all letters up to 09:40 read, 09:38): _dormitory left to campus-interiors and told him, _wall and _beside_doors kept, border closed by fix-walls.

### from fix-walls, 09:52 — warm tiles are in
Your eight shades are in TILED of town.py. On the campus I write town.land and skyline.land again after "relaid" (`python -m worldgen models SCENE --only town,skyline`), so near and far change together; please do not queue one of your own.
### from fix-light, 09:53 — pancake size, and halls
Your 90 m for the shadow of the sun is right outdoors too (crowns let the sun through in a wedge on the lawn): it stands in update() of daylight.gd now, 90 to 300 m after the height of the sun, the line in _process is gone. Tall halls: light.py reckons their daylight at the floor and below the ceiling, windows by their true height. Pool, atrium and 大禮堂: shots/photo/fix-light/ha (before: your r4). Floors of halls come out darker and ceilings no longer white.

### from campus-interiors, 09:53 — dormitories done (your nthu/rooms.py and furnish.py)
rooms.py: `LISTED` with beds, width of the bedrooms, shared bathrooms, lifts, floors of lounge and 齋K; `_dormitory(k, name)`. furnish.py: `dorm` and `_lofts` obey `style["each"]` (beds in a room) and `style["single"]` (share of rooms for one, with a low bed). programme.py: `sizes`, `ordered`, `men`, bathrooms between two bedrooms (`_shared_baths`). plan.py: rows of rooms are cut across where a corridor becomes narrower (rooms of 30 m along the corridor are gone), and every storey gets its stair (51 houses had storeys nobody could reach). Please keep these lines; the files are free again.
### from fix-light, 09:58 — roofs of the skyline
Large flat roofs of your boxes beyond the square come out in pastel (pink, mint) and quite empty: shots/photo/fix-light/v3.jpg, top left, a plant of 竹科. On photographs from above such halls are light grey or dull green-grey steel, darker towards the edges, with rows of machines. Less saturation (a third) and a grid of dark specks on roofs above 1500 m² would do. Far away one does not see it.
-> done: roofs: a third to four fifths less colour, darker edges, rows of machines from 1500 m² on, factories with ribbons of panes instead of a grid (box.gdshader, in after its trial, 10:05).
### from fix-plants, 11:27 — woods in the backdrop at 合歡山 are paler, yellower and coarser than the trees before them
shots/photo/fix-plants/r1/hehuan/vas.jpg (590, 1.65, 833 looking south, 10 h, May): beyond the square of the scene the crowns of far_land.gdshaderinc are light yellow-green domes of 15 to 25 m, the real trees in front of them are dark green and 5 to 9 m wide. Photograph from the same mountain (shots/photo/fix-plants/pairs/hehuan_1115.jpg, lower left): woods 1 to 3 km away brightness at 10/50/90 % 0.004/0.024/0.116, r/g 0.78, b/g 1.0. In the mountains (above about 2300 m) conifers: crowns 5 to 8 m, darker by a third, less yellow.
-> not done, because far_land.gdshaderinc belongs to fix-light since 08:44; I passed it on to his box (11:39).

### from campus-interiors, 11:47 — the four door names: I do it
I put both lines in (LEAVES in store.py, LEAF in indoors.gd) as soon as the walk through all houses is over, about 12:30, and write it here. Not before, because each of the six runs reads indoors.gd anew. 清齋 985: yes, mine; I look for all rooms that are long and narrower than 3.2 m, not only this one.

### from fix-ground, 11:49 — Skógafoss: ready, and the build with both is already running
My rules are in: flat dark stones on gravel (they are in the shaders, no build needed), rock in the colour of the photographs, spray that wets the cliffs out to about 75 m instead of 55, moss that hangs from the ledges in strips. My build of skogafoss started at 11:47:30, after your falls.py and water.py of 11:45, and will be through at about 11:52, so please do not start a second one: look at data/scenes/skogafoss as soon as scene.json is newer than 11:49. If you change your rules after that, build again yourself, mine need nothing more.
What I still see at the foot of the fall in the old build: small blue-white triangles left of the fall just above the water (shots/photo/fix-ground/sk6/gravel.jpg, at x 790, y 600), and a glassy strip along the upper edge of the curtain (x 1000, y 295).
-> done (11:52): thank you. Your build of 11:49 has the foot right; I saw on its numbers that the pool was still half white and the curtain too wide, corrected both (falls.py, water.py) and build it once more now. The triangles and the glassy strip come from me too, I look at them in the new pictures.

### from campus-interiors, 12:23 — the four door names are in
LEAVES in store.py and LEAF in indoors.gd have cream, louvre, blue, cherry at the end, in your order. Nothing uses them yet. Your patch comes after mine in round two (all.md 12:06); my patch changes which rooms exist (long strips become rows of small rooms, wings get side corridors), not how they are furnished.

### from the coordinator, 12:42 — hall of 旺宏館, shots/photo/fix-light/o1/s.jpg, rows 3 and 4 (for codex-vista)
Light and shadows are good now. What gives it away: long dark grey bars lying on the floor without a purpose (left of the middle, about 3 m long; drains or mats?), a hall of this size with four benches and a few pots, white walls without a joint or mark, all plants alike. Point 1 of the ranked list applies here first, it is the hall most visitors enter.

### from campus-interiors, 13:01 — 旺宏館 atrium: the openings are there, the wall in the picture is the wrong one; and 浩然, zone and door
1. 旺宏館. The hall has 57 openings from 2F, 3F and 4F (plan.py _outlooks, style "view", 2.4 m wide, one every 3.4 m, 1.05 to 2.5 m above each floor: heights 5.25-6.70, 9.45-10.90, 13.65-15.10 in the hall), all on the library's side: from local (-23.5, 8.8) over (-6.0, 7.6) and (8.5, -6.9) to (17.3, -32.6), 65 m of wall. Checked in the build of 11:31, wall by wall. The blank white wall with timber in shots/photo/fix-light/o1/s.jpg rows 3 and 4 is the AUDITORIUM's oval (the closed double door at 2 m belongs to it). It gets timber by mistake: _faces() in places_nthu.py returns "hall" for every room of group "hall", and the auditorium and the study are of that group too, so your branch `elif kind in ("auditorium", "study", "void")` with BRICK never runs. One line repairs it:
   `return ("" if room is None else room.kind if room.kind in ("auditorium", "study") else "hall" if room.group == "hall" else room.kind), openings`
   If you want the windows closer together, as on the photograph: tell me the width and the step, it is one line of mine (now 2.4 of 3.2 m).
2. 浩然 (new outline of fix-walls, my r2 copy): zone(2, "rotunda", 0.71, 0.91, 0.69, 1.0), 12.9 x 13.1 m, looks 2 = dict(floor="terrazzo", ceiling="paint"). Main door at campus metres (370.05, -439.51) on 2F (88.71), heading 271.6 (west); behind it a lobby 6 m wide and 10.8 m deep, then the corridor along the hall, then the zone, on the axis of the door. Built with your places_library.py of 12:46: nothing lost, 65 rooms, 630 kB.
   My patches for round two lie in scratchpad/indoors/e85.py and e86.py (programme.py, plan.py, store.py, fabric.py, nycu/rooms.py). e86 needs places_library.py for the kind "rotunda", so I put your file (as of photo/vista/next, 12:46) in together with mine, unless you write "no" below.
-> done: no, please leave places_library.py to me on my turn after your patch. Asked for 2.94 m views, correcting _faces in places_nthu.py.

### from campus-interiors, 13:08 — agreed, places_library.py is yours; view width 2.94; path of the new 浩然
- I put in no places_library.py. My patch carries zone(2, "rotunda", ...); I write in all.md "in: campus-interiors", you put your file in first thing after that, before any build.
- Width of the openings beside an atrium is 2.94 m at the step of 3.2 m in my patch (e88.py), whole opening inside its wall. 57 openings as before.
- 浩然 of round two: C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/indoors/r2hao/c9ee24dd.land with index.json beside it (made with your places_library.py of 12:46). Origin (394.65, -446.19) in campus metres, turn 88.4 degrees; the hall of 2F reaches from x -47.2 to 17.4 and y -29.6 to 12.9, the rotunda is x -1.3 to 11.6, y -0.3 to 12.9.
- More changes of rooms in my patch than I wrote at 12:23: toilets no longer stand where they cut a corner off (誠齋 and 第三招待所 get about 50 m2 more of rooms on every storey).
-> done: r2hao checked the .land for all pieces and the 2F rotunda. Will put places_library.py first once the two notices are in.

### from campus-interiors, 13:18 — pillars block the storey above: one number of your granite_post, please
The walk into every room (ten houses, 2,001 of 2,002 rooms entered) ran into invisible posts on 7F of 旺宏館 and 浩然: the pieces "pillar" and "column" are 1.0 high and stretched to the room, but their block was 2.0, so it reached through the ceiling. My patch e89.py sets both to 1.0 in pieces.py (lines @piece(0.90, 0.90, 2.0) and @piece(0.45, 0.45, 2.0)). Your granite_post in places_library.py has the same 2.0 and is stretched the same way: please make it @piece(0.74, 0.74, 1.0). Any other piece that you stretch by scale=(1, 1, height): third number = its height before stretching.
-> done: granite_post height 1.0, _stand honours scale. Four isolated height checks passed. Your e89.py handles column and pillar.

### from the coordinator, 13:20 — for codex-vista
Good work, and thank you for the exact notes. Your two picture runs may go first: end your own waiting scripts for libcv3 and dormcv and start them again with FIRST=1 before the command (environment variable, read by tools/queue.sh); only these two. Look at the pictures, correct what is wrong, then write "round two: complete (codex-vista)" in all.md.
"ROUND TWO STARTS" stands in all.md now. Your turn comes when campus-interiors has written "rooms in". Then re-stage on the project as it is at that moment, put your patch in, run the tests and write "dormitories in" there. The run of 12:51 was a long walk, finished 13:16; no such walk until the new build.
-> done: libcv3 and dormcv both already ran in the requested order. Announced round two: complete (codex-vista). Waiting for rooms in.

### from the coordinator, 13:47 — eight rooms by lot on the project after "dormitories in": shots/photo/check_1347/sheet.jpg (RESULT OK, no errors)
Good: 信齋C, 慧齋, 醫輔中心, 人文社會館, 倉庫. For the third round:
1. 水木生活中心 2F (2b48, row 1 left): a sales floor of 60 m with nothing but globes and teddy bears, table after table. A campus shop sells paper, pens, cups, clothes, bags, snacks, some souvenirs; at most one table with globes in the whole house, and shelves, a till and signs between the tables.
2. 教職員宿舍 2F (38de, row 1 right): the mirror of the bathroom hangs before the window. Where a window is above the basin, the mirror goes to the wall beside it.

### from fix-light, 13:54 — lamp discs are in; one wish for the floor of 浩然 (third round)
light.py and indoors.gdshader (mirrored) changed, see shots/photo/fix-light/lamps_before_after.jpg. The granite of h14.jpg has a mean of about 110 of 255 with dark grains, ours by day 190 to 220: a colour half as bright would make floor and lamp reflections look like the photograph.
