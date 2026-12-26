"""Can every instrument that the lights, the held notes, the solos and the zooms name be heard, over the whole range they use?

    python3 reach.py

An instrument that is switched off in the engine, or a pitch that its recorded notes do not reach, is silent without any message. Run this after a
change of WHO, HELD or STEPPERS, or of the engine (engine/build.sh)."""
import os
import subprocess
import sys

import lights
import paths
import solos
import zooms

SNAP = 1.2                           # the engine takes a note of the chord near the wish: so far above it at most (about 3 semitones)

if __name__ == "__main__":
    ranges = [v[:3] for v in (*lights.WHO.values(), *paths.HELD.values(), *solos.WHO.values())] + [(w, 300, 900 / SNAP) for w in zooms.STEPPERS.values()]
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.run(["node", os.path.join(here, "engine/built/instruments.mjs"), *(f"{w}:{a}:{b * SNAP:.0f}" for w, a, b in ranges)]).returncode)
