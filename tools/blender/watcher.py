# Sightline helper for Blender (2.8+). Runs scripts dropped into sightline\inbox, one at a time,
# writes what they printed to sightline\outbox\<name>.log, then moves them to sightline\done.
# It only lives as long as this Blender session: close Blender (or run stop.py) to stop it.
import bpy, os, io, time, traceback, contextlib

ROOT = os.path.join(os.path.expanduser("~"), "3D Objects", "sightline")
INBOX, OUTBOX, DONE = (os.path.join(ROOT, d) for d in ("inbox", "outbox", "done"))
for d in (INBOX, OUTBOX, DONE):
    os.makedirs(d, exist_ok=True)

def _sightline_tick():
    try:
        names = sorted(n for n in os.listdir(INBOX) if n.endswith(".py"))
    except OSError:
        return 1.0
    for name in names:
        src = os.path.join(INBOX, name)
        try:
            if time.time() - os.path.getmtime(src) < 1.0:   # still being written
                continue
            with open(src, encoding="utf-8") as f:
                code = f.read()
        except OSError:
            continue
        log, ok = io.StringIO(), True
        try:
            with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                exec(compile(code, src, "exec"), {"__name__": "__sightline__", "ROOT": ROOT})
        except Exception:
            ok = False
            log.write(traceback.format_exc())
        with open(os.path.join(OUTBOX, name[:-3] + ".log"), "w", encoding="utf-8") as f:
            f.write(("OK\n" if ok else "ERROR\n") + log.getvalue())
        try:
            os.replace(src, os.path.join(DONE, time.strftime("%Y%m%d-%H%M%S_") + name))
        except OSError:
            pass
    return 1.0

old = bpy.app.driver_namespace.get("sightline_tick")
if old and bpy.app.timers.is_registered(old):
    bpy.app.timers.unregister(old)
bpy.app.driver_namespace["sightline_tick"] = _sightline_tick
bpy.app.timers.register(_sightline_tick, first_interval=1.0)
print("Sightline watcher is running. Drop scripts into", INBOX)
