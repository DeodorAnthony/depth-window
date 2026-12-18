# Blender scripts for Sightline's models

These build the game's models from code, so they can be tweaked and rebuilt.
The textures come from `tools/textures/make_textures.py`; put its output in `~/3D Objects/sightline/textures`.

- `sightline_lib.py`: shared helpers (materials, low-poly parts, preview renders, glTF export).
- `10_islands.py`: the floating grass islands, three variants, exported as `islands.glb`.
- `20_hero.py`: the young warrior (sword, pauldron, headband, cloak) with "Run" and "Idle" loops, exported as `hero.glb`.
  The cloak and headband tails hang on bone chains that the game simulates as cloth.
- `30_ruins.py`: floating rubble, broken pillars, an arch and a cut block, exported as `ruins.glb`.
- `watcher.py` / `stop.py`: run in Blender's Python console to have Blender run any script
  dropped into `~/3D Objects/sightline/inbox` (output goes to `outbox`). Closing Blender stops it.

Exports land in `~/3D Objects/sightline/outbox`; copy them to `game/assets/`.

For colour-only changes there's no need to re-export: `python3 tools/glb_retex.py IN.glb OUT.glb --image NAME=FILE.jpg --color MATERIAL=#rrggbb`
swaps textures and material colours inside a .glb (`--list` shows what's there). Keep these scripts in step with
any such change so the next full export matches.
Built with Blender 2.92 (also written to work with 3.x).
