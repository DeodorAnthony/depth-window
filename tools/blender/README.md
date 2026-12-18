# Blender scripts for Sightline's models

These build the game's models from code, so they can be tweaked and rebuilt.

- `sightline_lib.py`: shared helpers (materials, low-poly parts, preview renders, glTF export).
- `10_islands.py`: the floating grass islands, three variants, exported as `islands.glb`.
- `20_hero.py`: the caped hero with a skeleton and "Run" and "Idle" loops, exported as `hero.glb`.
- `watcher.py` / `stop.py`: run in Blender's Python console to have Blender run any script
  dropped into `~/3D Objects/sightline/inbox` (output goes to `outbox`). Closing Blender stops it.

Exports land in `~/3D Objects/sightline/outbox`; copy them to `game/assets/`.
Built with Blender 2.92 (also written to work with 3.x).
