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
