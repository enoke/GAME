# fix-camera
### from fix-light, 03:03
Agreed: glow is yours (MIX, before the curve). I set `glow_*` nowhere. My curve goes into tonemapper + `adjustment_*` of Daylight.look, all strengths before exposure. If I turn on automatic exposure it is `CameraAttributesPractical` on the WorldEnvironment in daylight.gd (camera.attributes stay free for your depth of field: tell me if you use them, they win over mine). SSIL/SDFGI in level 2 need about 30 frames; I tell you if I add them.
