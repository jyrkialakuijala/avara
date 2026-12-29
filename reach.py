"""Can every instrument that the lights, the held notes, the solos, the strikes and the zooms name be heard, over the whole range they use?

    python3 reach.py

An instrument that is switched off in the engine, or a pitch that its recorded notes do not reach, is silent without any message. Run this after a
change of WHO, HELD or PLAYS, or of the engine (engine/build.sh)."""
import os
import subprocess
import sys

import lights
import paths
import solos
import ticks

SNAP = 1.2                           # the engine takes a note of the chord near the wish: so far above it at most (about 3 semitones)
GLIDE = [(0, 68, 1307)]              # a zoom's glide: the strings, where its window in engine/patch.py is open
STEPS = [(17, 68, 300), (16, 300, 1307)]      # its steps: where a STEPPER has no note the harp takes it below 300 Hz, the celesta above; the same window

if __name__ == "__main__":
    ranges = [(w, a, b * SNAP) for w, a, b in (v[:3] for v in (*lights.WHO.values(), *paths.HELD.values(), *solos.WHO.values()))]
    ranges += [(who, *how) for who, how in ticks.PLAYS.values() if isinstance(who, int)]         # (the others are recorded strokes: ticks.test)
    ranges += GLIDE + STEPS
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.run(["node", os.path.join(here, "engine/built/instruments.mjs"), *(f"{w}:{a}:{b:.0f}" for w, a, b in ranges)]).returncode)
