# Motion, speed and light through the day, measured 25 December

1920 x 1080, quality 高, RTX 4050 Laptop. Other programs (builds) ran beside, so a quiet machine is somewhat faster.
Budget: average at least 55 fps, slowest 1 % at least 30 fps, video memory below 5 GB.

## Speed
| scene | standing, turning (`bench`) fps / slowest 1 % | run (`ride`) fps / slowest 1 % | video memory | within budget |
|---|---|---|---|---|
| skogafoss | 90.4 / 57.4 | 95.2 / 63.8 | 1346 MB | yes |
| 新竹 (region) | 65.8 / 42.8 | 79.4 / 46.9 | 1739 MB | yes |
| 清華大學與交通大學 (build of 11:31) | 67.1 / 38.0 | 81.3 / 45.4 | 1650 MB | yes |
| 日月潭 | 81.4 / 48.6 | 73.7 / 43.4 | 1375 MB | yes |
| 玉山 | 61.7 / 35.8 | 66.2 / 39.6 | 1347 MB | yes |

## 清華大學與交通大學, build of 14:24 (round two), measured 15:18 to 15:25
All queues held. Two other jobs ran beside all the same (letters of fix-walls 15:21 and fix-ground 15:24: one processor core for most of the time, short
checks), so the figures are rather too low than too high. Average fps / slowest 1 % fps, time of the graphics card; the build of 11:31 for comparison.
| place | first | second | card ms | 11:31, card ms |
|---|---|---|---|---|
| start | 69.5 / 47.2 | 73.5 / 45.9 | 12.5 | 13.1 |
| 梅園 side, clock (62, -478) | 68.9 / 44.8 | 76.1 / 58.3 | 12.4 | 13.3 |
| 大禮堂 (-38, -561) | 69.4 / 42.5 | 73.3 / 43.8 | 12.7 | 13.9 |
| 交大, middle (468, 470) | 59.6 / 45.1 | 59.6 / 44.5 | 15.8 | 17.1 |
| lawn (140, -585) | 66.6 / 52.7 | 69.9 / 55.3 | 13.5 | 14.8 |
| inside 旺宏館, hall | 69.5 / 57.2 | 78.6 / 60.5 | 12.0 | 12.8 |
| inside 教育館, 1F | 68.7 / 38.5 | 86.3 / 67.4 | 10.8 | 11.7 |
| inside 浩然圖書館, hall on 2F (new outline) | 81.9 / 59.6 | 96.2 / 75.7 | 9.7 | 11.5 (1F) |
| inside 工程三館 (交大), entrance | 79.2 / 53.6 | 90.9 / 68.1 | 10.2 | 11.4 |
| inside 立體機車停車場, 1F | 65.5 / 48.9 | 75.4 / 57.9 | 12.5 | 13.5 |
| corridor of 研三舍, 1F | 77.2 / 56.1 | 89.8 / 66.0 | 10.4 | 11.2 |
| run of 700 m | 77.4 / 42.9 | 84.5 / 49.9 | 10.9 | 11.4 |

Within the budget (55 / 30) everywhere, and about 1 ms faster than before round two although houses, trees and paving were added. Single frames of 30 to
72 ms come only in the first tenth of a second after a jump to another place; on foot none was longer than 43 ms.
Loading 9.5 and 8.8 s. Memory: 2.3 GB of RAM at most and to the end (2.1 at 11:31), the program has asked for 4.0 GB, 1.65 GB on the graphics card.
Flicker: walking at noon 0.72 % (0.60), evening 0.35 % (0.37), night 0.27 % (0.30), running 3.82 % (3.02), standing 0.01 %. The rise by day comes with the
stronger pattern of the lawns. Largest jump of brightness 0.23 of 255. Border: median 1.03 (0.47 to 1.14; the two low ones are dark roofs beside bright ones).

## 清華大學與交通大學, build of 11:31, measured 12:34 to 12:40 with nothing else running
All queues held, no other Python or Godot. Each place twice, in two starts of the game; during the first 30 s of the first start (loading, "around the
start") a short program of the coordinator ran beside, so the second value counts there. Average fps / slowest 1 % fps, and time of the graphics card.
| place | first | second | card ms |
|---|---|---|---|
| start | (72.8 / 43.2) | 67.1 / 38.0 | 13.1 |
| 梅園 side, clock (62, -478) | 67.6 / 42.9 | 70.6 / 53.4 | 13.3 |
| 大禮堂 (-38, -561) | 65.6 / 39.1 | 67.2 / 47.4 | 13.9 |
| 交大, middle (468, 470) | 59.2 / 45.6 | 55.3 / 37.5 | 17.1 |
| lawn (140, -585) | 65.9 / 50.6 | 63.5 / 51.0 | 14.8 |
| inside 旺宏館, hall | 73.9 / 56.6 | 71.5 / 41.3 | 12.8 |
| inside 教育館, 1F | 77.2 / 51.9 | 77.4 / 51.2 | 11.7 |
| inside 浩然圖書館, 1F | 83.6 / 59.9 | 79.6 / 59.3 | 11.5 |
| inside 工程三館 (交大), entrance | 78.9 / 54.7 | 83.3 / 60.2 | 11.4 |
| inside 立體機車停車場, 1F | 69.3 / 52.1 | 72.2 / 58.6 | 13.5 |
| corridor of 研三舍, 1F | 79.6 / 50.9 | 84.7 / 59.3 | 11.2 |
| run of 700 m | 80.8 / 43.4 | 81.3 / 45.4 | 11.4 |

Everything is within the budget (55 / 30); the tightest place is the middle of 交大 with 55.3 on the average. Single frames of 40 to 70 ms come in the
first tenth of a second after a jump to another place, while its houses load; on foot none was longer than 57 ms.
Loading: 8.7 s and (12.8 s). Memory: 2.1 GB of RAM just after loading, 1.5 GB after five houses; the program has asked for 3.8 GB and 3.95 GB, of which
1.65 GB lie on the graphics card. Godot itself counts 668 MB after loading (809 MB at most) and 698 MB after five houses.

## What the middle of 交大 (468, 470) costs, 13:05 to 13:40, 10 h, looking north, east, south and west, card 17.3 ms on the average
Saved when the part is left out, so the lines do not add up to the whole:
| part | ms | owner |
|---|---|---|
| trees, their shadows included | 4.4 | fix-plants |
| all shadows of the sun (of trees 1.6, land 0.4, streets 0.35, houses and models 0.1) | 3.45 | fix-light |
| ground cover: loose stones 1.2, turf 0.6, blades 0.5, the rest nothing | 2.15 | fix-ground |
| land | 1.8 | fix-ground |
| streets | 1.4 | fix-walls |
| edges smoothed (MSAA 1.35, SMAA 0.3 to 0.5) | 1.7 | fix-light |
| town, air, glow | 0.8, 0.8, 0.5 | |
| models, skyline, clouds | 0.3 each | |
| rooms | nothing | |

The processor needs 5 to 9 ms, 1.5 to 3 of them for the 800 to 1500 single draws of the models.

| change | north | east | south | seen |
|---|---|---|---|---|
| wider first parts of the shadow map (8, 22 and 50 % of 700 m instead of 4, 13, 40): the shadow pass | 2.0 -> 1.5 | 2.7 -> 1.6 | 3.0 -> 2.3 | no |
| lighter loose stones, finest only within 7 m instead of 12: the whole picture | 19.3 -> 18.3 | 19.1 -> 18.0 | 17.7 -> 15.3 | no |
| shadows only to 400 m | +1.2 | +2.1 | +1.2 | dearer, because the parts get finer |
| shadow map of 3072 instead of 4096, coarser models (1.5 or 2 pixels), turf to 50 or 75 m | 0 | 0 | 0 | not worth it |

The clock of the card wanders by about 5 % within a run; differences under 0.5 ms say nothing.

## 12 pictures per scene: 6, 9, 12, 17, 18:30, 22 h, July and January, all five weathers
No SHADER ERROR and no SCRIPT ERROR in any of the 12 scenes. Time of the graphics card at the start of a visit:
| scene | mean ms | worst ms |
|---|---|---|
| moscow_kremlin | 10.6 | 15.5 |
| 66.5_100.5 | 10.5 | 15.6 |
| 合歡山 | 10.7 | 12.1 |
| 東京鐵塔 | 12.4 | 13.0 |
| colosseum | 13.6 | 15.1 |
| skogafoss | 13.9 | 14.3 |
| 富士山 | 13.9 | 15.8 |
| 新竹 | 14.0 | 15.5 |
| 河口湖_大石公園 | 14.1 | 21.6 |
| 日月潭 | 14.9 | 17.0 |
| 清華大學與交通大學 | 16.3 | 29.6 (the start stands in the crown of a tree) |
| 玉山 | 19.5 | 22.1 |

## Flicker: share of the picture that jumps to and fro
| scene | walking, noon | evening or 17 h | night | running | standing |
|---|---|---|---|---|---|
| 清華大學與交通大學 | 0.60 % | 0.37 % | 0.30 % | 3.02 % | 0.01 % |
| 新竹 | 0.07 % | 0.26 % | 0.06 % | 0.53 % | |
| 日月潭, from the start | 0.23 % | 0.10 % | | | |
| 日月潭, shore and edge of the map, running | | | | 2.12 % (waves), 1.05 % | |
| 玉山, ridge before far woods, running | | | | 0.01 % | |
| skogafoss | 0.02 % | 0.02 % | 0.00 % | | |

Largest jump of brightness from one picture to the next: 0.24 of 255. One pop (2.4 of 255) in the first second after a jump to another
place of the campus, while bushes load; none on the way.

## Tasks
keys, light, walk: OK on skogafoss and 清華大學與交通大學.

border (brightness of the ground inside the edge over the far land outside, six places; the median must lie between 0.75 and 1.25),
measured 11:13 to 11:17 with the new far land:
| scene | median | single places | before |
|---|---|---|---|
| 日月潭 | 1.01 | 0.64 to 1.20 | 0.73, failed |
| 河口湖_大石公園 | 0.94 | 0.25 to 1.34 | 0.71, failed |
| skogafoss | 0.95 | 0.63 to 1.24 | 0.80 |
| 玉山 | 1.03 | 0.55 to 1.20 | |
| 合歡山 | 1.13 | 0.68 to 1.34 | |
| 清華大學與交通大學 | 1.09 | 0.49 to 1.20 (two places in the city, dark roofs inside and bright ones outside) | 0.80 |

A run at 10:55 to 11:00 is left out: the ground had no textures then.

## Tones of the 29 pairs of 15:00 (sheets of fix-walls), photographs against the game
Brightness at 5 / 25 / 50 / 75 / 95 % of a picture, mean red, green, blue, and saturation:
photographs 23 / 71 / 118 / 167 / 218, 121 119 112, 22 %; the game 29 / 76 / 123 / 165 / 221, 122 123 113, 21 %.
