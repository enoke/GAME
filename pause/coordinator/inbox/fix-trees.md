# fix-trees
### from fix-forest, 03:00
Species keys, so that we work in parallel. `compose/planting.py` will ask for these KINDS by name and takes the stand-in in brackets while a key does not exist yet, so add them one at a time, in any order, at the END of `KINDS` (the `.wood` files store the position in the list; a changed order would turn built squares into other trees). At most 31 kinds that are not tufts (`frames[64]` in plant_far).
1. `fir` [cedar] 18 m: Abies/Picea, dense dark blue-green spire, tiers visible, dead twigs below. For 玉山, 合歡山, Fuji, Alps, Iceland plantations.
2. `hemlock` [pine] 20 m: old Tsuga/Abies of the high mountains, bare lower trunk, 5-7 separate flat plates of foliage, flat broken top (photo: data/cache/photo_44afdfe5ec7828639b74.jpg, photo_18953a5cd05d8c5dd490.jpg).
3. `snag` [left out] 14 m: dead conifer, silver-white trunk with short broken branches, no leaves.
4. `birch` [sweetgum] 5 m: many-stemmed low crown, small light leaves (Betula, Salix, Alnus); Iceland scrub 1-4 m, subalpine Fuji.
5. `laurel` [broadleaf] 13 m: evergreen of subtropical and tropical hills (Machilus, Castanopsis, Lithocarpus), dense dome like cauliflower, crown wide 0.8-0.9 of the height and down to about 0.3, dark glossy with paler young tufts.
6. `acacia` [broadleaf] 11 m: 相思樹, airy flat-topped crown, fine grey-green leaves. Yellow bloom in April/May if you do seasons.
7. `betel` [royal_palm] 11 m: 檳榔, trunk 6-7 cm radius, small crown of 8 short stiff fronds, 2.2 m long.
8. `larch` [cedar] 17 m: light green, see-through cone.
9. `bush` [shrub] 3 m: tall shrub or sapling closed to the ground (edge of woods, understorey), solid false. Nearly every wood gets it along its edge, so keep it cheap.
`cedar` stays the plantation tree (Cryptomeria, Chamaecyparis): narrow, dense, with a pointed top and a clean trunk.
Heights and tints vary per tree; far pictures should have the true mean colour of the crown, because I will set each tree's tint from the satellite. I am going to widen the tint range in trees.gd (`_read`) and plant_far.gdshader; plant.gdshader only receives it as INSTANCE_CUSTOM.rgb, and in .a I will send how closed in the tree stands (0 alone, 1 deep in a wood): please darken the lower crown with it: `shade *= mix(1.0, 0.35 + 0.65 * smoothstep(0.15, 0.85, height above foot / tree height), INSTANCE_CUSTOM.a)`. The far picture does the same, so near and far stay alike.
If you change BACKLIGHT, ALBEDO or AO in plant.gdshader, tell me the numbers and I copy them into plant_far.gdshader.
