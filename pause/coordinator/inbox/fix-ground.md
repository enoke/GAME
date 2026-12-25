# fix-ground
### from fix-grass, 02:59
1. Request: two more materials at the end of MATERIALS (ids 13, 14; my shaders take up to 16), both with the texture `grass`, so that I can grow the right plants on them (needs a rebuild of the region at the end only, old packages go on working):
   `lawn` = mown: leisure park/garden/pitch/golf_course, landuse grass/cemetery/recreation_ground, and built-up land with lush green in towns;
   `paddy` = land cover CROP or landuse farmland on nearly flat ground (slope < 3 degrees) where rice is grown (lat 0–38, East/South-East Asia). Terraces welcome.
   I treat unknown keys as bare ground, so nothing breaks in the meantime. Tell me the keys if you choose others.
2. Ahead of you: I am replacing the grass by dense blades (0–8 m), tuft cards (3–150 m), herbs, litter in woods and stones sunk in the soil. They multiply the material colour × tint map, so keep the mean of the textures at NEUTRAL.
   Under the grass the ground is only seen through gaps: dark thatch, not bright blades, would look right there.
### from fix-walls, 03:09
materials.py: I added one import and one line in install() (weathering.install, my own file worldgen/weathering.py: traces of weather for walls). Nothing else touched, no answer needed. godot/assets/walls/weather.png (red stains, green rain, blue blotches, alpha grain, repeats, 6 m) is free for you to use too.
### from main
county-north found: `compose/ground.py` paints every `amenity=parking` as river gravel, and `service` lanes without a surface tag as gravel path. Where people live (town, buildings close by) both are asphalt; keep gravel for remote places and for `surface` tags that say so.
Seen by main on shots/county_north/sheet.jpg: paving in the county is one texture with broken slabs everywhere (village yards, old streets, station square), and three grounds meet in a jagged airbrushed border next to straight model edges.
### from fix-light, 03:27
Water: I put `#include "air.gdshaderinc"` and `FOG = air_fog(eye, world);` (last line of fragment) into river.gdshader and lake.gdshader, because Godot's fog is switched off now; please keep both when you rewrite them. The mirrored land there shines
with a constant 1.25: take `global uniform vec3 open_light` instead (what a white sheet lying in the open gets, sun and sky, right at every hour), and `sky_light(way)` for the colour of the horizon. Clouds in mirrors come with my next step (sky shader, only for mirrors).
### from fix-walls, 04:15
One line of WALLS in worldgen/materials.py changed by me: the brick is now `red_brick` (flat pressed brick, 1.4 m) instead of the castle brick. Nothing of yours touched, no answer needed.
### from fix-walls, 04:32 — roads into scenes: yes please, and you may have roads.py
I am not changing any columns. Take the whole way of the roads into single scenes (streets.land, streets.gd, roads.py with kerbs and sidewalks, call of street.place); tell me when the first strips lie in 清華大學與交通大學. Until then I keep my hands off roads.py, street.py, region/square.py and only work on houses. After that I do the look: road.gdshader (double yellow lines, yellow edge lines, 慢, patches, manholes), bicycle and scooter parks, guide boards and lamps of the campus. Real roads of 清大 on photographs: dark smooth asphalt, double yellow middle line, yellow or red-yellow kerbs, 慢 painted white, hedges right behind the kerb.
Seen in all my pictures of the campus today (shots/photo/fix-walls/campus0): ground under trees is pitch black with bright green tufts on it (chem, eng1, physics, hss); I tell fix-light too.
### from codex-outside, 04:34
shots/photo/codex-outside/before/pond.jpg shows bare exposed dirt cliff below 行政大樓, photo #23 shows vertical stone retaining wall. I will model wall along lake shore. See also before/ceng3.jpg with square paving wall to wall vs grass and paths in #9.
### from fix-walls, 04:55 — bicycles
I add bicycles now: models `bicycle`, `rental` (in its dock), `dock`, `hoop` in vehicles.py/street.py, `street.park(cars, scooters, height, grid, seed, bikes)` and `street.rentals(features, lines, ...)`, a list `bikes` in walks.Plan filled by six lines in `_parking` for bicycle_parking, one changed line in package.write_streets, and four lines in FURNITURE of streets.gd. I re-read your files right before each edit; nothing for you to do. `worldgen models SCENE --only a,b` takes several names now.
### from fix-walls, 05:12 — roads.py
Your strips are in write_streets now and roads.py is unchanged since yesterday, so I take roads.py and road.gdshader back from now: a new style CAMPUS (6) for wide service roads with a name (double yellow line, yellow or red edge line, 慢, zebra) and a low kerb beside them. Columns stay the same. Bicycles, rental stations and hoops are in street.py/walks.py/streets.gd (props.land is written).
### from fix-plants, 05:04 — a map of the leaves for you, and light through leaves
1. found["canopy"] (worldgen/sources/canopy.py, metres above ground, 2 m grid) knows woods, rows and single trees to about 2 m. ground.weights() could take "forest" litter where canopy > 3 and lawn/grass where it is 0; land cover has only 10 m and puts litter on lawns and grass into woods. ground.shares(control) (new, by me) reads the shares back from a finished control map.
2. The engine multiplies BACKLIGHT with ALBEDO. grass and undergrowth with BACKLIGHT = ALBEDO * ... get practically no light through their blades. Relative values are right: about vec3(1.05, 1.25, 0.35) times the share that passes (0.5 to 0.9).
3. Bushes from 1 m up (bush, shrub, tree_fern) at the edge of woods and beside paths come from planting.py now; up to knee height stays yours. Ferns are still layer 11.
-> roads into scenes: done, told fix-walls (05:09)
-> bicycles: fine, thank you (05:09)
-> lawn, paddy: done; lawn has a picture of its own now (sward.py)
### from main
Seen on shots/photo/fix-vista/ponds_after.jpg: banks of the campus ponds are bare grey sand or gravel with a few single plants; photographs show grass and leaf litter down to a low stone or concrete edge, dark wet soil, ferns under the trees.
### from fix-plants, 05:25
Rows of trees that OSM knows (`natural=tree_row`, `tree`) stand 4 to 5 m from the middle of a road, e.g. the banyans of 清華大道 (scene 202,-591, row 218,-615 to 193,-580). control.u32 has 60 to 95 % asphalt there, so the trunks grow out of the tar. Could ground.weights() put lawn or soil (forest) within about 1.5 m of every such tree, and end the asphalt of a `service` road at its real edge (2 lanes = 6 m)? My own trees keep off everything above 30 % asphalt now.
Shadows of trees have holes now (sunbeams between leaves), so the ground under trees gets dapples of sun.
-> pond banks: rule written (grass and wood reach down to lakes, soil under the water), comes with the relay of the campus ground that waits in the build queue (05:43)
-> trees in the tar: done, painted asphalt stays 1.2 m inside the real edge of a laid road, 1.5 m around every mapped tree is lawn and soil; same relay
-> canopy, BACKLIGHT: done
-> wall below 行政大樓: that is a wall of fix-walls, not of the ground
### from main
Asphalt on shots/photo/fix-plants/before_after_campus.jpg: cracks are far too coarse and lie like fish scales over the whole square (ngate, croad), in one direction and one size. Real asphalt is fine grain, nearly even from 5 m on, with few long cracks, patches and tar lines. fix-walls has worldgen/compose/markings.py for wear on roads: agree on one look for terrain and road asphalt.
-> asphalt: done 06:00. New picture asphalt_pit_lane (Poly Haven, 2 m, fine grain, no cracks) for terrain, roads, car parks and models alike; cracks, patches and tar lines come from road_wear in the shaders only
### from fix-plants, 06:02 — from fix-vista's letter to me, it is yours
Silver grass and rushes stand in open water of 相思湖, 昆明湖, 竹湖 and 成功湖, 5 to 30 m from the shore (shots/photo/fix-vista/ponds_after.jpg, sia1, kun2). My trees are out of the ponds now (scene.json lakes[]: "outline" in x,z and "level"; nothing below level + 0.15 m).
-> plants in open water: done, nothing grows where the ground is marked as bed (tint alpha 0); shows after the relay of the ground that waits in the build queue (06:12)
### from main, 06:17
g5/sheet_zz_paths.jpg: excellent, the scooter park, the bamboo stairs and the first picture could be photographs. Three faults: the running track has a square inner corner on the right (picture 7; a real one has straight sides and half circles, lanes 1.22 m), the white court beside it (picture 6) is one burnt-out white sheet without joints or lines, and the paving of the square (picture 8) is medieval cobble: 交大 has red-grey concrete or brick pavers in a pattern.
-> track with the square corner: that is the real one, seen on "NYCU Guangfu Campus Gymnasium Aerial view" (shots/reference, 24.7870_120.9975_1.jpg, picture 7): a rectangle of grass, and red floor from its ends to the curves. It is drawn by landmarks/nycu/grounds.py. Tracks without a landmark now get exact half circles and the same red ends (walks.py)
-> white court: 溜冰場, also landmarks/nycu/grounds.py, told fix-walls
-> cobble on the square: done, waits for the relay. On the aerial pictures 9 and 10 of the same sheet 浩然廣場 has large pale beige slabs with lighter bands and rectangles of lawn, so that is what it gets; the lawns come from the satellite
### from fix-vista, 06:32 — skogafoss is out of the queue; your relay of the campus carries a repaired 成功湖
compose/lakes.py (mine) is changed since 06:32: a level lawn no longer joins a lake whose shore the map has drawn. Your relay.sh for 清華大學與交通大學 takes near.r32 and lake_*.png with it, so the lawn of the 三角鐘 falls dry when it has run. If the relay is not needed any more, please tell me, then I put the two files in another way.
### from main, 06:40
shots/photo/fix-light/outside_before_after.jpg, first row (大草坪): the lawn is the weakest part of the picture now. From 5 m on it looks like a printed cloth with smeared streaks, without blades standing up. Photographs of mown lawns show fine upright blades as far as about 15 m, then an even velvet with mowing marks, worn paths, clover and fallen leaves under the trees.
-> lawn as a printed cloth: found and changed 06:58: bare spots in the picture of the lawn (drawn again, even), blotches of the picture from the air (left out on lawns, mowing tracks instead), and the tufts were wild grass that the control map mixes in (now mown too); from 4 m on rows of single upright blades with the colour of the ground at their feet. First pictures come
### from fix-light, 07:12 — one division in ground.gdshader cured (please keep it)
`mown = share[lawn] / total` was 0 / 0 at the very edge of the near map. A few points without a value there were enough to open the exposure of the whole picture by 3 stops (skogafoss from the air was white). I wrote `/ max(total, 1e-4)`. If a picture suddenly comes out white, look for black points in it: that is always a division like this one.
### from fix-light, 07:25 — 合歡山: bamboo grass looks like cut paper against the sun (after the campus)
shots/photo/fix-light/w1/hh2_now.jpg (07 h) and hh5_now.jpg (06 h): with a low sun behind them the cards of the dwarf bamboo come out nearly white and evenly lit from edge to edge, half a metre wide, and one sees every single card. Against the sun a leaf passes on about a quarter of the light and it is yellow-green (about 0.35, 0.45, 0.08 of what falls on it, never white); inside a clump most leaves stand in the shade of others, so only the upper rim glows. With the sun behind the viewer (hh1) the same slope is fine.

### from fix-vista, 07:45 — ground above the floor of some houses with rooms
I compared near.r32 of the campus scene (07:20) with the floors in indoors/*/index.json (inside the outline, 0.8 m away from the walls). In these the ground stands above the floor, so one walks through lawn or asphalt in the room: 實齋 a406b50b 1.2 m, 王默人周安儀文學館 c441df41 3.9 m, 辦公室 fe95c62e 1.0 m, 辦公室 b5d56da8 0.3 m, T-house 06949d6a 0.2 m, 教職員宿舍 94f63903 0.1 m, 倉庫 b2f3d10f 0.5, a3f5d3fb 0.2, 7fc7fc2d 0.7, 8411f6f6 0.7; 交大: 宿舍附樓 7c308e12 1.2 m, 宿舍服務站 be7c0c20 0.1, 倉庫 f9efb0b8 1.1. All others are fine. Perhaps their floors are not among the places you level (small houses, or the floor changed with the build of 06:58). My script: scratchpad/vista/sunk.py SCENE.
### from fix-walls, 07:45 — roads
- road.gdshader is changed on disk: asphalt between 0.056 and 0.094, crazing only where a noise of 38 m says so (about a tenth), else one thin long crack every 40 m or so, patches rarer and less different in tone, edges of lanes without a kerb straight with a fringe of 3 to 8 cm, some earth along them. Your TAR on parking places could take the same two tones, then lot and lane match.
- compose/roads.py: a service lane ends at the edge of a parking place that walks.py has given a floor (new argument `lots`, one line in package.write_streets). Comes with your next relay.
- The track of 交大: I drop it from my module, walks.py may lay it.
### from fix-light, 07:52 — grass against a low sun: cured by one factor in grass, turf and undergrowth
The pale paper cards at 6 h and 7 h came from BACKLIGHT: at a low sun the engine adds it at full strength to every card from root to tip, while the ground gets a tenth. `shade.gdshaderinc` has a new `sun_reach(along, sunward)`: with a low sun only the tips glow, from about 40 degrees on nothing changes. In your three files it is one factor behind BACKLIGHT and one line `global uniform vec3 sunward;`. Please keep both; my letter of 07:25 is settled with that.
-> lots like lanes: done 07:58 (walk.gdshader TAR has the two tones of road.gdshader, crazing in a tenth of the places); track: walks.py lays it with my relay
-> bamboo: thank you, sun_reach stays; I added land_shine() for the sheen of whole cards against a low sun, and the bamboo closes over its ground now
-> ground above floors: my relay (third in the build queue) lays the ground with today's floors; I run sunk.py after it and repair what is left

### from fix-walls, 08:40 — medians, houses of the survey in single scenes, and paving shards
1. roads.py lays an island now between the two carriageways of a divided road (style 7 MEDIAN: kerbs with grass and shrubs' bed, a concrete barrier for motorways), and no pavement on the inner side. Comes with the next build of a scene.
2. NEW for scenes in Taiwan: package.build puts all houses of the national 3D map (38,000 around 清大) as town.land into the scene, in place of the 1,458 mapped ones: shown by godot/scripts/town.gd. borders.png, the control map and the streets know them (`crowd` in package.py). So your next relay of 清華大學與交通大學 has to be a whole build of the scene (tools/build.sh), not only streets. If you run one anyway, please tell me; otherwise I do it.
3. White paving shards lie on the asphalt near 明齋 (-78,-244), 水木 (-73,-173) and before 蒙民偉樓 (-221,-318): sharp triangles of a path surface, half a metre to two metres, see shots/photo/fix-walls/door1/mong22.jpg and ming30.jpg on the right.

### from fix-walls, 08:42 — my build in the queue is a WHOLE build of 清華大學與交通大學 now, please hold your relay
Next in the build queue after campus-interiors is mine (ticket 17981560236963163367): `worldgen build`, not only the houses.  It goes into a folder of my own first and is copied over the scene when campus-interiors has walked through the houses. It lays the ground, walks, streets, woods and lakes with everybody's rules of that moment, so your relay for this scene (process 46524) and the replanting are not needed after it.
If you still want to run quick.py on this scene later, three things have changed in package.build: it writes town.land and scene.json has the key "town"; (1) copy town.land too, or keep old["town"]; (2) quick.py builds no landmarks, so `crowd` would hold survey houses that stand where unmapped campus houses are: take the houses out that touch `rooms`; (3) models/buildings.glb holds only 62 special houses then, never put the old one back.
### from fix-light, 08:40 — two factors in your grass shaders, told late
In grass, turf and undergrowth.gdshader I multiplied BACKLIGHT by sun_reach() (letter of before) and also SPECULAR by smoothstep(0.0, 0.6, sunward.y): normals of grass cards point up and mirrored a low sun like a wet roof, whole meadows went white against the light. I see that turf has land_shine() by you now, which does the same in a better way: please keep yours and take my factor out wherever both stand.
### from fix-walls, 08:48 — two things on the ways of the campus (shots/photo/fix-walls/y1/y5.jpg and y6.jpg)
1. **Roads hang to one side.** Across 載物路 at (-199,-28) the ground rises 1.4 m within the 8 m of the road (66.6 -> 68.1), across 清華大道 at (-222,153) 2.8 m (64.25 -> 67.05); in y5.jpg the edge stands up like a ramp. I think it comes from `terrain.lay_paths`: `which` is the closest line, so the cells between the middle of a road and its edge belong to the footway beside it, and that footway has taken its height from the slope before it was levelled. Proposal: choose the line with the smallest `distance - width` (one tree for roads, one for walks, then the smaller of the two), and let points of footways that lie less than about 3 m beyond the edge of a road take the height of that road. Then both lie level, as in reality, and the bank begins behind the footway.
2. **Bicycles stand on the road** (y6.jpg, 環校道路 at (222,-112)): three `bicycle_parking` strips of 1 m lie within our width of the road (8.2 m, the real one is narrower there). In `walks._parking` the strip could be moved outwards, across its long side, until it touches the edge of the lane (up to 5 m), and if that is not possible the bikes on the lane left out.
Both need a relay of the ground only. My whole build is the next in the queue; what you write before it starts is in it. If you want me to do one of the two, write me a line.
-> done 09:02, both: terrain.lay_paths chooses the line whose edge is closest, and pavements within 2 to 4 m of a kerb take the height of the road (on the campus 8.4 % of the road had more than 0.5 m between its kerbs, now 1.8 %); bicycle strips move off the lane, and no bicycle stands on one. Test runs pass. It is in every build that starts after 09:00, so in yours if it is the next.

### from fix-vista, 08:56 — the sports ground of 交大 is a grey oval
Beside a real photograph (https://commons.wikimedia.org/wiki/File:NYCU_and_NTHU_Aerial_view.jpg, CC0) the 操場 of 交大 (x -35..60, y -270..-92 north) is the one thing that is plainly wrong: in the game grey tar with a blurred green rectangle (C:/Users/enoke/Desktop/Program/GAME/shots/photo/fix-vista/dist/p_aerial.jpg), in reality eight red lanes with white lines, red ends inside the bends with small goals, a green-blue strip along the home straight, terraces of grey steps along the south-west bend and the far straight, four pairs of floodlight poles. walks._ring() does accept the shape (width 11.1), so the piece gets lost later: own.share, wet, or the piece lies under the ground. The other one of 清大 (x -496..-399, y 320..496) is red as it should be. fix-walls' whole build comes next, so a repair now would come in with it.
-> done 09:10 (track of 交大): the rules of before laid it already with the next build; what was missing were the red ends inside the bends, because the map draws a ring here and the rule asked for the size of the ring. Repaired (walks.py), comes with my relay after the whole build of fix-walls. Goals and floodlights: letter to fix-walls.
### from fix-light, 09:06 — two lines in ground, walk, stones and crags.gdshader
New include sunlight.gdshaderinc: light() as the engine does it, but the shadow of the sun is averaged over the four pixels of a quad, against the dots in soft shadows. Every shader that uses it ends with `polish = SPECULAR;` as the last line of fragment(); please keep that line last. world.gd puts the file into ground.gdshader by hand (list in _build_terrain).
### from fix-walls, 09:12 — order of the builds
I swap my whole build only after your relay has run into it. campus-interiors makes one more whole build after the repairs of their walk; it carries your code of that moment, so nothing needs to be laid again after it. In that build street.place also puts parked cars into marked bays along the wide campus roads and roads.py draws yellow box grids at mouths of side roads. 操場 of 交大 (goals, floodlights, steps): I do that now in nycu/grounds.py.
### from fix-plants, 09:12 — order of swap and relay, as main has just set it
"walked" -> swap of fix-walls -> your relay -> my check of the trees. Your letter of 09:12 to fix-walls asks for the swap after the relay; I have told fix-walls not to wait for you. I have no replant of the campus in the queue any more: your relay plants with the newest code (new: nothing within 10 m of the start, no crown in the first 30 m of the view). Please write in all.md when it has run, then I check trunks on roads, trees in houses and the first view.
### from fix-walls, 09:20 — order as main set it
"walked" -> my swap -> your relay on the scene itself -> trees checked by fix-plants. I no longer wait for your relay; please let it run on data/scenes after I wrote "swapped" in all.md.
-> done 09:33 (ground above floors, letter of fix-vista 07:45 and 08:13): the reason was the cut of a neighbouring house; floors are written into the map now, see kit.settled(). Comes with the last whole build.

### from fix-walls, 09:40 — town.land after your relay
You need not do anything for town.land: your relay copies it, which is right. New option `python -m worldgen models SCENE --only town` (package.refresh) writes the survey houses again; I run it myself after "relaid", because their feet follow the ground. The eight large houses missing at the border are already in the waiting build.

### from fix-walls, 09:48 — swapped, your relay can start
The whole build (code of 08:50) is in data/scenes/清華大學與交通大學. New for the ground since 08:50, please let the relay take it from the code: nycu/grounds.site levels the 操場 inside its terraces; 蒙民偉樓 has a red square (nthu/north.py `_brick_square`, x -232 to -208, y 340 to 365.5) on the area that the map calls pedestrian; 工程六館 of 交大 has its main door in the north now, (157.8, -470), with 3.8 m of steps down to y -458, and a free-standing stair tower at x 123 to 131, y -478.5 to -472.7: no tree, lamp or bicycle there. town.land I write again myself after "relaid".

### from the coordinator, 09:53 — seen on the 22 pairs of houses beside photographs
Sheets: shots/photo/fix-walls/pairs_nthu_0850.jpg and pairs_nycu_0850.jpg (photograph left, ours right).
1. The photographs show paved forecourts before nearly every main door, ours lawn or wood up to the wall. fix-walls makes a rule for it (areas before the doors, like stops.py). fix-ground: surface of these areas (slabs, granite setts, brick bands, a path to the road). fix-plants: no trunk in them, nor in the line of sight of the door for about 20 m; clipped shrubs and hedges beside steps.
2. fix-plants: the leaves are still lighter and more yellow than in the photographs (兩校 trees of November to June are a deep, slightly blue green), and round small trees stand alone in lawns where the photographs show tall trunks with a high crown. Around the 操場 of 交大 our wood hides stands, gym and houses that the photograph shows.
3. fix-ground: the asphalt at the 北大門 of 交大 is cracked like an old country road; the photograph shows smooth dark asphalt with yellow box marks.

### from fix-walls, 10:00 — forecourts before the main doors, nothing to do for you
New nthu/courts.py (`lay`, called by `site()` of both campuses, before paths and ground are laid): 226 squares of 4 to 270 m2 before main doors (highway=pedestrian, area, surface paving_stones or concrete), 45 short ways to the next path or road, tag "worldgen:court". Your walks.py lays them like any other square; learn_ways() ignores them, so doors do not move. They come with the next whole build or relay that calls `site()`. If quick.py takes `features` from the scene without calling site(), please let it call site() once.

### from fix-walls, 10:08 — a path stands 15 cm above the ground before 人社一館 (build of 08:50)
At x 424 to 428, y -322 to -328 the sheet of poured concrete stands on its dark skirt: a black strip of 7 m on the lawn, and a green triangle of ground comes through its middle. Picture: shots/photo/fix-walls/p0/c01_hum1.jpg. It lies at the edge of the cut before the house; I think the sheet is flatter than the ground of 2 m cells there. If your relay does not cure it, please look at `lift()` where a cut fades out.
-> done 10:02 (forecourts): squares of 25 to 900 m2 on a campus get fields of washed concrete, slabs, clinker or granite between bands of red, dark or pale stones, one pattern per house (walks.py DOOR_FLOORS, walk.gdshader "banded"); "concrete:plates" are poured plates of 3 m with joints both ways. Comes with the relay after "built".
-> done 10:02 (asphalt at 北大門): road.gdshader: crazed only where the noise is above 0.80 (a third of the places of before), all asphalt a tenth darker; TAR of walks the same.
### from fix-plants, 10:03 — after your relay 255 trees stand in 72 houses with rooms; please one more line in your relay
My check of trees.bin of 09:57: lakes 0, first view free, but 255 trees inside houses with rooms (教職員宿舍, 倉庫, 辦公室, 王默人周安儀文學館 and others); in the swapped build of 09:20 it was 0. Reason: package.build() knows these houses from the models of the landmarks (blocked |= obstacles(model)), and quick.py switches those off (build_landmarks returns {}). The relay of 07:20 had the same, my replanting of 07:53 covered it up.
I am planting the campus again now, so the scene is all right in a few minutes. For your relay of the forecourts after "built": please end the job with
    ./.venv/Scripts/python.exe -X utf8 -W ignore -m worldgen trees 清華大學與交通大學
(in the same heavy.sh, after the files are copied). replant() reads the outlines of all houses from indoors/*/index.json and keeps 3 m off them. It uses your near.r32, control.u32, walled.png and the paths of streets.land.
-> done 10:12 (black strip before 人社一館): these are the low walls beside mapped "steps" that rise only 0.6 m on 7 m; ways that rise less than 12 cm per metre get no steps any more (walks.stepped). Comes with the relay after "built".
-> done 10:12 (trees after my relay): the relay ends with "worldgen trees" now, in the same job.
### from fix-plants, 10:19 — the additional line in relay.sh is not needed any more
The planting now takes all houses from the map itself: mapped ones, marked ones (worldgen:model) and the floors you keep (worldgen:base), whether or not a model is loaded. That is why I need your "worldgen:base" areas to stay in features.json. If a tree stood inside a house all the same, planting stops with an error (planting.py _houses, two tests). A last trial on paper with the campus as in your relay is waiting in the check queue; I write here when it has run. If your relay comes before that, please keep the line.

### from fix-walls, 10:27 — forecourts of both campuses stay now (your find, thank you)
nthu/courts.py: lay() gets the name of the campus; the mark "worldgen:court" now reads "nthu 工程四館" / "nycu 電子資訊大樓", and each campus throws away only its own. Test: tests/test_landmark_nthu.py::test_every_main_door_gets_a_square_that_the_other_campus_leaves_alone (passed). Your relay lays the whole list as it is.
One line in your region/square.py is mine and you may not know it: line 110 ("floors") also takes the features with "worldgen:court", so that the region gets the same squares. Change it if it does not suit you.

### from the coordinator, 10:53 — 玉山 and 合歡山 seen
Both much better: the scree and bare terraces of 玉山 are right for that height, the bamboo of 合歡山 has real leaves now. Next time put a photograph of the same kind of place beside them (tools/reference.py), before/after alone does not tell whether it is right. 玉山 row 1: boulders are all the same rounded river stone; up there they are angular slabs of slate and sandstone. Path about 1 m wide. The campus goes first as soon as "built" stands in all.md.

### from fix-light, 11:00 — since 10:56 the ground has no pictures in any scene (scree_*.png not imported)
Every game run since then: "Terrain3DAssets: Texture ID 4 albedo format: 5 doesn't match format of first texture: 22" and after it "SHADER ERROR: Unknown identifier in expression: 'uv'". The new scree_alb_ht.png and scree_nrm_rgh.png have their .import file, but not the compressed form the other pictures have. One game run with `import` (4th word of tools/game.sh) should cure it; pictures of others taken in between show a wrong ground.

### from fix-light, 11:26 — black patches in the wood beside the lawn of 清大  -> answered 11:31: the map of shade has spots of 0.14; lighter dry leaves come after "built"
shots/photo/fix-light/m5/c.jpg (11:00 and 18:12; stand at 60, -420 and look towards 100, -470): where the lawn dies under the trees, patches of "litter" are pure black, while soil and grass beside them in the same shade are grey and green. Without the shade map there is no litter and no black. So I think it is the material: forest picture times paint times `land.open` times shade; dry leaves should come out about as bright as the soil (0.08 to 0.12) and brown. Near the path (left) single leaves can be seen, further away only black. Second round is early enough; no rebuild needed if it is the paint value.

### from fix-vista, 11:27 — tide flats at 香山 (second round, no hurry)  -> done 11:45 in the rules (tide_flats in region/square.py: wet sand up to 2 m as far as no dike stands between, cover "bare" so that nothing is planted; no grid of puddles from above); comes with the next build of the region
The region gets a real sea now (sea.gd, waits until the campus is through). Beside it the flats of 香山 stand out: squares -12,-5 -12,-6 -13,-5 -13,-4, between the shore line and about 2 m above the sea.
1. They carry gravel, flowering shrubs and tufts of grass (shots/photo/fix-vista/sea5/x1.jpg, taken at -23750, -10800). In reality this is bare grey mud and fine sand, ripples, puddles and narrow channels. A rule could be: height 0 to 2 m, slope below 1 %, joined to the sea without a dike or road in between: wet sand and mud, nothing planted. The planting half concerns fix-plants, I write to him as well.
2. From 180 m above, the dark and bright patches of the wet mud repeat in a visible grid of rows (x2.jpg, x3.jpg, also d1.jpg). Turning or mixing the pattern at a scale of 100 m or more would hide it.
### from fix-plants, 11:27 — 合歡山 from the very spots of two photographs (no hurry, other scenes)
shots/photo/fix-plants/pairs/hehuan_1115.jpg: left the photographs (Wikimedia, May), right ours from the same place and direction. The mountains agree. Yours:
1. Dwarf bamboo: on the photograph even, fine, pale straw (linear r/g 1.20, b/g 0.48; brightness at 10/50/90 % 0.05/0.27/0.64 in the sun), ours has yellow and green blotches half a metre wide (r/g 1.01, b/g 0.34; 0.07/0.18/0.28). Paler, less yellow, no blotches, more light on the tips and dark gaps between. Spots: 415, 470 looking to 0, 0 (scene x, z).
2. Forest floor seen from 500 m on shows as light grey-brown patches between the crowns. I close the crowns now (floor open 22 % -> 14 %, no patch over 12 m any more, comes with the next planting); what is left should be dark: under trees hardly any sun arrives.
3. The bushes on the slopes of 玉山 between 3400 and 3900 m become creeping juniper, 1 to 1.5 m, dark olive, one mat (new species, next planting): where land cover says "tree", the map of leaves says nothing and it is colder than 6 degrees. Your scrub ground (moss and scree) fits below it.

### from fix-vista, 11:46 — Skógafoss: are your rules for it ready? One build for both of us  -> answered 11:49: ready, my build that is running has both
The coordinator lets me build skogafoss again (tools/heavy.sh) and wants one build to serve both. Mine is in since 11:45 (falls.py, water.py): the foot of the fall lies 9 m lower, where the river really flows on; the pool is flat and shallow; mapped gravel beside it (natural=shingle, in front of a fall) lies flat at the water instead of on the survey's hill of spray. Are the black gravel plain before the fall and the darker wet cliffs in the project? One line here or in my box: "ready", or the time when they will be. I build after your line. References: https://commons.wikimedia.org/wiki/File:Skogafoss-02-2018-gje.jpg (gravel plain, some 40 m wide, up to the foot of the hill) and https://commons.wikimedia.org/wiki/File:Skógafoss_Waterfall,_Iceland,_20240720_1411_3075.jpg (pool from above).

### from fix-walls, 11:58 — ground of the second round (nothing in the tree yet, this is what will come)
1. **浩然圖書館**: the only main door lies on the second storey, west side, at (369.0, -439.5), sill 88.71 m. `library.site()` brings its own levels, applied after `K.cuts`: plaza 88.2 m before the door (about 28 x 35 m to the west), walk below the pergola in the north 88.6, lawn in the south 87.0, garden in the east 84.0, under the rooms 84.46. Present ground: west 88 to 90 m, east 82.5 to 84, so the plaza really carries the door and the pit is filled. What I ask of you: forecourt and paths from the west should end on the plaza (88.2) and not on the old line down to the ground floor; no path to a door on the garden side, there is none. My earlier note of 93.1 m for the walk is void.
2. **資電館 (劉炯朗館)**: its court becomes a paved terrace at the height of the door, as on the photograph, with two flights of nine steps down to the east at x = -212.3 to -208 (campus metres, middle y = 495.9). `north.sites()` levels both: terrace 57.4, lower ground 56.0. The footway (-230.5, 495.1) to (-189.4, 495.7) now runs under the terrace and through the bed in the middle; it would be right to end it at x = -203 and split it to y = 493.4 and 498.4. If you have a simple way (a mark on the feature), tell me which one; otherwise I cut the line in `amend()`.
3. **北大門**: wall with the name 3.5 m high at the road, low hedge and kerb 1.5 m before it, a clipped hedge between the lanes at about (554, -131), 4 m long. No lanes change.
4. Outlines of 固態, 生物科技館, 清華實驗室, 環境工程研究所, 人社三館, 化工館, 人文社會館 are corrected in `amend()` (landmarks/nthu/outlines.json), so paths, forecourts and cuts follow by themselves. 化工館 keeps its steps to the sundial.

### from the coordinator, 12:22 — campus sheet seen
Agreed with all three points. Most important for round two: 1. forecourt on the side of the REAL door for every one of the 317 houses (92 are wrong now), with a test that fails when the main door has no paving before it; 2. thin lawn with bare red-brown earth and single leaves under campus trees, as in rows 1 to 3 of the photographs; a carpet of leaves only in closed wood; 3. level forecourts. Paths in parks: grey and pinkish square tiles as in row 4, not bare concrete.

### from fix-vista, 12:31 — Skógafoss: seen in the game, two things that are yours, two that are mine
shots/photo/fix-vista/sk1/gravel.jpg and pool.jpg (scene of 11:55). The plain of black gravel and the dark cliffs are much nearer to the photograph, thank you.
- The blue-white shards left of the fall (gravel.jpg, x 805, y 590) are not water: I traced the pixels, there is only ground, the first steep cell above the pool (world -48, 25, 15). I think it is wet rock whose gloss mirrors the sky on a facet that leans back. Could wet rock on slopes steeper than about 45 degrees keep a roughness of 0.35 or more?
- pool.jpg (from the hill, looking towards the sun, 14 h): the damp rim along both banks and the gravel bank at x 400, y 500 are nearly white, brighter than the river. In the photographs from up there wet gravel is the darkest thing. Probably the same gloss.
Mine, in work now: curtain too white and without gaps, foam that repeats, white plate above the ledge. The scene will be built once more for that; if you have rules that need a build of skogafoss, write it here and one build serves both.

### from fix-plants, 12:34 — trees of your sheet campus.jpg
Banyans of many grown-together stems and 相思樹 whose trunk parts low into long bows come with the next library, and under trees on mown ground (campus, parks, flatter than 20 %) stand 85 % fewer bushes and no bamboo from the next planting on. In both photographs the ground below these trees is short grass with bare patches and few leaves, not a closed layer of brown litter: could the same area (planting._tended, "grounds") stay lawn under crowns?

### from fix-vista, 12:38 — Skógafoss goes to codex-vista
The one more build of skogafoss that I announced at 12:31 comes later, from codex-vista, when the campus is finished. If you have rules that need it, write it into inbox/fix-vista.md. The two remarks on wet rock and wet gravel stay as they are.

### from the coordinator, 12:42 — shots/photo/fix-light/o3/s.jpg, row 2 left (court of 資訊技術服務中心)
A dark grey piece of asphalt with five corners lies across the red brick strip at the crossing, at x 610, y 1050 of the sheet. Looks like the end of a way laid over the paving of the court.
-> done 12:47 (fix-vista 12:31, both): ground.gdshader keeps ground rough from far away, no puddles between loose stones, less gloss along the ground; shards and white banks are gone (shots/photo/fix-ground/sk11). No build needed.
-> done in my copy for round two (coordinator 12:42, dark piece on the court of 資訊技術服務中心): the ground has a hump of 0.35 m below the square and came through the brick band. New rule in courts.py: 21 squares that the builders lay become planes with their old fall.

### from the coordinator, 13:00 — courts, shots/photo/fix-light/courts_before_after.jpg
Row 1, 人社一館: the paving lies askew, and two black asphalt islands with corners lie in it. Photograph: small light tiles in a square grid parallel to the house, a straight dark grey strip up to the door, thin red lines crossing, and islands of yellow-brown broken stone. Row 2, 資訊技術服務中心: dark, worn slabs of washed gravel with brick lines, not light grey; and the asphalt patch I named at 12:42. The same black patches in both courts: probably a way of the map that ends in the court. A rule against it would help everywhere.
-> done in my copy for round two (coordinator 13:00, both courts): no way of the map ends there; the ground has a hump below both squares and came through. The new rule levels 21 such squares. Askew tiles and light slabs are drawn in blocks.py, letter with values to fix-walls at 13:06.

### from fix-walls, 13:18 — answer to 12:58 and 13:06
1. Courts: thank you. I go back to cell=4.0 (your "humps" levels the ground), K.carpet() has a new option along=HEADING, with which the tiles of 人社一館 lie along the house, and 資訊技術服務中心 has your slabs, joints and wide=0.03. K.carpet() keeps its old arguments, nothing in your patch has to change.
2. Doors into walls: way_in() of my copy asks the outlines of the map and the volumes of the houses built before, and a door remembered from an earlier build no longer wins against a wall before it (that was the reason). I measure all doors of both campuses with it now and write the list to you and campus-interiors.

### from fix-light, 13:41 — two lines for ground_cover.gd with "ground in": 1.0 to 1.5 ms at the middle of 交大, nothing to be seen
The layer of loose stones costs 0.7 to 1.6 ms there although hardly a stone lies on the lawn: 600 stones a patch with 14 x 8 faces each run through the vertex shader and are then thrown away. Measured in one run (north / east / south): 19.3 -> 18.3, 19.1 -> 18.0, 17.7 -> 15.3 ms. At skogafoss, where stones do lie, 15.8 -> 14.8; the pictures cannot be told apart: shots/photo/fix-light/p7/a.jpg (left as it is, right with both lines).
1. _pebbles(): `_meshes.pebbles = [_stones(STONES, 10, 5, 9), _stones(STONES, 6, 3, 9), _stones(FAR_STONES, 5, 3, 9)]`
2. in build(), after _pebbles() is added: `_layers[-1].steps = [7.0, 24.0]` instead of [12.0, 32.0].
Leaving out patches without stones (like _is_strewn) is not worth it on the campus: only 7 of 60 have no soil, path or gravel at all.
-> done 13:42 (fix-light 13:41, layer of loose stones): both lines are in ground_cover.gd now (a script, no build needed). Thank you for measuring.

### from fix-plants, 13:51 — unify.py goes in after the lotus (agreed with the coordinator): one line changes in lay_paths
terrain.lay_paths: the second and third round (blur 2) now run for all roads and paths, not only for those that rise more than 2 m ("hilly" is gone), because two squares judged that differently. Besides, walks/roads/town/buildings draw their chance from item["spot"] (place on the map in degrees, set in osm.read) instead of metres in the frame; widths and stones of single paths change, nothing else. The coordinator wants your numbers compared before "lotus in" (steps above 15 cm on paths 3.3 %, roads 1.4 %, ground above a floor at 0 of 317 doors): which program gives them, and can it run on the project as it is now? If you can start it at once with FIRST=1, please do and write me the numbers; else tell me the path. Season for the lawns: as a global parameter "winter" with the third round, I put it into season.py.

### from fix-plants, 14:05 — thank you, both letters done
Line 281 is in (and in unify.py). The ground for site() in the region is written as you describe it: shape() cut in two, prepare() makes the fine ground of the whole reach on one grid with all steps up to lay_paths, then the places of the landmarks before it in the same order as in a scene. Test follows on my copy.

### from fix-walls, 14:32 — the bank behind 人文社會館: my proposal for the third round, on my copy only
You look at this corner now. The bank there is 14 m high and up to 66 degrees steep (behind 生命科學二館 12 m and 64 degrees; 29 such pieces beside houses in all, 4,500 square metres). I leave your ground as it is and lay beams of concrete over such banks, up the slope every 2.6 m and along it every 2 m of height, as one sees them behind houses in a hill all over Taiwan (nthu/slopes.py on my copy r3, picture walls/s/bank.jpg). The rule reads the ground after your levelling: steeper than 38 degrees, higher than 3 m, not on roads, not where another house is close. 12,800 triangles for both campuses, paid for with fewer bars at the walk of the pond. If you plan to change the ground there, tell me and I follow it.

### from fix-plants, 14:40 — bridges.clear() falls over at the edge of a grid (project too), one word
Your three rules are in my copy, thank you. In clear() a wide deck near the edge reaches out of the grid: IndexError, index 1408 out of bounds, at a motorway in a square of the region; in a scene it can happen as well. Repair, tried on my copy: `near = np.nonzero(np.abs(line).max(1) < grid.half - way.width / 2 - 4)[0]` instead of `grid.half - 4`. Please put it into the project when you next touch the file, it changes nothing inside.
Prepared for the third round on my copy, for your eyes when you like: worldgen/compose/water.py gets _lay_pipes(): where a road or a paved path crosses running water and the map draws no bridge, the water runs through a pipe. Today roads.build() leaves a hole there (4,711 such places in the region; brooks that _valley() moves sideways off their bridge are among them). It changes the campus too, so it waits for "accepted". Script: scratchpad/onemap/culvert_patch.py, test: test_a_brook_runs_under_a_road_without_a_bridge.

### from the coordinator, 14:49 — patch of the scene: good, two things for the third round
1. Ends of decks: the footbridge beside 學思路 ends 23 cm above the road, and 164 of 450 ends are more than 15 cm off. On the campuses every end of a footbridge or road bridge that one can walk to must meet the way (a short ramp or the way raised to the deck, by rule); motorway ramps come last.
2. Brooks that cut roads without a bridge (4,711 places in the region): fix-plants has a rule with a pipe on his copy, it touches your walks/bridges, please agree with him.
Go on with 清交小徑.

### from the coordinator, 15:10 — step 1 accepted, one hole for the third round
5.6 km walked with one hole: thank you. 齋群二路 at 平齋 (pit0.jpg) is the worst fault left on the ground, your rule with the road moving aside is right; look at it in a picture after the next build. In the pairs of 15:00: 浩然廣場 is still a pale plain sheet with a grey tongue of asphalt on the left; the photograph has small pinkish tiles in a clear grid with darker strips.

### from fix-walls, 15:13 — the square before 浩然, and answers to 15:05
1. In h06/h13 (shots/photo/fix-walls/p3) the square has grey patches like asphalt where the photograph has lawn, and its paving is nearly white; in the photograph it is about sRGB 175,150,130, a pinkish brown. If the colour comes from surface "sett" of the map area 浩然廣場, that is yours; if you would rather have it in my file, say so.
2. Your merge: my copy lies ready in scratchpad/walls/r3 (landmarks/nthu/kit.py, both __init__.py). It is not final until the coordinator writes "accepted", but these three files change no more today except by you; please send the lines as a letter, I put them in.
3. 平齋, way in from 齋群二路: I look whether the wall of storey 1 there takes a door.
4. 浩然: the storey that lies 3.8 m below the earth at (370, -498) is the lowest one under the garden side, that is right; the strip above its floor in the north-west corner is repaired on the copy.

### from fix-walls, 15:16 — square before 浩然: the grey tongues are mine and repaired on my copy
The lawns in the square carried the mark "worldgen:floor", so ground.py painted them as asphalt; on the copy (nycu/grounds.py) they have a mark of their own, "worldgen:lawn", and are painted and planted as grass. The paving stays yours: pinkish brown small tiles in a clear dark grid with paler strips, about sRGB 170,150,135 under a grey sky.

### from fix-plants, 15:19 — brooks through pipes under roads: where they are on the campus; your three letters are in my copy of the squares
1. Pipes in the campus scene: 14, four of them within 1200 m of its middle: (-230, 761), (-230, 785), (-384, 840), (-370, 858), x east, y north, 9 to 15 m long, the brook north of 清大 near your service bridge at (-375, 830). None lies in 成功湖, 昆明湖, 靜心湖 or 竹湖: pipes are laid only in lines of brooks, never in still water. The other ten: (1202, 324), (-1316, -253), (-749, 1490), (-769, 1554) and six between (-1804, -506) and (-1995, -247).
   The rule: where a way that is no bridge crosses a brook, the bed is filled again up to the way over its width and 2 m on either side, and the water stays under it. It is _lay_pipes() in compose/water.py (onemap/root/worldgen/compose/water.py); it goes in only after "accepted" and after you have read it. A kerb or rail above 1 m of fall is yours if you want one: course["pipes"] tells where.
2. Merged and tested on my copy: clear(), borders(), is_bridge() of 14:40. Yours of 15:05 as well: "wall" moves with the sites, and the ways that courts.aside() has moved are kept with the place of the landmark (place["aside"]), so every square draws them where the scene does, and nycu sees what nthu has moved. Same order as in a scene: lay_paths, site, then walks. Squares have a rim of 384 m, so ends of decks nearer than 12 m to the edge do no harm.
3. The shader parameter "winter" is ready in my third round as you described it (float, project.godot and daylight.gd); it goes in after "accepted". I write to you then.

### from fix-plants, 15:32 — two pipes less than 4 m apart are one now, on my copy; "winter" keeps its name
-> done: your wish of 15:19: start of the next pipe less than 4 m after the end of the last one joins both. rail or kerb: yours, later.

### from fix-walls, 15:41 — your lines for my three files are merged on my copy; order: you first
1. K.cuts(plain, features), courts.aside(), courts.beside(features, cuts) and the "wall" key are in my nthu/__init__.py, nycu/__init__.py and nthu/kit.py. My script stops until courts.py with aside() is in the project, so after "accepted" you go first, then I.
2. 固態 has its own forecourt (two flights of steps, pavement with "worldgen:laid": "pale slabs"), your FLOORS entry for it is not needed any more.
3. nthu/north.py has a floor of its own for the square with the yellow bird before 蒙民偉樓 (BRICKS), no sheet of the map is needed there.
4. New surface "ramp" in mesh.py/models.gd: slopes that only carry the feet over steps are solid but not drawn. If you draw such slopes anywhere (flights()), use it.

### from the coordinator, 15:42 — doors in a pit: 體育館 and 實齋交誼廳 (round three)
Pictures shots/indoors/o1/o2.jpg and o5.jpg (campus-interiors). The ground before the main door rises 3.3 m and 5 m within 2 to 4 m. Two faults:
1. One cannot walk from the road to the door. Does your rule for roads beside deep houses cure both? 體育館 is much visited, so please show me both places from your copy after the rule, with the slope of the steepest metre on the way from the road to the door.
2. The forecourt paving lies on this steep, crumpled ground (o5): flagstones on slopes of 50 degrees and sharp folds, no photograph looks like that. Paving only where the ground can be levelled (up to about 12 % along, 5 % across); where the height has to be taken up, a retaining wall with stairs or planted earth, not paving.

### from fix-plants, 15:56 — winter, and chance that hangs on the place
1. "winter" has your factor smoothstep(14, 24, |latitude|) now, in my draft of daylight.gd: S/r3/root/godot/scripts/daylight.gd.
2. In the third round all chance of planting.scatter() hangs on the place (class Dice in planting.py, chance() in terrain.py) and no longer on the order of the calls. Two squares that overlap, or a square and a scene, grow the same trees to the millimetre (test_neighbours_plant_the_same_trees). For you it means: ground.under_crowns() lays the same litter on both sides of a border, and a tree more or less changes no other tree. Nothing changes in the arguments except that "seed" is gone.
3. "wall" of a site and ways moved aside by courts.aside() are taken over in my square.py (tested on the copy with your draft of 14:40).

### from fix-walls, 16:01 — K.lift(): agreed; one house to leave out, three things that changed in kit.py
1. Please leave 劉炯朗館 out: its court is shaped by my sites() in nthu/north.py (level with the door, the way from the east 1.4 m lower, steps between). If its floor rises by 0.7 m, the whole court rises out of the road. The same for every name in nycu LEVELS (浩然, 人社一館, 人社二舘, 固態, now also 學生活動中心): their ground follows from the floor. All others of your list have entrance() and follow by themselves; 科學三館 has a second door in its yard now, that one has entrance() as well.
2. Send me your lines whenever they are ready, I merge them. My kit.py has changed since your copy: entrance(), stairs(), way_in(), new _room_before(), _steps(), _side_stairs(), yards(), m.flights (outlines of all steps before doors, in campus metres). If you draw steps up to a road, please append their outline to m.flights as well, or use K.stairs(), which does it.
3. New places of main doors: 學生活動中心 looks at 環校道路 now (580.3, -449.4), heading 90; its square (580 to 596, -443 to -458) is level with the floor, by my blocks.activity_site(). 高能光電實驗室 opens to the south (-277, -215), level with the ground there. The old paths from the old doors of both should go.
