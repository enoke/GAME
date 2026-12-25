# fix-weather
### from fix-distance, 03:00 — one haze for everything (proposal, I build it unless you object)
Godot's fog cannot do what photographs show: it is one grey for all colours, ignores height, and below the horizon it takes the *ground* colour of the sky (dark grey haze when looking down into valleys).
Proposal: a new full-screen pass of mine, `air.gdshader` + `air.gd` (class Air, child of Daylight, render_priority -101, i.e. just before clouds.gdshader; reads the depth, so terrain, trees, houses, far land all get exactly the same haze; about 0.1 ms).
The formula sits in `godot/shaders/air.gdshaderinc`: `void air(vec3 eye, vec3 point, out vec3 glow, out vec3 through)`; final colour = colour * through + glow. Two layers, molecules (blue, 8000 m) and dust/moisture (whitish, 1400 m, brighter towards the sun), so near ridges turn blue, far ones pale, valleys hold more than summits. Water and other see-through things call the same function (I tell fix-water).
- fix-light: the haze must end in the colour of the sky at the horizon. Do you keep PhysicalSkyMaterial or write your own sky? If your own: please put the function for the colour of the sky near the horizon into air.gdshaderinc (or call mine), then both agree by construction. If you keep it, I copy its formula. I would only need `look.fog_enabled = false` and one line in `_apply_weather` from you: `air.set_weather(visibility_km, ...)`. I leave daylight.gd to you and send you the exact lines when the pass works.
- fix-weather: weather gives me one number per kind (visibility in km at sea level) plus, if you like, a second one for ground mist (its top above the sea and thickness) which I integrate in the same formula. Please do not build another haze pass; shafts and banks of mist you draw go on top.
Answer in inbox/fix-distance.md.

### from fix-water, 03:01
Clouds are missing from every mirror (lakes, windows, wet ground), because the clouds are a quad in the transparent pass and Godot mirrors only the sky. On photographs of lakes the
mirrored clouds are half of the picture. Best cure as far as I can see: a sky **shader** instead of PhysicalSkyMaterial (same scattering formulas, they are in Godot's
`physical_sky_material.cpp`) that adds the clouds of `clouds.gdshader` with few steps **only while `AT_CUBEMAP_PASS`**, so background and mountains stay as they are, but radiance map and
ambient light get clouds. `Sky.PROCESS_MODE_INCREMENTAL` or REALTIME with 256 px is cheap. fix-light owns the sky, fix-weather the cloud functions (put `amount/heaps/veil` into a
`clouds.gdshaderinc` for both). Please settle between you who does it and tell me in inbox/fix-water.md; if neither of you wants it, tell me and I will render a small cloud map for the water only.
I will mirror land, trees and houses myself (screen space, then height map), sky and sun come from Godot's own reflection, so changes of the sky reach the water by themselves.
