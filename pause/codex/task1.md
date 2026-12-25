You take over the programming of the game「世界風景生成器」(Python builds scenes from map data, Godot 4.8 shows them). The Claude agents who worked on it have stopped; you are the only one who writes code now. A coordinator (Claude) runs long jobs, takes the pictures, reviews your work and puts it into the project.
Goal of the user: the two campuses 清華大學 and 交通大學 done well, every building can be entered and explored, pictures look like photographs, and later all of 新竹 as one map with both campuses in it.

Where you work
- YOUR COPY: C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/round3 (called R). It is a git clone, branch round3, in which the coordinator has merged the third round of five authors on 25 December, 18:05. Everything you change is in R.
- THE PROJECT: C:/Users/enoke/Desktop/Program/GAME (called P). Read only for you, but for P/pause/codex/ (your notes). Games are running from P right now, so a changed file there would spoil a measurement.
- R/data/cache, maps, models, regions are links into P/data, and R/data/scenes holds hard links to the real scene: read them, never write, move or delete anything in them.

Rules
- Your quota is limited and may end at any moment. Do not print long files or logs, search with rg and read the lines you need. After every finished step add two or three lines to P/pause/codex/progress.md: done what, in which files, tested or not, what comes next. Leave the copy in a state that runs.
- No internet in your sandbox. Do not look for ways around the sandbox. If something is refused, write it down and go on with other work.
- Commands go through Git Bash: "C:\Program Files\Git\bin\bash.exe" -lc "cd /c/... && ...". Python: /c/Users/enoke/Desktop/Program/GAME/.venv/Scripts/python.exe -X utf8 -B, with PYTHONPATH on R and R as the current folder.
- The computer has about 3 GB of free memory, and a game runs beside you for the next hour and a half. Everything above 300 MB or a minute goes through the queue: `bash /c/Users/enoke/Desktop/Program/GAME/tools/check.sh COMMAND` (it changes the current folder to P, so begin COMMAND with a script that changes back to R).
- Do not start the game and no whole build; write into the progress file what should be looked at (place, direction, hour), the coordinator does it.
- No git commit, reset, stash or checkout; the coordinator commits. Delete nothing that you did not make. Stop no programs but your own.
- Code and comments in plain English like the code around them, texts in the game in Traditional Chinese. General rules, no repair by hand for one scene, except inside worldgen/landmarks/. No recognisable persons, no real company names or logos.

Read first, only what you need: P/pause/README.md, then P/pause/fix-ground/README.md and P/pause/fix-walls/README.md. The other notes in P/pause when a step names them.

Steps, in this order
1. Check the merge by reading `git diff 73bc091 --stat` and the places where two authors touched the same function: worldgen/landmarks/nthu/kit.py (lift, cuts, way_in and m.flights: fix-ground's flights should be in the list of flights of fix-walls), nthu/__init__.py and nycu/__init__.py (site), nthu/courts.py, nycu/grounds.py, compose/terrain.py, compose/planting.py, nthu/lake.py, godot/scripts/daylight.gd, godot/project.godot, tests/test_landmark_nthu.py and test_landmark_nycu.py. Repair what was lost or stands twice.
2. All tests of the copy: `bash /c/Users/enoke/Desktop/Program/GAME/tools/check.sh bash /c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/round3/tests.sh` (four groups; name single groups to repeat them; logs in R/logs). It takes about 8 minutes, so read code for step 3 meanwhile. Repair the code, not the test, unless the test itself is wrong, and then say why.
3. Houses that cannot be entered on foot. P/pause/campus-interiors/README.md names them: 高能光電實驗室 8d32, 倉庫 581b, 7fc7, a17a, 8ac7, 交誼廳與自習室 8f71, 宿舍附樓 4bfa and 7c30, 實驗附樓 6d11, and 14 more nobody has looked at. fix-walls has rules for some. Find out with P/pause/campus-interiors/scripts/reach.py (works on folders; see its head and reach3.sh) or a smaller check of your own whether every one of the 316 houses has a door which a walker reaches from a road: slope up to 52 degrees, edges up to 0.3 m, body 0.7 m wide. The user wants every building open, so repair the rule until none is shut, and add a test.
4. Triangles: 清大 has 933,859, the aim is below 900,000 without a visible loss (P/pause/fix-walls/scripts/budget.py measures it). Save where nobody sees it.
5. P/pause/campus-interiors/patches/step.patch (the player steps over edges up to 0.3 m) and its conditions in P/pause/coordinator/inbox/campus-interiors.md (last letters): put it into R, read it critically, and add to P's README text in R/README.md the line that is missing.
6. P/pause/fix-ground/README.md "Open" 6 and 7: the 24 doors whose road is nearer than their porch, and the bicycle parking at (-90, 168) with a slope of 150 %.

Final message, short: what changed and in which files; tests with their results as printed; what you did not test; the list of places the coordinator should look at; what is open.
