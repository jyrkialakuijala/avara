// Do notes begin on p, t, k?  node engine/built/onsets.mjs room|base SEED SPEECH.wav      (counted in the engine: 40 s; base: without room for the speaker)
import { engine } from "./check.mjs"; import { readGuide, guideTables, giveGuide } from "./guide.mjs"; import { readWav, listen, giveSpeech, ROW, BANDS } from "./speech.mjs";
const s = listen(readWav(process.argv[4])), secs = 40;
const busy = (hz, t) => { const r = Math.round(t * 100), x = Math.max(0, Math.min(BANDS - 1, Math.round(4 * Math.log2(hz / 50)))); return s.table[r * ROW + x]; };
const room = process.argv[2] === "room", m = engine(+process.argv[3], 9);
giveGuide(m.e, guideTables(readGuide("0 tension=.3,brightness=.5,electronic=.1,grains=.7,motion=.3,solo=.35\n30 grains=.8,solo=.3\n60 solo=.5"))); m.e.am_soloist(1); if (room) giveSpeech(m.e, s); m.e.am_play(1);
let was = 0, n = 0, on = 0, sum = 0, spoken = 0, cells = 0, inBurst = 0, solo = [];
for (let b = 0; b < secs * 375; ++b) { m.render(128 / 48000); const t = b * 128 / 48000, v = m.view(), k = Math.round(t * 100) * ROW + BANDS;
  let top = 0; for (let i = 0; i < BANDS; ++i) top = Math.max(top, s.table[Math.round(t * 100) * ROW + i]); if (top < .5) { was = v[9]; continue; }
  ++cells; if (s.table[k]) ++inBurst; if (b % 38 === 0) { const c = Array.from({ length: 16 }, (_, i) => v.slice(12 + 6 * i, 18 + 6 * i)).filter(x => x[0] === -2 && x[5]); if (c.length) solo.push(busy(c[0][2], t)); }
  if (v[9] !== was && v[9] > 0) { ++n; if (s.table[k]) ++on; sum += busy(v[9], t) ** 3; } was = v[9]; }
console.log(`${room ? "room" : "base"} seed ${process.argv[3]}: ${n} onsets while the voice speaks, ${on} on a burst (${(100 * on / n).toFixed(1)} %; by chance ${(100 * inBurst / cells).toFixed(1)} %); how busy at their pitch, 3-norm ${Math.cbrt(sum / n).toFixed(2)}; soloist's pitch, mean ${(solo.reduce((a, b) => a + b, 0) / solo.length).toFixed(2)}`);
