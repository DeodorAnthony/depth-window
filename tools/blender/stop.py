# Stops the Sightline watcher in this Blender session.
import bpy
f = bpy.app.driver_namespace.pop("sightline_tick", None)
if f and bpy.app.timers.is_registered(f):
    bpy.app.timers.unregister(f)
print("Sightline watcher stopped.")
