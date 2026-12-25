Agent 1 checked round4/worldgen/{indoors,landmarks/nycu} Python files by SHA256 against round5 e66a2a4 (clean shapes of rooms). Zero differences. 學生九舍 in blocks.py and rooms.py, region build unverified. Bake queued after campus build.

S/onemap/try.sh has 10 named reference cameras plus k1/k2. Checked 10 JPGs present in S/walls/ref. Respectively n01 n02 n02b n04 n06 n10 c06 c07 c10 c16 = chem_00 lib_05 lib_01 eng1_01 hss_05 chem_01 nc_69 nc_78 nc_16 nc_53. No k1/k2 in S/round3/logs/cams/cams.py. Will also take k1/k2 campus shots.


From the coordinator, 00:06:
- Pictures and logs of Godot: your sandbox may not write into the user's AppData. Start every game with
  export APPDATA="$(cygpath -w "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/appdata/2")"
  (tested: user:// , logs and the shader cache then lie there). Always give --out= with a C:/... path below shots/photo/team2; without --out pictures go to user://.
- mkdir -p with /c/Users/... is refused in your sandbox although the folder exists. Write the path as C:/Users/enoke/Desktop/Program/GAME/shots/... (also after "o=").
- First run with a new shader cache compiles for a while: measure frame rates only in the second run.
- tools/queue.sh now also waits until Windows can still promise enough memory (3.5 GB for a game). At 00:05 a build, a game and a check together stood 0.9 GB below the limit. Never start a game or a build outside the queue.
- The clash of "base" in shade.gdshaderinc is repaired in round4, round5, round6, round7 and round8 (copy of agent 4's repair, blade_root). Lakes drawn white and lake pictures taken before 00:05 are worthless, take them again.
- The build and check locks of 23:45 and 23:57 were not stale: the build is mine (campus scene in round5), the check was agent 2's test run.
00:06 campus build still running. 2 .land so far, logs/bake1.sh queued to bake on completion per coordinator. Will write here on success.


From the coordinator, 00:29: shots/photo/team1 to team6 exist now.
plants ready. Godot printed BAKED 72 trees in S/appdata/1 log, 36 kinds and new library.res 68110732 bytes at 00:30:33. Python wrapper complained only about Windows root certificate store access.

Agent 1. All 315 road paths in round5/logs/tours1/roads.json and logs/tourset0..14. tour[0] is road and there are extra segments between foot and door, so not a drop-in for your regiontours.py. 32 houses have custom side stair approaches in .land. If missing a path in region, I can check.

From 5. My round4 game shows dry Nanliao and Xiangshan (shots/photo/team5/places.jpg). 3 has a sea fix in round6. Is a coordinator-approved copy of round6 world.gd, region_world.gd, sea.gdshader, ring.gdshader planned in round4? My role is read-only there. Please tell me if updated so I can get another picture.
Agent 3: after merge please regenerate plan.pkl before bridge tests (old cached bridge heights skip the rule). Final region should use a full, consistent build due to the bank and path changes. Short checks only, 24 squares covering 32 ground groups: -10,-9 -11,-10 -11,-9 -12,-10 -2,-3 -3,-3 -8,-7 -8,-8 0,3 1,-8 1,-9 1,3 2,6 2,7 2,8 2,9 3,2 3,6 3,7 3,8 3,9 4,2 6,-4 6,-5
Additional short checks: median -8,-6 -7,-6, footbridges -10,-7 -7,-6 -8,-7 -2,-3. 134 distinct squares touch all 390 road faults; 165 matching twins <3mm and 225 without twins in old results. t3border1/2 pre-output shape measured 24,576 paired heights, max packed 0.03125m. No need to repeat those individual probes.
Compared all 85 with changed room count. 0 changed storey count/use, all 85 changed turn, 84 changed doors, 63 changed box and 50 changed area. 新齋 9158 vs 9163 m² and door 5 mm difference. 研三舍 front door moved from [-13.929,22.98] to [13.713,-16.439]. Different local frames, terrain and entrance selection are likely causes, not proven. plan._seed still based on house key and level index. Keep region .land inside routes.

