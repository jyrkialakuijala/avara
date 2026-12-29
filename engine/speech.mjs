// Room for a speaker: what a voice needs, over time and frequency, from a recording of it (WAV, 16 bits). The engine's players look it up before
// they choose a note or a moment (struct Speaker in engine.cc). It is known in advance, so that they make room before the word, not after it.
//
// One row every 0.01 s: BANDS values from 0 (free) to 1 (the voice is at its loudest there), a quarter of an octave each from 50 Hz on; then one
// value for the bursts of p, t, k (and other sudden consonants): 1 where nothing may be struck.
import { readFileSync } from "node:fs";
export const HOP = .01, BANDS = 32, ROW = BANDS + 1, LOWEST = 50, PER_OCTAVE = 4;
// The most that the engine has room for; it would silently make a smaller table (patch.py stops if its own limits or the layout above are others)
export const MOST = { rows: 1100000, notes: 100000, takes: 40000000 };
export function fits(what, n, most) { if (n > most) throw new Error(`${what}: ${n} are too many for the engine, which has room for ${most}`); return n; }
const DEEP = 30;         // dB under the voice's loud places where a band counts as free
const HOLD = .35;        // s, the leaky integrator that lets go of a band: longer than the gaps in a word, so that the music does not pump
const REACH = .40;       // s, room begins to open so long before the voice needs all of it, and 0.2 s before it three quarters are there (the same in music.py)
const CLEAR = [1000, 4000, 6];  // Hz, Hz, dB: here words are told apart, so it counts for more than its level

export function readWav(path) {  // -> { fs, x }: all channels together
  const b = readFileSync(path);
  if (b.toString("latin1", 0, 4) !== "RIFF" || b.toString("latin1", 8, 12) !== "WAVE") throw new Error(`${path} is not a WAV file`);
  let fs = 0, channels = 0, bits = 0, kind = 0;
  for (let at = 12; at + 8 <= b.length;) {
    const id = b.toString("latin1", at, at + 4), size = b.readUInt32LE(at + 4);
    if (id === "fmt ") kind = b.readUInt16LE(at + 8), channels = b.readUInt16LE(at + 10), fs = b.readUInt32LE(at + 12), bits = b.readUInt16LE(at + 22);
    if (id === "data") {
      if (bits !== 16 || !(kind === 1 || kind === 0xfffe)) throw new Error(`${path}: only 16-bit WAV files, not ${bits} bits`);
      const n = Math.floor(Math.min(size, b.length - at - 8) / 2 / channels), x = new Float32Array(n);
      for (let i = 0; i < n; ++i) for (let c = 0; c < channels; ++c) x[i] += b.readInt16LE(at + 8 + 2 * (i * channels + c)) / 32768 / channels;
      return { fs, x };
    }
    at += 8 + size + (size & 1);
  }
  throw new Error(`${path} has no sound`);
}
function fft(re, im) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; ++i) { let b = n >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) [re[i], re[j]] = [re[j], re[i]], [im[i], im[j]] = [im[j], im[i]]; }
  for (let len = 2; len <= n; len <<= 1) for (let k = 0, h = len / 2; k < h; ++k) {
    const c = Math.cos(2 * Math.PI * k / len), s = -Math.sin(2 * Math.PI * k / len);
    for (let i = k; i < n; i += len) { const j = i + h, a = re[j] * c - im[j] * s, d = re[j] * s + im[j] * c; re[j] = re[i] - a, im[j] = im[i] - d, re[i] += a, im[i] += d; }
  }
}
// Power in bands, one row each hop: edges in Hz
function bands(x, fs, secs, hop, rows, edges) {
  const n = 2 ** Math.round(Math.log2(secs * fs)), w = Float64Array.from({ length: n }, (_, i) => .5 - .5 * Math.cos(2 * Math.PI * (i + .5) / n)), out = new Float64Array(rows * (edges.length - 1)), re = new Float64Array(n), im = new Float64Array(n), m = edges.length - 1;
  const from = edges.map(f => f * n / fs);
  for (let r = 0; r < rows; ++r) {
    const at = Math.round(r * hop * fs) - n / 2;
    for (let i = 0; i < n; ++i) re[i] = w[i] * (x[at + i] || 0), im[i] = 0;
    fft(re, im);
    for (let b = 0; b < m; ++b) for (let k = Math.max(1, Math.floor(from[b] + .5)); k - .5 < from[b + 1] && k < n / 2; ++k) {  // (a line that lies in two bands is shared)
      const share = Math.min(k + .5, from[b + 1]) - Math.max(k - .5, from[b]);
      if (share > 0) out[r * m + b] += share * (re[k] * re[k] + im[k] * im[k]);
    }
  }
  return out;
}
const quantile = (x, q) => Float64Array.from(x).sort()[Math.floor(q * (x.length - 1))], dB = p => 10 * Math.log10(p + 1e-20);

// Grayscale dilation into the past with a parabola of n rows: the greatest of what comes, less (k / n)^2 of the whole scale (DEEP dB) for k rows ahead.
// So the room opens softly, and a loud sound opens it earlier than a soft one.
export function ahead(table, rows, b, n) {
  for (let r = 0; r < rows; ++r) {  // (in place: only later rows are read)
    let top = 0;
    for (let k = 0; k <= n && r + k < rows; ++k) top = Math.max(top, table[(r + k) * ROW + b] - (k / n) ** 2);
    table[r * ROW + b] = top;
  }
}
export function listen({ fs, x }) {  // -> { rows, table, bursts: [s, ...] }
  const rows = Math.ceil(x.length / fs / HOP) + 1, edges = Array.from({ length: BANDS + 1 }, (_, i) => LOWEST * 2 ** ((i - .5) / PER_OCTAVE)), p = bands(x, fs, .06, HOP, rows, edges);
  const table = new Float32Array(rows * ROW), tops = [];
  for (let r = 0; r < rows; ++r) { let top = 0; for (let b = 0; b < BANDS; ++b) top = Math.max(top, p[r * BANDS + b]); tops.push(top); }
  if (!(quantile(tops, 1) > 0)) return { rows, table, bursts: [] };  // (no sound at all: every band is free; what follows is relative to the loudest)
  const loud = dB(quantile(tops, 1)), voiced = tops.filter(v => dB(v) > loud - 40), full = voiced.length ? dB(quantile(voiced, .8)) : 0;
  for (let b = 0; b < BANDS; ++b) {
    const f = LOWEST * 2 ** (b / PER_OCTAVE), more = f >= CLEAR[0] && f <= CLEAR[1] ? CLEAR[2] : 0;
    for (let r = 0; r < rows; ++r) table[r * ROW + b] = voiced.length ? Math.min(1, Math.max(0, (dB(p[r * BANDS + b]) + more - full + DEEP) / DEEP)) : 0;
    const keep = Math.exp(-HOP / HOLD);  // (up at once, down as a leaky integrator)
    for (let r = 0, v = 0; r < rows; ++r) v = table[r * ROW + b] = Math.max(table[r * ROW + b], v * keep);
    ahead(table, rows, b, Math.round(REACH / HOP));
  }
  // A burst: the high band jumps by 15 dB or more in 0.015 s, out of a closure in which the whole voice is weak
  const fine = .0025, many = Math.ceil(x.length / fs / fine), q = bands(x, fs, .005, fine, many, [150, 2000, Math.min(9000, .48 * fs)]), bursts = [];
  const high = i => i < 0 ? -200 : dB(q[2 * i + 1]), all = i => i < 0 ? -200 : dB(q[2 * i] + q[2 * i + 1]), most = quantile(Array.from({ length: many }, (_, i) => all(i)), .98);
  for (let i = 8; i < many; ++i) {
    if (high(i) < most - 45 || high(i) - high(i - 6) < 15 || high(i) < high(i - 1)) continue;
    let shut = 200; for (let k = 4; k <= 16; ++k) shut = Math.min(shut, all(i - k));
    if (shut > most - 28 || (bursts.length && i * fine - bursts[bursts.length - 1] < .05)) continue;
    bursts.push(i * fine);
  }
  for (const t of bursts) for (let r = Math.max(0, Math.floor((t - .03) / HOP)); r <= Math.min(rows - 1, Math.ceil((t + .06) / HOP)); ++r) table[r * ROW + BANDS] = 1;
  return { rows, table, bursts };
}
export function giveSpeech(e, { rows, table }) { const at = e.am_speech(fits("speech: rows of 0.01 s", rows, MOST.rows)); new Float32Array(e.memory.buffer, at, table.length).set(table); }  // (after giveGuide, before am_play)
export function giveLights(e, text) {  // (the lights of a film, from avara/lights.py: 7 numbers a line, or 8; the last below 0: a note of its levels, avara/levels.py)
  const rows = text.trim().split("\n").filter(Boolean).map(l => l.trim().split(/\s+/).map(Number));
  for (const r of rows) if (r.length === 7) r.push(0);
  if (rows.some(r => r.length !== 8 || r.some(Number.isNaN))) throw new Error("lights: 7 or 8 numbers a line");
  rows.sort((a, b) => a[0] - b[0]);  // (the engine takes them in the order of time, and drops what comes too late)
  const at = e.am_lights(fits("lights: notes", rows.length, MOST.notes));
  new Float32Array(e.memory.buffer, at, 8 * rows.length).set(rows.flat());
  console.log(`lights: ${rows.length} notes`);
}
export function giveZooms(e, bytes) {  // (from avara/zooms.py: 32-bit floats, 8 a row, a row every 0.01 s)
  if (bytes.length % 32) throw new Error("zooms: 8 numbers a row");
  const rows = bytes.length / 32, at = e.am_zooms(fits("zooms: rows of 0.01 s", rows, MOST.rows));
  new Uint8Array(e.memory.buffer, at, bytes.length).set(bytes);
}
