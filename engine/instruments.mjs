// Can every instrument that lights.py, paths.py, solos.py and zooms.py name be heard?      node engine/built/instruments.mjs WHO:LOW:HIGH ...
// It must be switched on in the engine and have recorded notes that reach the range (to 0.6 of an octave beyond them, as shineNotes in patch.py).
import { readFileSync } from "node:fs";
import { engine } from "./check.mjs";
const PLAYERS = 38;  // kPlayers in engine.cc
const m = engine(2, 9), on = Array.from(new Uint8Array(m.e.memory.buffer, m.e.am_players(), PLAYERS)), b = readFileSync(new URL("tones.bin", import.meta.url)), n = b.readUInt32LE(4), hz = {};
if (b.toString("latin1", 0, 4) !== "TON2" || b.length < 8 + 20 * n) throw new Error("tones.bin has another format than instruments.mjs reads");
for (let i = 0; i < n; ++i) if ((b.readUInt32LE(8 + 20 * i) & 255) >= PLAYERS || !(b.readFloatLE(20 + 20 * i) >= 0)) throw new Error(`tones.bin: note ${i} has no known player or no number for its pitch`);  // (0: percussion without one)
for (let i = 0; i < n; ++i) (hz[b.readUInt32LE(8 + 20 * i) & 255] ??= []).push(b.readFloatLE(20 + 20 * i));
let bad = 0;
for (const a of process.argv.slice(2)) {
  const [who, low, high] = a.split(":").map(Number), t = hz[who] || [], least = Math.min(...t) * 2 ** -.6, most = Math.max(...t) * 2 ** .6;
  if (!on[who] || !t.length || low < least || high > most) ++bad, console.log(`instrument ${who}: ${!on[who] ? "is switched off" : `${low} .. ${high} Hz, but it reaches ${least.toFixed(0)} .. ${most.toFixed(0)}`}`);
}
console.log(bad ? `${bad} wrong` : "all can be heard"); process.exitCode = bad ? 1 : 0;
