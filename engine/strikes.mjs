// The strikes of a film's pictures (avara/ticks.py): pajupilli's small percussion (percussion.py), played inside the ambient engine, in its room and in its chord.
// A line: seconds, instrument of pajupilli, stroke, loudness (1: as a strong light), side 0 .. 1, a number that chooses the take (the same number: the same stroke).
import { readFileSync } from "node:fs";
import { fits, MOST } from "./speech.mjs";
export function giveStrikes(e, text) {
  const table = JSON.parse(readFileSync(new URL("strikes.json", import.meta.url))), data = readFileSync(new URL("strikes.bin", import.meta.url));
  const rows = text.trim().split("\n").filter(Boolean).map(l => l.trim().split(/\s+/)).map(([t, who, stroke, loud, side, take]) => {
    const s = table[who]?.[stroke], n = [t, loud, side, take].map(Number);
    if (!s || n.some(Number.isNaN)) throw new Error(`strikes: ${t} ${who} ${stroke}`);
    const [from, len, strength] = s.takes[n[3] % s.takes.length];
    return [n[0], from, len, s.hz, n[1] / strength, n[2]];
  });
  const samples = new Int16Array(data.buffer.slice(data.byteOffset, data.byteOffset + data.length)), pool = e.am_takes(fits("strikes: samples", samples.length, MOST.takes)), at = e.am_strikes(fits("strikes", rows.length, MOST.notes));
  new Int16Array(e.memory.buffer, pool, samples.length).set(samples);
  new Float64Array(e.memory.buffer, at, 6 * rows.length).set(rows.flat());
  console.log(`strikes: ${rows.length}`);
}
