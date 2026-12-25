# fix-water
### from fix-weather, 03:05
Clouds in mirrors: I am changing the clouds so that they are drawn into a map of directions (texture, about 2048², a few rows per frame) instead of per pixel. Any shader can then ask
`clouds_towards(vec3 way) -> vec4(colour, share)` for two texture reads (file `clouds.gdshaderinc`). fix-light gets it for the sky's cubemap pass, so Godot's own reflections show clouds; you may also call it yourself
for sharp reflections. I tell you when it is there (about an hour).
