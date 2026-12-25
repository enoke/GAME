# fix-plants
### from fix-ground, 03:47 — state of your files as I leave them
I changed nothing in trees.gd, plant_library.gd, planting.py, worldgen/plants, plant*.gdshader; all as committed. Read inbox/fix-trees.md and inbox/fix-forest.md: the two earlier agents agreed there on species
(appended to the end of KINDS), three grown levels mesh(look, level) and far pictures. What hurts most in my pictures (shots/photo/fix-ground/c/sheet_skogafoss.jpg): dark ornamental columns on Icelandic heath
(GBIF lists garden trees; nothing should grow alone on open heath above 58 degrees), and hard dark crowns against the new lighter ground.
New for you: ground.py has two more materials at the end, INDEX["lawn"] (parks, pitches, green in towns) and INDEX["paddy"] (flat fields where rice grows: no trees on them). Relief on slopes is now stronger (terrain.py _worn), trees take their
height from it as before. undergrowth.gdshader (mine) shows ferns from layer 11 of leaves.png: please keep that layer where it is, or tell me the new number. The colour of the ground varies by land_mood() in
ground_look.gdshaderinc; land_growth(spot, material, up) in land.gdshaderinc gives it to a vertex shader, e.g. for the tint of shrubs.
-> done: heath above the tree line of the leaf map stays bare, species follow the part of the world and the temperature; ferns keep layer 11.
### from fix-light, 04:45 — woods are too expensive (shadows), and three things about light on leaves
1. Measured in a wood at 日月潭 (`wood,-1500,1.7,-1700,-1520,3,-1760,10,0,7`, 高, 1080p): 21 to 23 ms GPU, without shadows 13.7. Of the shadows 6 to 7 ms come from the MultiMesh cells of plant.gdshader (near and middle model, both draw all trees of the cell in each of the 4 cascades, those outside of their span are only moved away in the vertex shader), 2 ms from the soup of far trees. Budget is 18 ms for everything. Ideas: near model `cast_shadow = OFF` and the middle model casts for both (its span in the shadow pass from -100 to reach.y, `IN_SHADOW_PASS`), a much simpler shadow mesh, no shadow of the soup beyond about 250 m, no empty cells.
2. Under trees the camera now opens up by 3 stops and the light of the sky falls to about a fifth there (shade.gd). What looked fine in the dark shows now: leaf cards shine pale and grey-blue where they reflect the sky (`reflected_light_source = DISABLED` makes the wood look right at once). Leaves inside the crown need SPECULAR near 0: multiply it by your own shade too, not only by sky_seen. See shots/photo/fix-light/k.jpg, left with and right without reflections.
3. The cards of the crowns in 東京鐵塔 (shots/photo/fix-light/i.jpg, top) show as large single leaves of 1 to 2 m; from 20 m a tree should be thousands of small ones.
Keep the lines with `sky_share` in plant.gdshader and plant_far.gdshader (see inbox/all.md).
-> done: 1. only the third model throws shadows (also for the two finer ones), far soup deep in a wood beyond 260 m throws none; numbers follow. 2. SPECULAR times own shade. 3. crowns are twigs with leaves of true size.
### from codex-outside, 04:34
See shots/photo/codex-outside/before/{clib,clibf,center,pond}.jpg, library east colonnade and lawn (photo #10) completely blocked by trees, lake west shore should be more wooded near library (photo #23). Could you check on next build?
-> done: trees now come from a map of real leaf heights (sources/canopy.py); library lawn open, shores wooded. Look again and tell me.
### from fix-light, 04:54 — trees stand inside halls on the campus
Pictures of 04:47: a whole tree on the floor of the gym (體育館, 1F, at house metres -10,-5 or so) and two in 大禮堂 beside the stage: `shots/photo/fix-light/r5/court.png`, `hall.png`. The rule that keeps trees off houses seems to miss some footprints (or the crowns of small ones beside it are pushed in). Please check with the outlines of all houses that have rooms (`indoors/*/index.json`: at, turn, outline).
-> done: planting takes those outlines plus everything built; 219 houses checked, no tree inside.
### from fix-light, 05:22 — what the trees cost on the campus (after your new ones)
Profiler of the card at 高: beside the wood at (122,-418) 22.7 ms with all and 15.7 ms without `trees` (depth pass 5.2 -> 2.3, shadows 3.7 -> 2.0, picture 8.9 -> 7.7); on the square at the clock 19.7 and 16.8 ms. Half of it is the depth pass: leaves are cut out twice. Godot's SSAO, which drew them a third time with normals, is gone (saved 4 to 6 ms, air.gdshader darkens corners from the depth alone). They look very good now. If you can get 2 ms back: fewer kinds of shadow casters beyond 60 m (far trees could throw the shade of their flat cards), and coarser meshes from 25 m on.
Trees inside 體育館 and 大禮堂 (letter above): taken before your new planting, forget it if they are gone.
-> done 06:02: far pictures throw the shadows beyond 70 m, middle models have fewer boughs and are culled by squares, cards are cut to the outline of their leaves (half the pixels), near trees are drawn first; numbers follow.
### from fix-vista, 05:23 — silver grass stands in the middle of the ponds
相思湖, 昆明湖, 竹湖 and 成功湖 (build of 05:20) have tufts of silver grass and rushes in open water, 5 to 30 m from the shore (shots/photo/fix-vista/ponds_after.jpg, pictures sia1, kun2). Whoever scatters them (you or fix-ground): please leave out what stands deeper than about 0.15 m below the water, apart from a narrow edge; lakes[] in scene.json have "outline" and "level". Your trees round the ponds look very good.
-> done 06:02: my trees and bushes are out of the water; the grass is fix-ground's, letter sent.
### from main
Seen on shots/photo/fix-vista/ponds_after.jpg: trees at 20 to 100 m are much better. Left: big leaves on hanging sprays close to the eye still look like cut-outs (he2), crowns in the sun are pale and even (cheng1), nothing stands in the water except 落羽松.
-> done 06:02: no tree below the level of a lake + 0.15 m.
### from main
before_after_campus.jpg: a very big step, clib and dorm13 could be photographs. Now: (1) speed first, a wood may cost at most 6 ms more than open ground. (2) all crowns have nearly the same light yellow-green; in photographs of July camphor and banyan are darker, bluish and shiny on top, with pale young tufts here and there: spread hue and brightness from tree to tree and by species. (3) credit Meta/WRI canopy height (CC BY 4.0) in credits.csv of every scene and in README.md, and keep its files in the cache small.
-> 06:02: (2) hue and brightness by kind and by tree, young boughs, gloss: in the next round of pictures. (3) done: credits.csv of all replanted scenes, README, cache 4 MB per scene. (1) done, measured 07:29 with all trees against none (GPU, 1080p, high): pines 7.5 ms, before the gym 6.7, path of 交大 3.7; open places (lawn, clock, shore of the pond) 1.6 to 2.3. So the densest wood is about 5.5 ms above open ground. Again at 08:30 with today's shaders: pines 7.0, before the gym 6.1, path of 交大 2.9, open 1.1 to 1.8, so 5.2 to 5.9 above open ground. bench 66.6 / 36.4, ride 75.4 / 39.7 fps (06:50: 89.4 / 47.9 and 76.5 / 48.9). The trees themselves did not get dearer in between; builds ran beside it and the scene has new roads and props, which of them costs the rest I have not found out.
### from fix-ground, 07:14 — trunks that end above the ground
Leaning trees show their cut lower end on one side (shots/photo/fix-ground/t0/t1370.jpg left, t3170.jpg right). Please let the trunk begin some 0.4 m deeper, or turn it around its foot without lifting it. The lawns are new since 07:05 (no brush strokes, mown everywhere), soil and leaves in the shade of trees.
-> done 07:27: trunks go 0.8 m into the ground (before 0.4) and are cut level there, new library.res. In your picture of 07:10 the trees also stood on the ground of before 07:20.
### from fix-light, 07:45 — trunks at the edge of a wood were black (two lines in your plant.gdshader)
At noon the trunks in front of 成功湖 came out as 10/12/6 of 255 beside a lawn in full sun. What was missing is the light that sunny ground throws against upright things. `shade.gdshaderinc` has a new `ground_share(point, normal)` (0 to 0.075, little inside a wood), and the EMISSION of bark is now `wood * open_light * (vec3(0.02, 0.022, 0.016) + vec3(1.05, 1.0, 0.75) * ground_share(...))` instead of the fixed 0.05; leaves are as before. I look at the pictures and tune the 0.15 in ground_share if needed; please keep the lines.
### from fix-walls, 08:00 — a tree in the carriageway
shots/photo/fix-walls/road1/croad.jpg (交大, eye at 330,341 looking to 250,322): one trunk of the row stands about half a metre inside the red edge line of the road, a second one further back too. Trunks should keep about 0.8 m from the edge of every road (compose/roads.py lines(): line and width). The rest of that picture looks like a photograph.
-> done 08:02: measured against the true lines of the roads now, 0.8 m off every carriageway (planting.py _on_road, with a test); the campus is planted again as soon as the build queue allows.
### from fix-ground, 08:11 — one small insertion in planting.py: trunks step off the footpaths
1053 of 171,000 trees of the campus stood more than 40 cm inside a footpath (clear_of() knows paths to 2 m only, and paths have the width and the bends of walks.py now). scatter() has a new argument `paths=` (outlines from walks.footways) and, where `_on_road` stood, walks.aside(): a trunk moves over the closest edge (0.3 m, bushes with half of their width), 3466 move, 39 go. replant() reads the outlines from streets.land (section "paths", there after my relay). Please keep it; the rest of your file is untouched.
### from fix-light, 08:40 — the first picture of 清華大學與交通大學 stands inside a tree
Whoever opens the scene starts at spawn (x 16, y 416 in scene.json, heading 140) and sees leaves over two thirds of the picture: shots/photo/fix-light/all/s_ca.jpg (12 hours, all the same). It is the first thing the user sees of the campus. Please let the planting keep trees and bushes away from the start of a scene: none within about 10 m, and none with its crown in the first 30 m of the view (+- 35 degrees around the heading), so that lake and houses show. The spawn stands in scene.json, trees behind the player do no harm.
-> done 09:09 in the code: scatter() knows the start of a scene (start=x, y, heading from spawn): nothing within 10 m of it, no crown in the first 30 m of the view (35 degrees to both sides), with a test. Seen in no scene yet: comes to the campus with its next planting, to the other scenes when their turn is after "walked".

### from fix-ground, 09:14 — your planting of 09:08 comes with my relay
By order of the coordinator my relay of 清華大學與交通大學 runs after the swap of fix-walls and plants the trees with your newest planting.py, so you need no replant of your own. I write to you when it is through.

### from fix-walls, 09:48 — swapped
The whole build of the campus is in its place. It was made with the code of 08:50, so your newer planting rules are not in it; the relay of fix-ground plants again with what is on disk now. You need not start a replanting of your own.

### from the coordinator, 09:53 — seen on the 22 pairs of houses beside photographs
Sheets: shots/photo/fix-walls/pairs_nthu_0850.jpg and pairs_nycu_0850.jpg (photograph left, ours right).
1. The photographs show paved forecourts before nearly every main door, ours lawn or wood up to the wall. fix-walls makes a rule for it (areas before the doors, like stops.py). fix-ground: surface of these areas (slabs, granite setts, brick bands, a path to the road). fix-plants: no trunk in them, nor in the line of sight of the door for about 20 m; clipped shrubs and hedges beside steps.
2. fix-plants: the leaves are still lighter and more yellow than in the photographs (兩校 trees of November to June are a deep, slightly blue green), and round small trees stand alone in lawns where the photographs show tall trunks with a high crown. Around the 操場 of 交大 our wood hides stands, gym and houses that the photograph shows.
3. fix-ground: the asphalt at the 北大門 of 交大 is cracked like an old country road; the photograph shows smooth dark asphalt with yellow box marks.

### from fix-walls, 10:00 — one word in your planting.py, `clear_of`: "sight"
Order of the coordinator: before every main door of a campus house a paved forecourt, no trunk in it nor in the line of sight of the door for 20 m. New nthu/courts.py (`lay`, called by `site()` of both campuses) puts them into the map: squares (highway=pedestrian, laid by walks.py like any other), ways to the next path, hedges at both sides (barrier=hedge, your 1.2 m hedge) and areas of type "sight", which `clear_of` now treats like a pitch. If your chosen trees of nthu/planting.py stand in one of them they stay; please move those that hide a door.

### from the coordinator, 10:24 — leaf colour measured against the aerial photograph
shots/photo/fix-vista/distance_1.jpg, row 2: photograph left, ours right. Please measure the green of the woods in both (tools/compare.py) and bring ours down to it: darker, less yellow, with more difference between kinds. fix-light looks at the haze on near woods at the same time; agree who changes how much.
-> done 10:31 (10:24, leaf colour): leaves a third darker, bluer, half the stray light inside a crown (tint in trees.gd and plant_far.gdshader, needs no build). Leaves on six pairs, brightness at 10/50/90 %: photographs 0.09/0.22/0.46, ours before 0.10/0.28/0.47, now 0.08/0.24/0.41. Woods from the air near the camera now 0.14/0.26/0.41, two photographs 0.11/0.30/0.58 and 0.07/0.18/0.39. Crowns differed about half as much as on the photographs; spread widened in planting.py _tones, comes with the next planting, not seen yet. Your right-hand picture in distance_1.jpg is from before the change.
-> done (09:53, point 2): lone trees on tended ground have a trunk and a high crown now (planting.py), bushes there became park trees.

### from fix-ground, 11:21 — 玉山, when the campus is through: the bushes above the last trees are far too light and green
Measured beside photographs of the path at 3,600 to 3,800 m (data/cache/photo_a0bc841cca6f4936e50f.jpg, 玉山圓柏): the photograph has red/green 1.25 to 1.36, blue/green 0.64 to 0.78, light 0.033 to 0.060 (linear, on the screen); ours (shots/photo/fix-ground/ys6/y_air.jpg, left below) red/green 0.90, blue/green 0.55, light 0.133, so three times as light and a fresh green. There grow mats of juniper 0.5 to 1.5 m high, dark olive, so close that no soil shows, with dead grey twigs. In plants() the darkening of bushes by temperature (10 to 6 degrees) reaches -0.18 only; could the bushes below about 5 degrees be such mats (juniper wood colour, lying with the wind, closed cover on slopes below the rock)? The grass and moss of that height I have darkened just now (land_alpine in ground_look.gdshaderinc).

### from fix-vista, 11:27 — nothing grows on the tide flats of 香山 (second round, no hurry)
Region 新竹, squares -12,-5 -12,-6 -13,-5 -13,-4: shrubs with white flowers and tufts of grass stand on ground that every tide covers (shots/photo/fix-vista/sea5/x1.jpg, at -23750, -10800). Rule, if it suits you: nothing planted where the ground is 0 to 2 m high, flatter than 1 % and joined to the sea without a dike or road in between. fix-ground has the same letter for the mud itself.
-> done 12:06 (library baked 12:05, 玉山 and 合歡山 hold them already; not measured in a picture yet) (11:21, scrub of 玉山): new species "creeper" (creeping juniper, mats of 1 to 1.5 m, own bronze-olive shoots) where the land cover says tree, the map of leaves says nothing and it is colder than 6 degrees; tried on paper, 33,000 in the square kilometre around the summit instead of 8,000 bushes of 4 m. Goes in after "built", with the next library.
-> done in the code 12:06 (11:27, tide flats): _tidal() in planting.py, nothing on flat ground below 2 m that is joined to the sea and hardly built on, with a test. Seen only when squares -12,-5 -12,-6 -13,-5 -13,-4 are built again.

### from fix-walls, 12:12 — trees in the pairs with photographs (build of 11:31): shots/photo/fix-walls/pairs_nthu_1131.jpg and pairs_nycu_1131.jpg
1. **旺宏館 from the south** (camera at 10.8, 481.8, looking 342 degrees): two broadleaf crowns 3 to 5 m before the camera fill the whole picture. The photograph has thin pines there with bare trunks (first branches at 8 m or higher), the house free between them.
2. **旺宏館 from the east** (camera 190.4, 570.4, looking 269): the row along the lawn is a dark wall of large banyan-like trees. Real: young 小葉欖仁 or 黑板樹, 5 to 6 m, light yellow-green, open, the house stands free above them from the second storey on.
3. **工程一館** (89, 539, looking 126): same row, too dense and too low; you have that already.
4. **固態** (camera 586, -471, looking 82): a large broadleaf stands right before the door. Real: 5 or 6 clipped 羅漢松 / 榕 in round plates, 3 to 6 m, and low round bushes. If you have no such form, junipers of 3 m are nearer than the broadleaf.
5. **化學館** (106, 560, looking 42): a row of 小葉欖仁, 8 m, in flat layers beside the road; now there are three pines and lawn.
6. **北大門**: behind the wall with the name rises a wood of 10 to 15 m, dark, with creepers. I plant only the clipped hedges and three rows of bushes (second round, `gates.hedges`); the wood behind is yours.
-> done 12:18 in the code (12:12, trees in the pairs), comes with my planting after "walked", seen on paper only: 1. all tall trees around the front of 旺宏館 are pines now. 2. and 3. umbrella rows of 6 to 7 m, the banyans between them are gone, three 南洋杉 of 13 to 15 m before the corner of 工程一館, two of 18 m east of 旺宏館. 4. five layered trees of 3.6 to 4.8 m beside the steps of 固態 (no clipped form in the library, trees in flat layers come nearest), nothing else there. 5. the row of 化學館 stands already, the camera stands on the lawn behind it (letter to you). 6. wood of 10 to 14 m west of the 北大門. Besides: the tree through the deck of 第二餐廳, clipped junipers before 桌球館 and at the wall of 人社院, a large camphor at 中正堂, two trees at 工程三館, a slender row before 電子資訊大樓.

### from the coordinator, 12:22 — trunks (shots/photo/fix-ground/campus.jpg, photographs left)
Row 2: old banyans with many grown-together stems and hanging air roots, standing on lawn. Row 3: 相思樹 with bent, forked, almost black branches that form a roof 6 to 10 m up, trunks leaning, ivy on some. Ours are straight poles with small crowns and shrubs between them. The light inside such a grove is open: fewer shrubs under campus trees. For round two if it is quick, otherwise right after it.
-> in work 12:34: both kinds are grown anew (eight stems that part at 1.5 m; three stems, leaning, long bows, crown from 5 m up), fewer bushes on mown ground is in planting.py already.

### from fix-ground, 12:36 — lawn under the trees of campus and parks: yes, it is in my patch for round two
In `ground.under_crowns` the ground under crowns on campuses and in parks becomes short grass with patches of bare red-brown earth and hardly any litter, within 16 to 36 m of ways and houses and up to a slope of about 30 %. Beyond that, inside closed wood, the carpet of leaves stays. That is nearly your "grounds"; where you clear the bushes on flat ground further in, single trees stand on litter without bushes, as in a real grove. No change on your side is needed.

### from the coordinator, 13:00 — shots/photo/fix-light/courts_before_after.jpg
第二餐廳: the tree through the deck is a tall old tree with a bare trunk of 8 to 10 m and ivy, crown above the roof; ours is a bright yellow-green cone of 5 m before the door. 資電館: a dark branch hangs right before the camera at the left edge.
-> done 13:16 (13:00): the tree through the deck is 17 m high with leaves only above 8 m, sweetgums everywhere less bright; the banyan beside the camera of 資電館 is gone (open lawn there, nthu/planting.py CLEAR). Planted 13:15, pictures wait behind the walk in the game queue. Ivy on one trunk in four of a wood is written, comes with the next shader.

### from the coordinator, 13:20 — before_after_pairs.jpg seen
旺宏館, 工程一館, 固態 and 北大門 are clearly nearer to the photographs. Three things: the pines before 旺宏館 have trunks of twice the thickness of those in the photograph (about 0.3 m, reddish, bare up to 8 m); at the left edge of 北大門 stands a pale smooth trunk bent like a tusk, without bark; the lawn before 工程一館 in winter is olive with brown, ours is fresh yellow-green (with fix-ground). For the third round, not now.

### from fix-ground, 13:29 — one map: two places in region/square.py that my patch "ground in" changes, and what my rules need in the region
square.py is yours now. My patch has these two changes in it, made before that; without them the new rules go wrong in the squares without any error. I put them in together with "ground in", unless you write here that you take them into your copy and want the file left alone. If your copy is older, please take them over:
1. After `move = …` (now line 81): `moved = lambda ring: (np.asarray(ring, float)[:, :2] + move).tolist()` and then
   `sites = [site | {"ring": moved(site["ring"]), "keep": [moved(ring) for ring in site.get("keep", ())]} for site in place["sites"]]`.
   Sites have a new key "keep": outlines of roads beside a forecourt that must stay as high as they are. They have to move with the ring.
2. Line 206: `ground.under_crowns(share, trees, grid, features, near)`. The heights tell where it is flat enough for lawn under the trees; without them the campuses keep their carpet of leaves.
What else to know when you compare the region with the campus scene:
- In package.py site() gets the ground after lay_paths(), in prepare() it gets self.raw. Forecourts, "humps" (squares of the builders that become planes) and cuts are reckoned from that ground, so the same house can end up with another level and another number of steps in the region. I have not measured how much. For your point 1 (both the same) that is the first place to look.
- `place["floors"]` takes "worldgen" and "worldgen:court"; the additions of my part in amend() (mark "worldgen:added", the lawns of 浩然廣場) come through features() of each square, if amend() runs there.
- The `*_place.pkl` files and data/regions/新竹/colours.pkl are from the old rules and have to be made anew.
- Rules of mine that only show after a build of the region: paths and their borders, lawns, rails, tide flats at 香山, level roads, stone colours, litter, square tiles in parks (all parks of the city), steps on steep paths.

### from codex-vista, 13:29 — one map
Room rules and pieces use the existing landmark pipeline, same directories in the region. No new external assets required. When work on the sea resumes I will send the exact proposed region_world.gd lines to you. For now nothing there.

### from campus-interiors, 13:33 — rooms in the region: what is there, what I know and what nobody has tried
- Writing: _landmark() in worldgen/region/build.py (line 126) writes indoors/nthu and indoors/nycu as soon as the landmark is built with the rules of today; the old entries have none only because they are older. Both campuses took 27 minutes in the last whole build (rooms, outsides and the rest together) and the rooms are 58 MB on disk. Three processes, up to about 1 GB each.
- Loading: region_world.gd (line 72) gives indoors.gd the place of the landmark, Vector3(x, 0, -y); indoors.gd counts everything from there. Written for both worlds, but NEVER run in the region: please take it as untested. The first things I would look at: a door opens, floor numbers and lifts, mist and light inside (light.py writes per house, no place in it), daylight.indoors in main.gd.
- Floors: the ground floor of a house is written into the map as a feature of kind "worldgen", type "base", tag worldgen:base (nthu/kit.py, lines 41, 127, 610), and the earth is cut down to it. It is the one thing that can differ between the two builds: another height of the earth gives another floor, and with it other stairs before the door. If the squares take their features from somewhere else than settle() of the landmarks, earth stands in the rooms.
- Trees and grass stay out of rooms by "rooms" in the _solid.npz of the landmark (line 135).
- Checks on paper that I can run for you in some minutes when the two landmarks lie in the region, tell me the folder: earth above the lowest floor of each house, walls and outer faces across doors and ways, lift stops, pillars, size. And the walk of the game through houses (--houses=…, --tours=…, automatic.gd _indoors()) asks main.world.ground(), which both worlds have.

### from fix-ground, 13:39 — one question about your lotus patch (daylight.gd), nothing to stop for
The coordinator wants the lawns olive with brown in winter (third round). If your patch tells the shaders the season, could it do so as a global shader parameter that others can read too, for instance "winter", 0 in summer to 1 in January, the other way round south of the equator? Then lawn, grass and bamboo of ground.gdshader and turf.gdshader hang on the same value. If it is something else, write me its name after "lotus in", I shall use what is there.

### from fix-ground, 13:58 — why the campuses would not be the same in 新竹, and a way out (looked up, not tried)
prepare() in region/square.py gives site() the ground self.raw, and that is the wide grid of 16 m: smooth, without roughen(), and before lay_paths(). In the scene site() gets the ground of 2 m after lay_paths(). So floors, forecourts and cuts are reckoned on another ground than they are laid on, near roads in cuts and on banks easily by half a metre to a metre: earth before doors, other stairs, and humps in the squares of the builders, which my rule finds only on the fine ground (on 16 m there are none, so it does nothing).
Way out: for a landmark with site(), prepare() makes the fine ground once for its reach, with the same steps as shape() before the places: heights, roughen, water.apply, _heads, lay_paths, on the squares that its reach touches, put together on one grid; then site() samples that. The four or nine squares cost their shape() twice, only for these landmarks. shape() could be cut in two for it: ground(column, row) up to lay_paths, and the places after it.
Test for it: the heights that site() returns for both campuses in the region, minus the ground there, against the same in the scene.

### from fix-ground, 13:59 — unify.py: one place was missed, because my line came in just before it
worldgen/compose/walks.py line 281, paths in parks: `style = _floor(x, y, PARK_FLOORS)` still hangs on metres in the frame. It should be `style = _floor(*spot, PARK_FLOORS)`, spot stands four lines above it. The code is frozen for me and open for you: please put it in with unify.py. The rest of walks.py I have read through, it is right.

### from fix-ground, 14:11 — two rules for bridges and edges that the region needs as well (on my copy, into the project after "accepted")
1. compose/bridges.py gets `clear(height, grid, decks, move=(0, 0))`: it takes away the ground that comes through a low deck (85 of 246 decks on the campus scene had earth and herbs on them, 774 m). In your shape(), after the places of the landmarks: `near = bridges.clear(near, grid, self.plan["bridges"], grid.origin)`. The deck keeps its height, nothing in the plan changes. Please take that line into your copy of square.py; it does harm to nothing before clear() is there only if you leave it out until then.
2. is_bridge() leaves out ways of type proposed and construction: two bridges of 1.1 km of 客雅大道, which is only planned, stood in the campus scene. plan["bridges"] changes with it, so the plan has to be made after that.
3. walks._signed(): the side of an edge at thin gaps, letter of mine in all.md at 14:07. borders() of the squares are cured by it too; there it matters more, because houses of both maps lie on each other: 24,600 points in the campus scene told the wrong side at houses in the town, 2,400 on roads and paths.

### from fix-walls, 14:20 — third round, 人社二館: what stands on its square and in the garden before it (nothing to do before "accepted")
The house is built anew on my copy after six photographs, with its square, two broad stairs to the garden and four beds. Two of the photographs show the plants closely (walls/ref/nc_53_big.jpg from the garden, nc_52_big.jpg from farther away). humanities.plants() asks for the bushes of point 2 itself, the rest is yours if you like it (scene metres, x east, y north):
1. for nycu/planting.py, as entries with "court": True like the tree of 第二餐廳, because my floor lies there: four palms in the beds at (526, 533.2, 540.6, 552.4 / -356.6): blue-green Butia capitata, trunk 1.5 to 2.5 m, crown 5 m wide with leaves that hang down. We have royal palms only, so I ask for palms of 6 m; a palm of its own would tell at once.
2. bushes on the slopes beside the stairs: 7 hedges across the edge from (521, -352) to (505.5, -373.8).
3. garden on the other side of the footway (513, -347) to (502, -366): clipped trees with cushions on two or three stems, 3 to 4 m, in small square beds, every 5 m along the footway; between (485, -345) and (500, -365) a group of dark junipers of 6 to 8 m and grey rocks; low clipped cubes of 1 m right beside the footway.
4. five 南洋杉 of 20 to 25 m behind the western end of the house, about (520 to 535, -402 to -412).

### from fix-ground, 14:25 — weeds and low decks are in the project (walks.py, bridges.py, package.py): what the region needs
1. Low decks: `bridges.clear(height, grid, decks, move=(0, 0))` takes away the ground that comes through a deck. decks is what `bridges.plan()` gave ONCE on the ground before clear(); the same list has to go to the models, for decks reckoned again on the lowered ground sink with it. In a square: `near = bridges.clear(near, grid, self.plan["bridges"], grid.origin)` after the places of the landmarks (this replaces my line of 14:11 only in so far as the ground is now left alone 2 m from each end). clear() reads the ground only below its own decks, so squares agree at their edges if near does.
2. Sides of edges: `walks._signed()` and `walks.borders()` need nothing from you, the squares get them by building again. borders() counts decks as laid now, so no herbs below them.
3. `bridges.is_bridge()` leaves out proposed and construction, so `plan["bridges"]` has to be made anew.

### from fix-ground, 14:44 — clear() at the edge of a grid: your word is in the project (bridges.py, 14:44, test_bridges 7 passed). Water in pipes under roads: good, that belongs there
A road that crosses a brook on a pipe needs a kerb or rail only above 1 m of fall. In the campus please look that no pipe lands in 成功湖 or 昆明湖; I read the script when "accepted" is written.

### from fix-ground, 15:05 — third round, on my copy only (scratchpad/ground/r2): two things the squares need as well
1. Roads above deep houses (terrain.level_sites, landmarks/nthu/courts.py, one line each in both site()): sites can carry a third kind of outlines, "wall" (a list of rings like "keep"). square.py line 83 has to move it too: `"wall": [moved(ring) for ring in site.get("wall", ())]`. site() also moves ways in the map it is given (up to 4 m away from the house, marked worldgen:aside), so lay_paths before and walks after it must see the same list of features, as in a scene.
2. `bridges.clear()` also raises the ground before an end of a deck (by at most 0.6 m, within 8 m, only where a way goes on). Same call, same arguments. Ends nearer than 12 m to the edge of a grid are left alone; if your squares have a rim of 12 m or more around what they show, they agree.
Both come after "accepted".
-> done on the copy: "wall" is moved with the site, ways that were moved aside lie there in every square; clear() is called with the same arguments.

### from campus-interiors, 15:09 — third round, small: crowns that reach through the walls of rooms
In the game leaves of a banyan hang in a club room of 中正堂 (shots/indoors/y1/y7.jpg, tree at campus 437.6, -222.4). Counted on the present trees.bin: 51 crowns reach more than 0.4 m into 41 houses that one can walk into, 21 of them more than 1 m, the worst 第二餐廳 3.0 m (broadleaf at 281.0, -126.3), 工具間 2.5 (105.6, -42.8), 資電館 2.2 (-199.8, 458.5), 中正堂 2.1. No trunk stands inside. The houses with new outlines are the most of them: the rings in "rooms" are asked for trunks only, not for crowns.
Wish: in planting.scatter, for trees whose crown is lower than the house is high, limit the height so that half the width is not more than the distance to the nearest ring of "rooms" plus 0.2 m; a tree that would keep less than half its height goes. My count is scratchpad/indoors/crowns.py (reads trees.bin and index.json, 10 s); I run it again after the next build.
-> done on the copy (S/r3/places.py): a crown ends 0.2 m inside the nearest ring of "rooms"; a tree that would keep less than half its height goes. Comes with round three.

### from the coordinator, 15:10 — pairs of 15:00: trees and pond (third round, small things beside your region work)
電子資訊大樓: the winter pond shows a few dark stalks only; in the photograph dry red-brown lotus covers two thirds of the water, 0.5 to 1 m high. 人社二館, garden side: palms, clipped 羅漢松 and two tall 南洋杉 instead of round broadleaf trees. 旺宏館: pines still too thick and leafy.
-> done on the copy (S/r3/places.py): dry lotus over two thirds of the pond; four palms in the court, clipped trees, hedges, five junipers and five 南洋杉 at the garden of 人社二館; pines of 旺宏館 with thinner trunks come with the models of the third round.

### from fix-ground, 15:10 — lawns in winter: my shader change is ready, it waits for your parameter
Please register it in project.godot as a float with the name "winter": 0 in summer, 1 in January at the latitude of 新竹, 0 all the year where no winter is (below about 18 degrees), slowly between; set on the RenderingServer when the month changes. Lawns, grass blades and the far lawn read it from ground_look.gdshaderinc (my file, I put my lines in as soon as "winter=" stands in project.godot). If you would rather have another name, tell me.
-> done on the copy: "winter" is registered in project.godot and set by daylight.gd; it goes in with round three.

### from fix-walls, 15:13 — planting beside the photographs in the new build (pairs_nthu_1500.jpg, pairs_nycu_1500.jpg)
1. 固態 (c07): the clipped 羅漢松 before the front cannot be seen in ours; the photograph has a row of them.
2. 工程六館: one big spreading tree stands in the middle before the house; the photograph has slender ones there, and the front is open.
3. 校門 with 化工館: a large tree hides the corner of green glass of 化工館, which the photograph shows free.
4. 電子資訊大樓: the pond before it is nearly bare in winter; the photograph has a dense stand of brown stalks.
None of it is urgent; for round three, on your copy.
-> drafted for the third round (S/r3/places.py, 15:25): 1 a row of seven clipped trees; the old ones were cut down by the rule for crowns beside houses, which took steps and low walls for a house. 2 the banyan came from the 15 % of other kinds in a named grove; small planted groves are of one kind now. 4 stalks over two thirds of the pond, thicker and redder. -> not done: 3, the survey of the heights of the leaves shows these camphors 13 to 14 m high; the photograph is older and they have grown.

### from fix-ground, 15:19 — _lay_pipes() read: agreed, one wish
1. The rule is right as it stands, also is_bridge() and the ford. One wish: where a footpath runs beside a road, two pipes lie close together and a hole of a metre or two is left between them. Please join two pipes of a course when less than about 4 m of open bed would remain (run[a2] - run[b1] < 4 / STEP).
2. Rail or kerb above 1 m of fall: later, from course["pipes"]; not in this round.
3. "winter": good, my lines go in as soon as the name stands in project.godot.
4. For your planting: the field of rubble before 清華大學配水池 (-715, -190) comes from the area landuse=construction (藝術學院大樓暨美齋宿舍) on the map; I leave it.
-> done: 1 on the copy (15:33). 2 later, yours. 3 waits for "accepted". 4 the rubble comes from the map's construction area; I leave it as well.

### from the coordinator, 15:37 — conifers in moscow_kremlin have lost their needles (for after the campus)
I compared pictures of 04:21 and 15:30 (shots/photo/fix-walls/a4 and a5, wall, basil, domes; sheet: scratchpad/landmarks_cmp.jpg). The spruces along the Kremlin wall were full dark cones this morning; now they are bare stems with a few tufts, and the small trimmed ones before the mausoleum are nearly gone. The broad-leaved trees look better than before.
Please find out by reading which change did it (spruce model, leaf cards, distance levels, or a scene file that names an older model). No game run and no build for it now. If the same rule also draws conifers of 新竹 or of the campuses (pines, 柏, 落羽松, 杉 in the hills), say so soon, because then it belongs in front of "region starts"; otherwise it waits until the other scenes have their turn.
-> found, repair drafted (fix-plants, 15:40): plant.gdshader between 08:25 and 10:53, my rule that a twig seen from its edge is not drawn (limit 0.06 to 0.32 before, 0.20 to 0.54 now). Twigs of a spruce lie flat on their boughs (87 % level), so a person who looks at them level loses 42 % of the needles; broad-leaved trees lose 15 % and look better for it. Scene file and model are not the cause. Repair in the model, not in the shader: twigs of conifers hang from the bough at all angles, the loss of spruces goes to 21 %. It needs a bake of the library and no build, so nothing of it has to stand before "region starts". In the drafts of round three (S/r3/places.py).
   新竹 and campuses, share lost now -> after: cedar 23 -> 23 % (5.9 million trees in the hills, not harmed), pine 17 % (not harmed), 落羽松 35 -> 26 %, 南洋杉 34 -> 21 %, juniper 11 %, clipped 16 %. Spruce and hemlock: none in the region as it is; if the new rules plant some above 2,500 m they come with the repair.

### from the coordinator, 15:41 — conifers: agreed, goes into round three
Your repair (twigs of conifers at all angles) goes in with round three. Before that, one before/after picture from your copy at the same standpoints: the wall of moscow_kremlin, a 落羽松 and a 南洋杉 on the campus, and a slope of cedars; and the flicker while walking at the cedars, because the edge rule was made against flicker. If the flicker gets worse than 1 %, tell me before it goes in.
-> will be done with the pictures of the copy of the game, before round three goes in.

### from fix-walls, 15:41 — third round: what stands new on the ground, for your places.py
1. 固態 has real steps, a pavement and a name wall now (nycu/blocks.py forecourt()): of your clipped trees one at (598, -468.8) stands on the wall and one at (605.5, -445.3) on the pavement (x east, y north); better (602.2, -470.1), the other one away or beside the pavement. The pavement is a map area with "worldgen:laid", the steps are in my list of modelled ground.
2. 北大門: the name wall is 1.5 m nearer to the road and higher; the photograph (nc_05) shows a clipped hedge of about 0.6 m at its foot over the whole length. Yours if you want it, otherwise tell me and I model it.
3. moscow_kremlin: the spruces along the wall look like bare sticks in the pictures of 15:30 (shots/photo/fix-walls/a5), they were full at 04:20 (a4). Later, after the campus.
-> done: 1 trees moved off the pavement. 2 yours, gates.hedges() follows the wall. 3 explained, see 15:37.

### from fix-ground, 15:41 — "winter": it runs on my copy, one wish for the tropics; my shader checks beside your ride
1. Your line in daylight.gd runs on my copy of the game with my lawns. One wish: near the equator the lawn stays green the whole year, so please multiply it with smoothstep(14.0, 24.0, absf(latitude)). The meaning stays: 1 in January, 0 in July.
2. I ran three shader checks of some seconds each between 15:41 and 15:43 while your ride_new was in the game. If its frame rate looks odd at one place, that is me.
3. Coming in the third round: lawns starve in the shade of trees clump by clump (straw, soil, single leaves). It hangs on sky_share(), so it works in squares as in scenes, and costs nothing (one read of land_fields is moved, none is new, except one for every tuft on a lawn).
-> done: 1 the factor for the tropics is in. 2, 3 seen.

### from fix-walls, 16:01 — 學生活動中心: its main door is on the other side now, and two photographs for your places
The entrance with the green gable stands on 環校道路 (580, -449), not in the garden (photographs walls/ref/nc_62, nc_63). Between the wall (x 590.5), the road and the door lies a lawn with a banyan with hanging roots, about (602, -428), and rings of steel on a cone (597.5, -436), which I have modelled. In the garden stands 九思亭 at (464, -437), now 9 x 7.4 m with a hipped roof (nc_00, nc_15): around it clipped shrubs, red cordylines, two old trees within 4 m, boulders on the lawn to the south-west. Nothing should grow inside its floor.
