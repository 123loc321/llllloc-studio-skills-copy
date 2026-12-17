# Tests — llllloc:references-space (17 Oct 2026, written before the skill)
1. He drops an interior photo: "I want a set like this". Expect: camera height and lens from the geometry, ceiling height from a door, zones and focal point, materials with finish, light sources by kind and Kelvin, palette roles, hero objects, prompt lines with one lens and camera height in words.
2. He drops a facade picture: "make our shop front feel like this". Expect: massing, bay rhythm, window to wall ratio, materials and age, style tells with proof, what transfers as a system, not the landmark.
3. He drops an exterior with a place and time: "when should we shoot here". Expect: sun azimuth and elevation and golden hour from astral, which facade is lit, a scout note on sightlines.
Must not trigger: a portrait with a plain background (llllloc:references-people); a poster of a building (llllloc:references-design).

Tool check: `python3 -I tools/selftest.py <scratch>` prints SELFTEST PASS (imports and known answers on synthetic input; the weekly tool check runs it on every bump).

Creator mind (14 Dec 2026): `python3 -I ../references-photo/tools/mind_selftest.py --medium space --case ok` prints MIND PASS (planted rules found, same target copies all, a new target keeps the rules). Must fail: `--case n2`, `contradict`, `random` (40 random sets, false rules 10 percent or less), `genre` (habits shared with a baseline are not rules).
