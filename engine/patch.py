"""Adds to a copy of pajupilli's ambient engine: room for a speaker (speech.mjs), notes for the lights of a film (../lights.py), its zooms, and the strikes of its pictures (../ticks.py).

  python3 patch.py FOLDER      with engine.cc and check.mjs. Every place must be there exactly once, else nothing is changed.
"""
import os, re, sys
folder = sys.argv[1]
def ed(name, pairs):
    path = os.path.join(folder, name); s = open(path).read()
    for a, b in pairs:
        if s.count(a) != 1: raise SystemExit(f"{name}: {s.count(a)} times instead of once: {a[:90]}")
        s = s.replace(a, b)
    return path, s
SPEAKER = '''// Room for a speaker (speech.mjs): where a voice will be, in quarter octaves from 50 Hz on, a row every 0.01 s, 0 (free) .. 1; at the end of
// each row the bursts of p, t, k. Players look here before they choose a note or a moment, and what sounds already gives way. Without a voice
// nothing here takes part, and no chance is drawn: the music is then the same as ever.
struct Speaker {
  static constexpr int kBands = 32, kRow = kBands + 1;
  static constexpr double kHop = 0.01, kLowest = 50;
  std::vector<float> table;
  int rows = 0;
  bool on() const { return rows > 0; }
  double at(double hz, double t) const {  // (between the bands)
    const int r = int(t / kHop + 0.5);
    if (t < 0 || r >= rows) return 0;
    const double x = 4 * std::log2(std::max(1.0, hz) / kLowest);
    if (x <= -1 || x >= kBands) return 0;
    const int b = int(std::floor(x));
    const float* y = &table[size_t(r) * kRow];
    const double u = x - b, lo = b >= 0 ? y[b] : 0, hi = b + 1 < kBands ? y[b + 1] : 0;
    return lo + u * (hi - lo);
  }
  double tone(double hz, double t) const { return std::max({at(hz, t), 0.7 * at(2 * hz, t), 0.45 * at(3 * hz, t)}); }  // (a note with its first overtones)
  double busy(double hz, double t, double secs) const {  // (for a note of that length: a 3-norm over the time, between the mean and the most)
    if (!on()) return 0;
    const int n = 1 + std::min(15, int(secs / 0.12));
    double sum = 0;
    for (int i = 0; i < n; ++i) { const double x = tone(hz, t + (i + 0.5) * secs / n); sum += x * x * x; }
    return std::cbrt(sum / n);
  }
  bool burst(double t) const { const int r = int(t / kHop + 0.5); return r >= 0 && r < rows && table[size_t(r) * kRow + kBands] > 0.5f; }
  // How much a note that begins now would be in the voice's way while it rings out (tau: s): the most, less and less as the note dies away.
  double clash(double hz, double t, double tau) const {
    if (!on()) return 0;
    double most = 0;
    for (double u = 0; u < 1.5 * tau; u += 0.05) most = std::max(most, tone(hz, t + u) * std::exp(-u / tau));
    return most;
  }
  // Players who know that somebody is about to speak do not begin what would be in the way: seldom from 0.25 on, never from 0.60 on
  // (chance: 0 .. 1). What they do play is played a little softer.
  bool refuse(double clash, double chance) const { const double x = std::clamp((clash - 0.25) / 0.35, 0.0, 1.0); return on() && chance < x * x * (3 - 2 * x); }
  static double softly(double clash) { return std::pow(10.0, -5 * clash / 20); }
  // What sounds already gives way by so many dB where the voice is, as slowly as a player's decrescendo; a leaky integrator, begun before the word.
  double yield(double& state, double want, double dB) const {
    if (!on()) return 1;
    state += (want - state) * kDt / 0.5;
    return std::pow(10.0, -dB * state / 20);
  }
  static constexpr double kAhead = 0.35;
};

'''
LIGHTS = '''  // The lights of a film (avara/lights.py): each a note, its instrument from the color; its pitch the note of the chord nearest to the
  // wish, rather one that the speaker leaves free. Rows of 8: time, instrument, Hz, side, loudness, brilliance, length (0: it rings out), rise of a grain (s; 0: a note).
  std::vector<float> lit;
  static constexpr double kLitGrain = 0.6;
  size_t litAt = 0;
  double litRef = 0;
  static double strength(const Tone& t) {  // (rms of its first 0.12 s: the instruments' tones are not equally loud)
    const int n = std::min(t.len, int(0.12 * t.fs));
    double e = 1e-9;
    for (int i = 0; i < n; ++i) e += double(t.x[size_t(i)]) * t.x[size_t(i)];
    return std::sqrt(e / std::max(1, n));
  }
  void litLoud() {
    int n = 0;
    for (const Tone& o : gTones) if (o.who == kMarimba || o.who == kVibraphone) litRef += strength(o), ++n;
    litRef = n ? litRef / n : 0.05;
  }
  // The levels of a picture (avara/levels.py), in the same rows, with -(number of the run) as the last: the chord that sounds when a run begins, moved by
  // so many semitones (1/12 octave, whatever the scale). The length is then the number of the note in the chord. The harmony stays until the run is over.
  struct Rung { int id = 0, classes = 0; double until = -1, chord[3] = {}, shift = 0, gain = 1; int from = 0; } rung;  // (from: the note of the chord where a journey sets out)
  bool stepping() const { return plan.at < rung.until; }
  double rungHz(int note) const { return 220 * std::exp2(rung.chord[note % rung.classes] + note / rung.classes + rung.shift / 12); }
  void rungBegin(size_t at) {
    rung.id = int(-lit[at + 7]), rung.shift = 0;
    for (size_t i = at; i < lit.size(); i += 8) if (int(-lit[i + 7]) == rung.id) rung.until = lit[i] + 1.0;
    double have[3] = {};
    rung.classes = chordNow(have, 3);
    for (double o : {0.0, 0.58496, 0.32193}) {  // (too few that sound: the just triad fills it)
      bool near = false;
      for (int i = 0; i < rung.classes; ++i) near = near || cyclic(have[0] + o - have[i]) < 0.12;
      if (!near && rung.classes < 3) have[rung.classes++] = have[0] + o;
    }
    for (int i = 0; i < rung.classes; ++i) rung.chord[i] = have[0] + (have[i] - have[0] - std::floor(have[i] - have[0]));  // (over the root, from low to high)
    std::sort(rung.chord, rung.chord + rung.classes);
    rung.from = 0;
    if (lit[at + 6] >= 600) {  // (avara/journey.py: it sets out from the note of the chord from which its end, too, belongs to the chord as well as it can)
      double least = 1e9;
      for (int i = 0; i < rung.classes; ++i) {
        double cost = 0.01 * i;
        for (size_t k = at; k < lit.size(); k += 8) if (int(-lit[k + 7]) == rung.id && lit[k] > rung.until - 1.01) {
          double near = 1;
          for (int j = 0; j < rung.classes; ++j) near = std::min(near, cyclic(rung.chord[i] + lit[k + 2] / 12 - rung.chord[j]));
          cost += near;
        }
        if (cost < least) least = cost, rung.from = i;
      }
    }
  }
  void rungNote(const float* e) {
    const bool wedge = e[6] >= 100;  // (avara/width.py, swap.py and journey.py: a voice so many semitones from the chord's root between 392 and 784 Hz, or with 200 and more an octave lower, 300 and more half an octave, 400 and more from 350 Hz; the chord itself stays, and the lights with it)
    if (!wedge) rung.shift = e[2];
    const int place = int(e[6]) / 100 % 5;  // (500 more: from rung.from)
    double hz = rungHz(wedge ? e[6] >= 600 ? rung.from : 0 : std::clamp(int(e[6]), 0, 11));
    if (wedge) hz *= std::exp2(std::ceil(std::log2((place == 4 ? 350 : place == 3 ? 277 : place == 2 ? 196 : 392) / hz)) + e[2] / 12);
    const double lasts = wedge ? std::fmod(double(e[6]), 100.0) : 0;  // (s; 0: it rings out)
    double away = 9;
    const Tone* t = toneFor(std::clamp(int(e[1]), 0, int(kPlayers) - 1), hz, false, &away);
    if (wedge && int(e[1]) == kFluteTone && away > 0.5) t = toneFor(kPiccolo, hz, false, &away);  // (the flutes' family goes on)
    if (!t || away > 0.5) t = toneFor(hz < 300 ? kHarp : kCelesta, hz, false, &away);
    if (!t || away > 0.8) return;
    if (litRef <= 0) litLoud();
    for (Strike& q : strikes) {
      if (q.tone) continue;
      q = Strike(), q.tone = t, q.ratio = hz / t->hz * (t->fs / kFs), q.own = float(kStrikeGain), q.shade = e[5], q.dull = 1;
      if (lasts > 0.05) q.left = int(lasts * kFs), q.come = float(1 - std::exp(-1 / (0.006 * kFs))), q.env = 0, q.hz = hz;
      const double even = std::clamp(litRef / (strength(*t) + 0.1 * litRef), 0.2, 4.0), side = 0.9 * (2 * e[3] - 1);
      const double lean = 0.8 * e[4] * even * std::min(1.0, std::pow(700 / hz, 0.35)) * std::pow(10.0, -9 * speaker.busy(hz, plan.at, 0.3) / 20);
      q.l = float(lean * std::sqrt(0.5 * (1 - side))), q.r = float(lean * std::sqrt(0.5 * (1 + side)));
      break;
    }
  }
  bool lights() const { return litAt < lit.size() && lit[litAt] < plan.at + 3; }  // (then the players' own figures rest)
  void shineNotes() {
    for (; litAt < lit.size() && lit[litAt] <= plan.at; litAt += 8) {
      if (speaker.burst(plan.at) && lit[litAt + 7] <= 0) return;  // (after the consonant: at most 0.09 s late)
      const float* e = &lit[litAt];
      if (e[7] < 0) {
        if (int(-e[7]) != rung.id) rungBegin(litAt);
        if (plan.at - e[0] <= 0.25) rungNote(e);
        continue;
      }
      const int who = std::clamp(int(e[1]), 0, int(kPlayers) - 1);
      if (plan.at - e[0] > 0.25 || !gPlays[who]) continue;
      const bool exact = e[2] < 0;  // (a moving light: this very step of the scale)
      const double wish = std::fabs(e[2]);
      double hz = wish, least = 1e9;
      auto offer = [&](double f) { const double c = std::fabs(std::log2(f / wish)) + 0.8 * speaker.clash(f, plan.at, 1.0); if (c < least) least = c, hz = f; };
      if (!exact && stepping()) { for (int i = 0; i < rung.classes; ++i) for (int o = -2; o <= 3; ++o) offer(rungHz(i) * std::exp2(o)); }  // (the lights go with it)
      else if (!exact && progression().n) { const int near = int(std::lround(stepsNow * std::log2(wish / anchor))), far = int(std::ceil(0.75 * stepsNow)); for (int d = -far; d <= far; ++d) if (toneOf(near + d)) offer(hertz(near + d)); }
      if (least > 1e8) hz = onScale(wish);
      double away = 9;
      const Tone* t = toneFor(who, hz, e[5] + lightsShift() > 0.5, &away);
      if (!t || away > 0.6) continue;
      if (e[6] <= 0 && e[4] < 1.2 && !exact && speaker.refuse(speaker.clash(hz, plan.at, 1.0), dust.unit())) continue;  // (not the strikes that a flash shows)
      if (litRef <= 0) litLoud();
      if (e[7] > 0) {  // (a light that fades in: no stroke, but a window like a Gabor function's, over a held tone and some sines)
        const double side = 0.9 * (2 * e[3] - 1), lean = kLitGrain * e[4] * std::min(1.0, std::pow(700 / hz, 0.35)) * speaker.softly(speaker.clash(hz, plan.at, 1.0));
        const int sines = 1 + int(3 * std::clamp(e[5] + lightsShift(), 0.0, 1.0));
        for (int k = 0; k <= sines; ++k) {
          Grain* g = nullptr;
          for (Grain& q : grains) if (!q.on) { g = &q; break; }
          if (!g) break;
          *g = Grain();
          double much;
          if (k == 0) {
            const double ratio = hz / t->hz * (t->fs / kFs);
            g->shape(std::max(12.0, std::min(kFs * e[7] / kReach, (t->len - 40) / ratio / (kReach * (1 + kFall)) - 1)));
            g->x = t->x.data(), g->ratio = ratio, g->at = 0.8 * std::max(0.0, t->len - 4 - g->len * ratio);
            double power = 1e-9;  // (of the piece that is heard, not of the tone's beginning)
            const int from = int(g->at + 0.6 * g->top * ratio), many = std::min(t->len - from, int(0.1 * t->fs));
            for (int i = 0; i < many; ++i) power += double(t->x[size_t(from + i)]) * t->x[size_t(from + i)];
            much = std::clamp(litRef / (std::sqrt(power / std::max(1, many)) + 0.1 * litRef), 0.1, 6.0);
          } else {
            const double f = std::min(9000.0, hz * std::exp2(partialOctaves(k, stepsNow, P(kSpectral), hz, deep))), turn = 2 * M_PI * f / kFs;
            g->shape(std::max(12.0, kFs * e[7] / kReach * std::pow(double(k), -0.4)));
            g->c = std::cos(turn), g->s = std::sin(turn), g->re = 0, g->im = 1;
            much = 1.4142 * litRef * std::pow(double(k), -1.2);
          }
          g->own = 1, g->l = float(lean * much * std::sqrt(0.5 * (1 - side))), g->r = float(lean * much * std::sqrt(0.5 * (1 + side))), g->on = true;
        }
        struckNow |= 1LL << who;
        continue;
      }
      for (Strike& q : strikes) {
        if (q.tone) continue;
        q = Strike(), q.tone = t, q.ratio = hz / t->hz * (t->fs / kFs), q.own = float(kStrikeGain);
        q.shade = e[5], q.dull = 1;
        if (e[6] > 0) q.left = int(e[6] * kFs), q.come = float(1 - std::exp(-1 / (0.006 * kFs))), q.env = 0, q.hz = hz;
        const double even = std::clamp(litRef / (strength(*t) + 0.1 * litRef), 0.2, 4.0), side = 0.9 * (2 * e[3] - 1);
        const double lean = 0.8 * e[4] * even * std::min(1.0, std::pow(700 / hz, 0.35)) * (e[6] > 0 ? 1 : speaker.softly(speaker.clash(hz, plan.at, 1.0)));
        q.l = float(lean * std::sqrt(0.5 * (1 - side))), q.r = float(lean * std::sqrt(0.5 * (1 + side)));
        struckNow |= 1LL << who;
        break;
      }
    }
  }
'''
ZOOMS = '''  // The zooms of a film's camera (avara/zooms.py), a row of 8 each 0.01 s: which zoom (0: none), its place in octaves (-1 .. 1), the
  // glide's level, who steps (-1: nobody), its level, the gain of the pads, soloists and strings, their darkness (-1 .. 1), more brilliance for the lights.
  struct Zoom {
    static constexpr int kRow = 8, kClasses = 5, kChord = 3, kCopies = 7;  // (copies: a window of 5 octaves, and one more at either side for the way)
    static constexpr double kLow = 55, kOctaves = 5;
    struct Line { const Tone* tone = nullptr; double at = 0, x = 0, gain = 0, go = 0, even = 1, give = 0; } lines[kClasses][kCopies];
    std::vector<float> table;
    int rows = 0, id = 0, classes = 0, done = -1;
    double steps = 0, dark = 0, lp[4] = {}, gain = 1, top[2] = {}, turn[kClasses] = {};  // (turn: how far, in octaves, each note of the chord goes beside the way of all)
  } zoom;
  const float* zoomRow() const { const int r = int(plan.at / 0.01); return r >= 0 && r < zoom.rows ? &zoom.table[size_t(r) * Zoom::kRow] : nullptr; }
  bool zooming() const { const float* r = zoomRow(); return r && r[0] > 0 && std::fabs(r[1]) < 0.995; }
  double lightsShift() const { const float* r = zoomRow(); return r ? r[7] : 0; }
  void zoomOthers(float* dry, float* wet, int n) {  // (what has been played so far in this block: pads, soloists, strings)
    const float* r = zoomRow();
    rung.gain += ((stepping() ? 0.56 : 1.0) - rung.gain) * kDt / 0.4;  // (-5 dB: they stay in the chord that the levels only come to in the end)
    if (!r) return;
    const double was = zoom.gain, wasDark = zoom.dark;
    zoom.gain += (r[5] * rung.gain - zoom.gain) * kDt / 0.05, zoom.dark += (r[6] - zoom.dark) * kDt / 0.05;
    if (std::fabs(zoom.gain - 1) + std::fabs(was - 1) + std::fabs(zoom.dark) + std::fabs(wasDark) < 1e-4) return;
    auto change = [&](float* y, float& low) {  // (darker: less of what is above about 700 Hz; brighter: a little more)
      for (int s = 0; s < n; ++s) {
        const float u = float(s) / float(n), d = float(wasDark) + float(zoom.dark - wasDark) * u, g = float(was) + float(zoom.gain - was) * u;
        low += 0.088f * (y[s] - low);
        y[s] = g * (low + (d > 0 ? 1 - 0.85f * d : 1 - 0.5f * d) * (y[s] - low));
      }
    };
    change(dry, zoomLow[0]), change(dry + kBlock, zoomLow[1]), change(wet, zoomLow[2]), change(wet + kBlock, zoomLow[3]);
    if (screen) for (int i = 0; i < Screen::kSources; ++i) change(screen->in[i], zoomLow[4 + i]);
  }
  float zoomLow[4 + Screen::kSources] = {};
  static double window(double x) { return x <= 0 || x >= Zoom::kOctaves ? 0 : std::pow(std::sin(M_PI * x / Zoom::kOctaves), 2) * std::exp2(-0.2 * (x - 0.5 * Zoom::kOctaves)); }  // (amplitude; it stands still)
  int chordNow(double* have, int most) {  // the chord as it sounds now, the root first: octaves over kLow, 0 .. 1
    Note all[kVoices + 1];
    const int m = sounding(all);
    int n = 0;
    auto add = [&](double hz) {
      const double c = std::log2(hz / Zoom::kLow) - std::floor(std::log2(hz / Zoom::kLow));
      for (int i = 0; i < n; ++i) if (cyclic(c - have[i]) < 0.07) return;
      if (n < most) have[n++] = c;
    };
    if (ground() > 0) add(ground());
    for (int i = 0; i < m; ++i) if (!progression().n || toneOf(int(std::lround(stepsNow * std::log2(all[i].hz / anchor))))) add(all[i].hz);
    return n;
  }
  void zoomBegin(int id) {  // (each note of the chord in its octaves)
    double have[Zoom::kClasses] = {};
    zoom.id = id, zoom.done = -1, zoom.classes = chordNow(have, Zoom::kChord);
    // Where it lands. In: near, simple, consonant: each note goes to the nearest one of the just triad over the root. Out: far, with more to see:
    // two more lines come out of those there are, and they spread to the 9th, the 11th, the 7th.
    const bool out = zoomWay(id) > 0;
    const int first = zoom.classes;
    if (out) for (int i = 0; i < 2 && first > 0; ++i) have[zoom.classes++] = have[(first - 1 - i + first) % first];
    static constexpr double kNear[] = {0, 0.32193, 0.58496}, kFar[] = {0, 0.58496, 0.16993, 0.45943, 0.90689};  // (1, 5/4, 3/2; 1, 3/2, 9/8, 11/8, 15/8)
    bool taken[5] = {};
    for (int i = 0; i < zoom.classes; ++i) {
      double least = 9;
      int which = 0;
      for (int j = 0; j < (out ? 5 : 3); ++j) {
        if (taken[j]) continue;
        const double o = have[0] + (out ? kFar[j] : kNear[j]) - have[i], d = o - std::round(o);
        if (std::fabs(d) < std::fabs(least)) least = d, which = j;
      }
      zoom.turn[i] = least, taken[which] = true;
    }
    if (litRef <= 0) litLoud();
    for (int i = 0; i < Zoom::kClasses; ++i) for (int k = 0; k < Zoom::kCopies; ++k) {
      Zoom::Line& l = zoom.lines[i][k];
      l = Zoom::Line(), l.x = (i < zoom.classes ? have[i] : 0) + k - 1;
      double away = 9;
      const double mid = Zoom::kLow * std::exp2(l.x + 0.5 * (zoomRow()[1] < 0 || zoomWay(id) < 0 ? -1 : 1));
      if (i < zoom.classes && mid > 45 && mid < 2500) l.tone = toneFor(kStrings, mid, false, &away);
      if (l.tone) l.even = litRef / (strength(*l.tone) + 0.1 * litRef), l.at = 0.37 * ((i * 5 + k * 3) % 7) / 7 * l.tone->len;
    }
  }
  double zoomWay(int id) const { for (int r = zoom.rows - 1; r >= 0; --r) if (int(zoom.table[size_t(r) * Zoom::kRow]) == id) return zoom.table[size_t(r) * Zoom::kRow + 1]; return 0; }
  void zooms(float* dry, float* wet, int n) {
    const float* r = zoomRow();
    if (!r || !playing || solo) return;
    if (r[0] > 0 && int(r[0]) != zoom.id) zoomBegin(int(r[0]));
    if (r[0] <= 0 || !zoom.classes) return;
    if (r[2] > 0 || zoom.top[0] > 1e-5) {
      alignas(64) float sum[2 * kBlock] = {};
      const double level = 0.50 * r[2] / std::sqrt(double(std::min(zoom.classes, int(Zoom::kChord)))), part = std::fabs(r[1]);
      zoom.top[0] = r[2];
      for (int i = 0; i < zoom.classes; ++i) for (int k = 0; k < Zoom::kCopies; ++k) {
        Zoom::Line& l = zoom.lines[i][k];
        if (!l.tone) continue;
        const double x = l.x + r[1] + zoom.turn[i] * part, hz = Zoom::kLow * std::exp2(x), go = hz / l.tone->hz * (l.tone->fs / kFs), was = l.gain, from = l.go > 0 ? l.go : go;
        l.gain = level * window(x) * (i < Zoom::kChord || r[1] <= 0 ? 1 : 0.8 * smooth(part / 0.6)) * l.even * speaker.yield(l.give, speaker.on() ? speaker.tone(hz, plan.at + Speaker::kAhead) : 0, 12), l.go = go;
        if (was < 1e-6 && l.gain < 1e-6) continue;
        const double end = l.tone->len - 1, back = l.tone->len - l.tone->head;
        const float a = float(std::sqrt(0.5 * (1 - 0.35 * (i % 3 - 1 + 0.5 * (i / 3))))), b = float(std::sqrt(0.5 * (1 + 0.35 * (i % 3 - 1 + 0.5 * (i / 3)))));
        for (int s = 0; s < n; ++s) {
          const int j = int(l.at);
          const float y = float(was + (l.gain - was) * s / n) * between(&l.tone->x[size_t(j)], float(l.at - j));
          sum[s] += a * y, sum[kBlock + s] += b * y;
          if ((l.at += from + (go - from) * s / n) >= end) l.at -= back;
        }
      }
      const double shade = r[1] > 0 ? 2.2 - 1.3 * r[1] : 1.2 - 1.3 * r[1];  // (up: darker on the way; down: more brilliant)
      const float open = float(1 - std::exp(-2 * M_PI * 700 * std::exp2(shade) / kFs));
      for (int c = 0; c < 2; ++c) for (int s = 0; s < n; ++s) {
        zoom.lp[c] += open * (sum[c * kBlock + s] - zoom.lp[c]);
        dry[c * kBlock + s] += 0.55f * float(zoom.lp[c]), wet[c * kBlock + s] += 0.55f * float(zoom.lp[c]);
      }
    }
    const int step = std::min(12, int(12.4 * std::fabs(r[1])));
    if (r[3] >= 0 && r[4] > 0 && step > zoom.done && !speaker.burst(plan.at)) {
      zoom.done = step;
      const double way = r[1] < 0 || zoomWay(zoom.id) < 0 ? -1 : 1, x0 = std::log2(std::max(1.0, ground()) / Zoom::kLow);
      // (the last step is a chord: in, the just triad; out, with the 9th and the 7th)
      for (int k = -1; k <= int(Zoom::kOctaves); ++k) for (int more = 0; more < (step == 12 ? 3 : 1); ++more) {
        const double x = x0 - std::floor(x0) + k + way * step / 12.0 + (more == 0 ? 0 : way < 0 ? (more == 1 ? 0.32193 : 0.58496) : (more == 1 ? 0.16993 : 0.90689)), w = window(x), hz = Zoom::kLow * std::exp2(x);
        if (w < 0.05) continue;
        double away = 9;
        const Tone* t = toneFor(int(r[3]), hz, false, &away);
        if (!t || away > 0.5) t = toneFor(hz < 300 ? kHarp : kCelesta, hz, false, &away);
        if (!t || away > 0.8) continue;
        for (Strike& q : strikes) {
          if (q.tone) continue;
          q = Strike(), q.tone = t, q.ratio = hz / t->hz * (t->fs / kFs), q.own = float(kStrikeGain), q.shade = std::clamp(0.55 - 0.3 * way * step / 12.0 + (way < 0 ? -0.15 : 0.0), 0.05, 1.0), q.dull = 1;
          if (litRef <= 0) litLoud();
          const double even = std::clamp(litRef / (strength(*t) + 0.1 * litRef), 0.2, 4.0), side = 0.5 * std::sin(2.1 * x);
          const double lean = 0.75 * r[4] * w * even * (step % 12 ? 1 : 1.2) * std::pow(10.0, -9 * speaker.busy(hz, plan.at, 0.3) / 20);
          q.l = float(lean * std::sqrt(0.5 * (1 - side))), q.r = float(lean * std::sqrt(0.5 * (1 + side)));
          break;
        }
      }
    }
  }
'''
STRIKES = '''  // The strikes of a film's pictures (avara/ticks.py, strikes.mjs): pajupilli's percussion as it was recorded, each at its very sample. Rows of 6: time,
  // where its take begins and how long it is, Hz (0: without a pitch), loudness, side. One with a pitch goes to the note of the chord nearest to it.
  std::vector<int16_t> takes;
  std::vector<double> percRows;
  size_t percAt = 0;
  struct Struck { const int16_t* x = nullptr; int len = 0, wait = 0; double at = 0, ratio = 1; float l = 0, r = 0; } percHits[48];
  static constexpr double kTune = 0.13;  // (octaves: a bell may be made for this chord, but it stays that bell)
  double intoChord(double hz) {
    if (hz <= 0 || !progression().n) return 1;
    const int near = int(std::lround(stepsNow * std::log2(hz / anchor))), far = int(std::ceil(kTune * stepsNow));
    double least = kTune, best = 1;
    for (int d = -far; d <= far; ++d) if (toneOf(near + d)) { const double o = std::log2(hertz(near + d) / hz); if (std::fabs(o) < least) least = std::fabs(o), best = std::exp2(o); }
    return best;
  }
  void percussion(float* dry, float* wet, int n) {
    if (percRows.empty() || !playing || solo) return;
    if (litRef <= 0) litLoud();
    for (; percAt < percRows.size() && percRows[percAt] < plan.at - kDt + n / kFs; percAt += 6) {
      const double* e = &percRows[percAt];
      if (plan.at - kDt - e[0] > 0.02) continue;  // (this block began at plan.at - kDt)
      const double from = e[1], len = e[2];
      if (from < 0 || len < 4 || from + len > double(takes.size())) continue;
      for (Struck& h : percHits) {
        if (h.x) continue;
        const double hz = e[3] > 0 ? e[3] : 900, side = 0.8 * (2 * e[5] - 1), lean = 0.8 * litRef * e[4] * std::pow(10.0, -8 * speaker.busy(hz, plan.at, 0.25) / 20) / 32768;
        h = Struck(), h.x = &takes[size_t(from)], h.len = int(len) - 1, h.ratio = intoChord(e[3]), h.wait = std::clamp(int(std::lround((e[0] - plan.at + kDt) * kFs)), 0, n - 1);
        h.l = float(lean * std::sqrt(0.5 * (1 - side))), h.r = float(lean * std::sqrt(0.5 * (1 + side)));
        break;
      }
    }
    for (Struck& h : percHits) {
      if (!h.x) continue;
      for (int s = h.wait; s < n; ++s) {
        const int k = int(h.at);
        if (k >= h.len) { h.x = nullptr; break; }
        const float f = float(h.at - k), y = h.x[k] + f * (h.x[k + 1] - h.x[k]);
        dry[s] += h.l * y, dry[kBlock + s] += h.r * y, wet[s] += 0.5f * h.l * y, wet[kBlock + s] += 0.5f * h.r * y;
        h.at += h.ratio;
      }
      h.wait = 0;
    }
  }
'''
engine = [
("int node = -1; float direct = 0, own = 0; };", "int node = -1; float direct = 0, own = 0, dull = 0, env = 1, come = 0; int left = 0; double hz = 0, give = 0, shade = 0; };"),
("  Strike strikes[96];\n", "  Strike strikes[96];\n" + LIGHTS + ZOOMS + STRIKES),
("        if ((m.wait -= kDt) > 0) continue;\n        if (featureLeft < 0) {", "        if ((m.wait -= kDt) > 0) continue;\n        if (lights()) { m.wait = 0.5; continue; }\n        if (featureLeft < 0) {"),
("    drums(amount, slow), quicken(),", "    if (playing && !solo && !landed()) shineNotes();\n    drums(amount, slow), quicken(),"),
("      const double end = q.tone->len - 1;\n      for (int s = 0; s < n; ++s) {\n        const int k = int(q.at);\n        q.lp", "      const double end = q.tone->len - 1;\n      if (q.dull > 0) q.dull = float(1 - std::exp(-2 * M_PI * std::min(18000.0, 1100 * std::exp2(4.2 * std::clamp(q.shade + lightsShift(), 0.0, 1.0))) / kFs));  // (1100 .. 18000 Hz: warm .. hard)\n      const float room1 = q.come > 0 ? float(speaker.yield(q.give, speaker.on() ? speaker.tone(q.hz, plan.at + Speaker::kAhead) : 0, 6)) : 1;  // (a held note gives way like the others)\n      for (int s = 0; s < n; ++s) {\n        const int k = int(q.at);\n        q.lp"),
("        if ((q.at += q.ratio) >= end ||", "        if (q.come > 0 && q.tone->head > 0 && q.at + q.ratio >= end) q.at -= q.tone->len - q.tone->head;  // (held longer than the tone: its loop)\n        if ((q.at += q.ratio) >= end ||"),
("        q.lp += (q.soft > 1 ? 1 : soft) *", "        q.lp += (q.dull > 0 ? q.dull : q.soft > 1 ? 1 : soft) *"),
("        const float y = (q.soft > 1 ? kStrikeGain : q.own > 0 ? q.own : level) * q.lp;\n", "        float y = (q.soft > 1 ? kStrikeGain : q.own > 0 ? q.own : level) * q.lp;\n        if (q.come > 0) {  // (staccato: a sustained tone that is let go)\n          q.env += (q.left-- > 0 ? q.come * (1 - q.env) : -q.env * float(1 / (0.035 * kFs))), y *= q.env * room1;\n          if (q.left < 0 && q.env < 1e-3f) { q.tone = nullptr; break; }\n        }\n"),
("struct Engine {\n", SPEAKER + "struct Engine {\n  Speaker speaker;\n  double giveBass = 0, giveFlute = 0, giveCello = 0, givePart[4] = {};\n"),
("  Desk desks[2];  // (the orchestra's: two of its players on this note)\n", "  Desk desks[2];  // (the orchestra's: two of its players on this note)\n  double give = 0, giveOf[kPartials] = {};  // (how far it has given way to a speaker: the whole note, and each partial)\n"),
# the search of the soloist, the flute and the pads
("lo = kLo[w], hi = kHi[w], mid =", "lo = kLo[w], hi = kHi[w] * (speaker.on() && w != 0 && w != 4 ? 2 : 1), mid ="),
("      s.hz[s.n] = hz, s.step[s.n] = a + t,", "      if (speaker.on()) fit -= (kind == kPad ? 3.0 : 7.0) * speaker.busy(hz, plan.at, kind == kPad ? 8 : 4);  // (out of the speaker's way)\n      s.hz[s.n] = hz, s.step[s.n] = a + t,"),
# the strings' four parts
("        c += (leap > 0.9 ? 0.4 : 0) + 0.06 * rosin.unit();\n", "        c += (leap > 0.9 ? 0.4 : 0) + 0.06 * rosin.unit() + 1.5 * speaker.busy(hz, plan.at, 3);\n"),
# the pads: the old one goes, the new one waits for a better place
("      if (s.leaves >= 0) pads[s.leaves].held = false;\n      sound(got, slow);", "      if (s.leaves >= 0) pads[s.leaves].held = false;\n      if (!speaker.on() || landed() || !speaker.refuse(speaker.busy(got.hz, plan.at, 5), dice.unit())) sound(got, slow);"),
# the players of the lines: no new note where the voice will be, the old one ends as they end
("      const Tone* kin = flute.relative", "      if (speaker.on() && !landed() && speaker.busy(got.hz, plan.at, 2.5) > 0.55) { flute.end(), flute.rest = 0.6; return; }\n      const Tone* kin = flute.relative"),
("      const double z = alone();\n      const int who = playsGround = nextSolo();", "      if (speaker.on() && !landed() && speaker.busy(got.hz, plan.at, 2.5) > 0.65) { bass.end(), bass.rest = 0.6, bassTurn = false; return; }\n      const double z = alone();\n      const int who = playsGround = nextSolo();"),
# the cello beside the contrabass
("hi = int(std::floor(stepsNow * std::log2(430 / anchor)));", "hi = int(std::floor(stepsNow * std::log2((speaker.on() ? 620 : 430) / anchor)));"),
("                         - 0.22 * std::log(-std::log(std::clamp(bowing.unit(), 1e-9, 1 - 1e-9)));", "                         - 0.22 * std::log(-std::log(std::clamp(bowing.unit(), 1e-9, 1 - 1e-9))) - 4.0 * speaker.busy(c.hz, plan.at, 3.5);"),
("    double away;\n    const Tone* t = most > -1e8 ? toneFor(kCello,", "    if (most > -1e8 && speaker.busy(pick.hz, plan.at, 2) > 0.55) { cello.end(), cello.rest = 0.6; return; }  // (no place free: it waits)\n    double away;\n    const Tone* t = most > -1e8 ? toneFor(kCello,"),
# the grains: not on a burst, and where the voice is not
("nextGrain = std::max(0.0, -std::log(1 - 0.999 * dust.unit()) * size / over);\n      spawn(size, scatter);", "if (speaker.burst(plan.at)) nextGrain = 0.01;  // (after the consonant)\n      else nextGrain = std::max(0.0, -std::log(1 - 0.999 * dust.unit()) * size / over), spawn(size, scatter);"),
("    lastGrain = hz;\n    const double side = std::clamp((0.35", '''    double free = 1;
    if (speaker.on()) {  // (the nearest note of the chord, or octave, with room for it)
      const double secs = std::max(0.04, 0.7 * size), was = hz;
      double least = 1e9;
      auto offer = [&](double f) { const double b = speaker.busy(f, plan.at, secs), c = 3 * b + 0.45 * std::fabs(std::log2(f / was)); if (f > 60 && f < 5000 && c < least) least = c, hz = f, free = b; };
      if (progression().n) { const int near = int(std::lround(stepsNow * std::log2(was / anchor))), far = int(std::ceil(2 * stepsNow)); for (int d = -far; d <= far; ++d) if (toneOf(near + d)) offer(hertz(near + d)); }
      else for (int o = -2; o <= 2; ++o) offer(o ? onScale(was * std::exp2(o)) : was);
      if (least > 1e8) hz = was, free = 0;
      free = std::max(free, speaker.clash(hz, plan.at, std::max(0.4, secs)));
      if (speaker.refuse(free, dust.unit())) return;
      free = speaker.softly(free);
    }
    lastGrain = hz;
    const double side = std::clamp((0.35'''),
("(0.6 + 0.4 * dust.unit()), rise = kFs * size", "(0.6 + 0.4 * dust.unit()) * free, rise = kFs * size"),
("lean *= 0.1414 * std::pow(double(k), -0.35), place();", "lean *= 0.1414 * std::pow(double(k), -0.35) * (k > 1 && speaker.on() ? std::pow(10.0, -14 * speaker.at(f, plan.at) / 20) : 1), place();"),
# what is struck and plucked: a figure waits for the consonant, a rhythm leaves the stroke out
("        m.force += -0.35 * m.force + 0.6 * dust.sym();  // (its loudness wanders)", "        if (speaker.burst(plan.at)) { m.wait = 0.01; continue; }\n        m.force += -0.35 * m.force + 0.6 * dust.sym();  // (its loudness wanders)"),
("  void hit(Mallets& m) {\n", "  void hit(Mallets& m) {\n    if (speaker.burst(plan.at)) return;\n"),
("      lean *= std::min(1.0, std::pow(700 / hz, 0.35));\n    }\n", "      lean *= std::min(1.0, std::pow(700 / hz, 0.35));\n      if (speaker.on()) {\n        const double c = speaker.clash(hz, plan.at, 0.9);\n        if (speaker.refuse(c, dust.unit())) { q->tone = nullptr; return; }  // (the figure goes on, without this note)\n        lean *= speaker.softly(c);\n      }\n    }\n"),
("      else if ((roll.wait -= kDt) <= 0) {", "      else if ((roll.wait -= kDt) <= 0 && !speaker.burst(plan.at)) {"),
("    if ((c.wait -= kDt) > 0) return;\n    c.sharp", "    if ((c.wait -= kDt) > 0 || speaker.burst(plan.at)) return;\n    c.sharp"),
("wanted = share * share * 2 * whole / pace;", "wanted = share * share * 2 * whole / pace * (speaker.on() ? speaker.refuse(speaker.clash(hz, plan.at, 0.9), stairs.unit()) ? 1e-6 : std::pow(speaker.softly(speaker.clash(hz, plan.at, 0.9)), 2) : 1);"),
("    if (may && !flourish && (c.wait -= kDt) < 0) {", "    if (may && !flourish && (c.wait -= kDt) < 0 && !speaker.burst(plan.at)) {"),
# what sounds already gives way
("    const bool kept = p.id == padKept;\n    float mono", "    const bool kept = p.id == padKept;\n    const double room1 = speaker.yield(p.give, speaker.on() ? speaker.tone(f0, plan.at + Speaker::kAhead) : 0, 5);\n    float mono"),
("      const double level = base * own[k] * eo * top * std::exp(", "      const double level = base * own[k] * eo * top * speaker.yield(p.giveOf[k], speaker.on() ? speaker.at(hz, plan.at + Speaker::kAhead) : 0, 7) * std::exp("),
("const float gain1 = float(kDeskGain * base * std::sqrt(bows)", "const float gain1 = float(kDeskGain * base * room1 * std::sqrt(bows)"),
("std::sqrt(smooth(P(kElectric)) * wireShare()) * w.even;", "std::sqrt(smooth(P(kElectric)) * wireShare()) * w.even * (speaker.on() ? std::pow(10.0, -9 * p.give / 20) : 1);"),
("      const float g = (quietly & 4 ? 0 : float(kSectionGain * melodyLevel)) * kPart[i],", "      const float g = (quietly & 4 ? 0 : float(kSectionGain * melodyLevel)) * kPart[i] * float(speaker.yield(givePart[i], speaker.on() ? speaker.tone(desk[i].note.hz, plan.at + Speaker::kAhead) : 0, 6)),"),
("      for (int s = 0; s < n; ++s) { const float x = kFluteGain * one[s]; dry[s] += 0.85f", "      const float yes = kFluteGain * float(speaker.yield(giveFlute, speaker.on() ? speaker.tone(flute.note.hz, plan.at + Speaker::kAhead) : 0, 6));\n      for (int s = 0; s < n; ++s) { const float x = yes * one[s]; dry[s] += 0.85f"),
("      for (int s = 0; s < n; ++s) { const float x = one[s]; dry[s] += 0.62f", "      const float yes = float(speaker.yield(giveBass, speaker.on() ? speaker.tone(bass.note.hz, plan.at + Speaker::kAhead) : 0, 6));\n      for (int s = 0; s < n; ++s) { const float x = yes * one[s]; dry[s] += 0.62f"),
("      const float g = float(kCelloGain * (1 - 0.6 * wired()));", "      const float g = float(kCelloGain * (1 - 0.6 * wired()) * speaker.yield(giveCello, speaker.on() ? speaker.tone(cello.note.hz, plan.at + Speaker::kAhead) : 0, 6));"),
("(chordLeft -= kDt) < 0) nextChord();", "(chordLeft -= kDt) < 0 && !zooming() && !stepping()) nextChord();"),
("    section(dry, wet, n), synths(dry, wet, n), cloud(dry, wet, n);\n    strike(dry, wet, n);", "    section(dry, wet, n), synths(dry, wet, n), zoomOthers(dry, wet, n), cloud(dry, wet, n);\n    zooms(dry, wet, n), strike(dry, wet, n), percussion(dry, wet, n);"),
("API float* am_plan()", "API float* am_zooms(int rows) { Engine& e = *gE; e.zoom.rows = std::clamp(rows, 0, 1100000), e.zoom.id = 0, e.zoom.table.assign(size_t(e.zoom.rows) * Engine::Zoom::kRow, 0.0f); return e.zoom.table.data(); }  // (the camera's zooms)\nAPI int16_t* am_takes(int n) { gE->takes.assign(size_t(std::clamp(n, 0, 40000000)), 0); return gE->takes.data(); }  // (the percussion, recorded)\nAPI double* am_strikes(int n) { gE->percAt = 0, gE->percRows.assign(size_t(std::clamp(n, 0, 100000)) * 6, 0.0); return gE->percRows.data(); }  // (its strikes, in the order of time)\nAPI float* am_speech(int rows) { gE->speaker.rows = std::clamp(rows, 0, 1100000), gE->speaker.table.assign(size_t(gE->speaker.rows) * Speaker::kRow, 0.0f); return gE->speaker.table.data(); }  // (room for a speaker: rows of 33, speech.mjs; 0: none)\nAPI float* am_lights(int n) { gE->litAt = 0, gE->rung = Engine::Rung(), gE->lit.assign(size_t(std::clamp(n, 0, 100000)) * 8, 0.0f); return gE->lit.data(); }  // (notes for the lights of a film, in the order of time)\nAPI float* am_plan()"),
]
check = [
('import { readGuide, guideTables, guideLine, giveGuide } from "./guide.mjs";', 'import { readGuide, guideTables, guideLine, giveGuide } from "./guide.mjs";\nimport { readWav, listen, giveSpeech, giveLights, giveZooms } from "./speech.mjs";\nimport { giveStrikes } from "./strikes.mjs";'),
("-guide=FILE lets the guidance (GUIDANCE.md) in it lead, to its end.", "-guide=FILE lets the guidance (GUIDANCE.md) in it lead, to its end;\n// -speech=FILE.wav makes room for the voice in it (speech.mjs); -lights=FILE plays the lights of a film (avara/lights.py), -strikes=FILE its percussion (avara/ticks.py)."),
("if (g) giveGuide(m.e, guideTables(g)); m.e.am_play(1); m.e.am_quietly(+(opt.quietly || 0));", "if (g) giveGuide(m.e, guideTables(g)); if (opt.speech) { const s = listen(readWav(opt.speech)); giveSpeech(m.e, s); console.log(`speaker: ${(s.rows / 100).toFixed(1)} s, ${s.bursts.length} bursts`); } if (opt.lights) giveLights(m.e, readFileSync(opt.lights, 'utf8')); if (opt.zooms) giveZooms(m.e, readFileSync(opt.zooms)); if (opt.strikes) giveStrikes(m.e, readFileSync(opt.strikes, 'utf8')); m.e.am_play(1); m.e.am_quietly(+(opt.quietly || 0));"),
]
# What speech.mjs says of the table's layout and of the most that fits must be the same as here: it writes straight into the engine's memory
def number(text, pattern):
    m = re.search(pattern, text)
    if not m: raise SystemExit(f"patch.py: not found: {pattern}")
    return float(m[1])
ours = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "speech.mjs")).read(); added = "".join(b for _, b in engine)
if "ROW = BANDS + 1" not in ours or "kRow = kBands + 1" not in added: raise SystemExit("a row of the speaker's table is no longer the bands and the bursts")
for js, cc in ((r"\bBANDS = (\d+)", r"kBands = (\d+)"), (r"\bHOP = ([\d.]+)", r"kHop = ([\d.]+)"), (r"\bLOWEST = (\d+)", r"kLowest = (\d+)"), (r"\bPER_OCTAVE = (\d+)", r"x = (\d+) \* std::log2"),
               (r"rows: (\d+)", r"am_speech\(int rows\).*?0, (\d+)\)"), (r"rows: (\d+)", r"am_zooms\(int rows\).*?0, (\d+)\)"),
               (r"notes: (\d+)", r"am_lights\(int n\).*?0, (\d+)\)"), (r"notes: (\d+)", r"am_strikes\(int n\).*?0, (\d+)\)"), (r"takes: (\d+)", r"am_takes\(int n\).*?0, (\d+)\)")):
    if number(ours, js) != number(added, cc): raise SystemExit(f"speech.mjs and patch.py differ: {js} is {number(ours, js):g}, {cc} is {number(added, cc):g}")
done = [ed("engine.cc", engine), ed("check.mjs", check)]      # all or nothing
for path, s in done: open(path, "w").write(s)
print("patched", folder)
