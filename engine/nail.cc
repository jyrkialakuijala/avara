// A trial, not yet a part of the engine: a fingernail runs over the strings inside pajupilli's concert grand, with the sustain pedal down or with the dampers on the strings.
// For zooms and for moments when something odd happens. If it is wanted: its strokes go to percussion.py, and a kind "nail" to ../ticks.py.
//   P=~/pajupilli; g++ -O2 -march=native -std=c++17 -I$P/src -o nail nail.cc $(for s in $P/src/*.cc; do b=$(basename $s .cc); [ $b != main ] && echo $P/build/fast/$b.o; done) $P/build/libpuhuja.a -lasound -lm -pthread -lz
//   ./nail OUT.f32 PEDAL(1 or 0) FORCE(2.0, N)      -> 32-bit floats, 2 channels, 48000 Hz
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include "piano.h"
using namespace pajupilli;
int main(int c, char** a) {
  const bool pedal = atoi(a[2]); const double most = atof(a[3]), fs = 48000;
  PianoDesign d = grandDesign();
  for (int k = 0; k < 88; ++k) {
    PianoKey& s = d.key[k];
    s.pluckK = 2500, s.pluckLimit = most * (1.25 - 0.55 * k / 87.0) / s.strings * 1.6, s.pluckSide = 0.5;   // the nail drags along: much of the push is sideways
    s.pluckSoft = 0.25e-3;                               // a nail's edge
    s.pluckSnap = 9, s.pluckSnapLo = 1500, s.pluckSnapHi = 5000;
    s.strike = 0.21;                                      // where the hand reaches, behind the dampers
  }
  d.hammerWidth = 0.001, d.repluck = 0.5;
  Piano p(fs, d);
  // the hand: runs over the strings, eased at both ends, with a slow wander of its speed
  struct Hit { double t; int key; }; std::vector<Hit> hits;
  auto run = [&](double t0, double secs, int from, int to) {
    const int n = std::abs(to - from), way = to > from ? 1 : -1;
    for (int i = 0; i <= n; ++i) {
      double q = double(i) / n, e = 0.5 + 0.8 * std::sin(3.14159 * std::min(1.0, q + 0.12));   // speed along the way
      static double sum; if (i == 0) sum = 0; else sum += 1 / (e * (1 + 0.10 * std::sin(9 * q + 1) + 0.06 * std::sin(23 * q)));
      hits.push_back({sum, from + way * i});
    }
    const double total = hits.back().t;
    for (size_t j = hits.size() - n - 1; j < hits.size(); ++j) hits[j].t = t0 + secs * hits[j].t / total;
  };
  run(2.0, 2.4, 9, 75); run(7.0, 3.0, 75, 5); run(12.0, 0.9, 30, 78);
  if (pedal) { for (int k = 0; k < 88; ++k) p.damper(k, false); }
  std::vector<float> l, r; size_t h = 0; const int n = int(17 * fs);
  for (int i = 0; i < n; ++i) {
    while (h < hits.size() && hits[h].t * fs <= i) p.strike(hits[h].key, 0.55), ++h;
    const float y = p.sample(), s = p.side();
    l.push_back(y + s), r.push_back(y - s);
  }
  FILE* f = fopen(a[1], "wb");
  for (int i = 0; i < n; ++i) { fwrite(&l[i], 4, 1, f); fwrite(&r[i], 4, 1, f); }
  fclose(f); printf("%zu strings\n", hits.size());
}
