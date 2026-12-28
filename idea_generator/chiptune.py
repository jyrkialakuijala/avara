"""A four-bar, four-voice preview: pulse lead, pulse arpeggio, triangle bass, noise drums."""
import array
import math
import sys
import wave

RATE = 44100  # Hz
BARS, BEATS, STEPS = 4, 4, 4  # bars, beats per bar, steps per beat
NAMES = "C C# D D# E F F# G G# A A# B".split()


def pitch(tune, degree):
    """Scale degree (any integer) to a MIDI note number."""
    octave, index = divmod(degree, len(tune["scale"]))
    return tune["root"] + 12 * octave + tune["scale"][index]


def note_name(note):
    return f"{NAMES[note % 12]}{note // 12 - 1}"


def hertz(note):
    return 440.0 * 2.0 ** ((note - 69) / 12)


def pink_steps(rng, count, octaves=5):
    """1/f sequence (Voss): octave k is redrawn every 2**k steps."""
    held, out = [0.0] * octaves, []
    for i in range(count):
        for k in range(octaves):
            if i % (1 << k) == 0:
                held[k] = rng.uniform(-1, 1)
        out.append(sum(held))
    return out


def compose(rng, mood, spec, duties):
    scale, (slow, fast), progressions, advice = spec
    tune = dict(mood=mood, scale=scale, advice=advice, root=57 + rng.below(8),
                beat_hz=round(rng.uniform(slow, fast), 2),
                chords=progressions[rng.below(len(progressions))], duty=duties[rng.below(len(duties))])
    count = BARS * BEATS * 2  # eighth notes
    lead = []
    for i, x in enumerate(pink_steps(rng, count)):
        degree = 7 + round(1.7 * x)
        if i % 4 == 0:  # strong beats: nearest chord tone
            chord = tune["chords"][i // (BEATS * 2)]
            degree = min((d for d in range(-7, 22) if (d - chord) % 7 in (0, 2, 4)),
                         key=lambda d: abs(d - degree))
        elif rng.uniform() < 0.2:
            degree = None  # rest
        lead.append(degree)
    lead[-2:] = [7, None]  # finish on the tonic
    tune["lead"] = lead
    return tune


def saw(phase, step):
    """Sawtooth with polyBLEP correction against aliasing."""
    y = 2 * phase - 1
    if phase < step:
        t = phase / step
        y -= 2 * t - t * t - 1
    elif phase > 1 - step:
        t = (phase - 1) / step
        y -= t * t + 2 * t + 1
    return y


def render(rng, tune, path):
    step_time = 1 / (tune["beat_hz"] * STEPS)  # s
    total = BARS * BEATS * STEPS
    out = [0.0] * int((total * step_time + 0.3) * RATE)

    def voice(start, length, freq, gain, decay, duty=None):
        """Pulse if duty is given, else triangle; one-pole attack, decay and release."""
        first, last = int(start * RATE), int((start + length) * RATE)
        step, phase, env = freq / RATE, 0.0, 0.0
        attack = 1 - math.exp(-1 / (0.002 * RATE))
        fall = math.exp(-1 / (decay * RATE))
        release = 1 - math.exp(-1 / (0.008 * RATE))
        target = gain
        for i in range(first, min(last + int(0.05 * RATE), len(out))):
            target *= fall
            env += (target - env) * attack if i < last else -env * release
            if duty:
                y = 0.5 * (saw(phase, step) - saw((phase + duty) % 1.0, step))
            else:
                y = 4 * abs(phase - 0.5) - 1
            out[i] += env * y
            phase = (phase + step) % 1.0

    def drum(start, gain, decay, hold):
        env, value, fall = gain, 0.0, math.exp(-1 / (decay * RATE))
        first = int(start * RATE)
        for i in range(min(int(6 * decay * RATE), len(out) - first)):
            if i % hold == 0:
                value = rng.uniform(-1, 1)
            out[first + i] += env * value
            env *= fall

    for i, degree in enumerate(tune["lead"]):
        if degree is not None:
            voice(i * 2 * step_time, 1.7 * step_time, hertz(pitch(tune, degree)),
                  0.26, 0.35, tune["duty"])
    for s in range(total):
        start, chord = s * step_time, tune["chords"][s // (BEATS * STEPS)]
        tone = chord + (0, 2, 4, 7)[s % 4]
        voice(start, 0.8 * step_time, hertz(pitch(tune, tone)), 0.09, 0.12, 0.25)
        if s % 2 == 0:
            low = pitch(tune, chord) - (12 if s % 8 == 6 else 24)
            voice(start, 1.6 * step_time, hertz(low), 0.30, 0.6)
        if s % 8 == 0:
            drum(start, 0.30, 0.035, 40)
        elif s % 8 == 4:
            drum(start, 0.22, 0.045, 6)
        elif s % 2 == 0:
            drum(start, 0.07, 0.012, 1)
    scale = 0.8 * 32767 / max(abs(x) for x in out)
    data = array.array("h", (round(x * scale) for x in out))
    if sys.byteorder == "big":
        data.byteswap()
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(data.tobytes())
    return len(out) / RATE
