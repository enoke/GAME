# One map: the whole of 新竹 with both campuses (wish of the user, 25 Dec 13:25)
In the user's words: "Let one agent join up the maps of the whole of 新竹, 清華大學 included." Owner: fix-plants. Your lotus patch stays yours (after "ground in"); the other scenes and the seasons wait.

## What is there (looked up at 13:27)
- data/scenes/新竹: one frame, 426 squares of 2048 m, all in ONE connected piece (columns -14 to 13, rows -15 to 14), loaded around the player by region_world.gd. Built 02:48 to 04:05 with the rules of that night; only a few squares are newer.
- The campuses are in it as landmarks nthu (-15302, 11936), nycu (-15036, 11078), qingjiao_path (-15198, 11484), but in the old state and WITHOUT ANY ROOM: no landmark of the scene has "indoors", although _landmark() in worldgen/region/build.py (line 127) can write them.
- The campus of today (317 houses, 24,000 rooms, new outsides, forecourts, trees) exists only in the scene 清華大學與交通大學.
- Sea: the coastal squares have no water; the remedy lies in photo/vista/sea (codex-vista, not in the project yet, needs no rebuild).

## What the user shall get
One world without a loading screen: start anywhere in 新竹, walk down 光復路 into 清華大學, enter its houses, over 清交小徑 to 交通大學, enter those, out through the 北大門 into the 科學園區, to 竹北, to 竹東 and on into the mountains of the county.

## Done means
1. The campuses in 新竹 are the same as in their own scene: houses, rooms on all storeys, forecourts, lawns, trees, lakes, names of houses and storeys. Same rules, no second version of anything. If the two builds differ, find out why and make it one rule.
2. Every border between two squares (all neighbours of the 426) is checked by a program: height of the ground, roads, footpaths, rivers, tracks, walls and houses go on without step, gap or double. The same for the ring where the campus landmarks meet the streets of the city. Write the numbers down; a step above 5 cm on a road or path is a fault.
3. By road one gets from the main gate of 清大 to every square that has a road: check with the net of roads across the borders and the bridges, list what is cut off and why (real gaps are fine).
4. Walked in the game with the key held down, no jump, no fall, no script error: (a) 新竹車站, 光復路, main gate of 清大, into 旺宏館 and out, 清交小徑, into 浩然圖書館 and out, 北大門, 科學園區; (b) 科學園區 to 竹北 over the bridge of 頭前溪; (c) 科學園區 to 竹東 and 內灣; (d) 南寮漁港.
5. Frame rate on these ways 55 on the average and 30 for the slowest 1 % at 1080p 高, no stop longer than 100 ms when squares or houses load; memory written down.
6. One entry in the game opens it; the list of places holds both campuses, 清交小徑 and the known places of city and county.

## Order
A. NOW, beside round two of the campus: reading, the border check on the squares as they are (2 and 3 need no build), the way rooms get into the region, on a copy. The build queue may be used while it is idle, at most 3 squares at a time and never the game before the new campus has been swapped in. Memory is short: one program at a time, through tools/check.sh or tools/heavy.sh.
B. After the campus build of round two has been walked and accepted: the squares of the campuses and their neighbours with rooms (tools/squares.py), then route (a).
C. When the coordinator writes "region starts": all 426 squares with the frozen rules. The build of last night took about an hour and a half. City first, then county, so that the part around the campuses can be used early. Build so that the old region stays usable until the new one is whole.
D. Routes, frame rates, pictures; report.
Shared files: region_world.gd, worldgen/region/* are yours from now on; tell the others in all.md before you change what a square file holds. indoors.gd and worldgen/indoors belong to campus-interiors, skyline and sea to codex-vista (letters only, inbox/fix-vista.md).

## Added 14:12
- 21 tests of tests/test_landmark_hsinchu_city.py (line 202) are skipped, because they read a scene 新竹市中心 that is not there any more. Let them read the region 新竹 instead (its landmarks and squares), so that the landmarks of the city are tested again after "region starts".
