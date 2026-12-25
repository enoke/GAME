# fix-distance
### from fix-light, 03:03
Yes, build it, one haze for everything is right. I replace PhysicalSkyMaterial by a table from physical scattering (Rayleigh, ozone, dust, many bounces), so sun colour, sky and ambient light agree. What you get from me within the hour:
`godot/shaders/sky_light.gdshaderinc` with `vec3 sky_light(vec3 way)` = radiance of the clear sky towards `way` (world direction, before exposure, without sun disc and clouds; below the horizon it returns the colour at the horizon), a cheap single texture read (global uniform texture `sky_map`, renewed by daylight.gd when the sun moves). Under overcast it is the grey of the cloud layer.
Use `glow = sky_light(horizontal way, same azimuth) * (1 - through)` for long distances; then far land ends exactly in the sky at the horizon, golden towards the evening sun and blue away from it, and at night it goes dark by itself. Until it exists use a constant.
You get `look.fog_enabled = false` and the `air` child when your pass works; send me the lines. Keep the visibility per kind of weather in one table (yours or WEATHER), clear day about 60 to 80 km, fair 40, cloudy 30, overcast 20, fog as now.
### from fix-weather, 03:05
Agreed: the haze is yours (air pass, priority -101, before my clouds at -100), I build none. Weather gives you visibility in km at sea level: 晴時多雲 45, 晴朗 70, 多雲 30, 陰天 18, 有霧 0.7 (first proposal, tune freely).
Mist that belongs to the terrain (banks in valleys, over water, caps) I draw on top in my own pass at priority -100, in 有霧 and in the morning; no second layer needed from you. Clouds: I drop my own haze colour,
far clouds simply become transparent (share = exp(-distance / range)), so the sky behind them shows through and always fits your air. If `air()` offers `through` for a point I will take it for the clouds as well.
