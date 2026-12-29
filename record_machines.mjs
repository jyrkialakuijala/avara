// The memory of many small computers over time, from Keimli (github.com/jyrkialakuijala/keimli, Apache 2.0): make_data.py runs this.
//   node record_machines.mjs KEIMLI_FOLDER OUT KIND WIDTH HEIGHT TURN,TURN,...
// The settings of Keimli's "link machines" presets: every pair of neighbor cells is the memory of a processor of its own, which does one instruction
// a turn; no mixing, no settling. OUT: for each of the turns the colors of the cells, 3 bytes each, averaged over the MEAN turns before it.
import fs from 'node:fs';
import vm from 'node:vm';
const [dir, out, kind, w, h, list] = process.argv.slice(2), MEAN = 8;
const W = Number(w), H = Number(h), N = W * H, turns = list.split(',').map(Number);
const load = (file, name) => vm.runInThisContext(fs.readFileSync(`${dir}/${file}`, 'utf8') + `; ${name}`);
const Codec = load('src/changers/codec.js', 'Codec'), Band = load('src/lattice/band.js', 'Band'), L = Codec.LAYOUT;
const { instance } = await WebAssembly.instantiate(fs.readFileSync(`${dir}/build/keimli.wasm`));
const ex = instance.exports, io = Codec.install(ex.memory, Codec.build(fs.readFileSync(`${dir}/src/changers/declaration.txt`, 'utf8').trim(), 3));
const GRID = L.GRID, STATES = GRID + 16 * N + 1024, SNAP = STATES + 512 * N, PIX = SNAP + 16 * N + 64, PAL = PIX + 4 * N + 64, need = PAL + 65536;
if (need > ex.memory.buffer.byteLength) ex.memory.grow(Math.ceil((need - ex.memory.buffer.byteLength) / 65536));
const m8 = new Uint8Array(ex.memory.buffer);
io.setChanger(Number(kind)); io.setSkipBits(6); io.setCursorRead(5); io.setCursorOffset(50); io.setPair(1, 0);
ex.randomize(4 * N, GRID, 1234);
ex.links_reset(STATES, 4 * N, Number(kind));
const sum = new Float64Array(3 * N), file = fs.openSync(out, 'w');
let next = 0, many = 0;
const begun = Date.now();
for (let t = 0; next < turns.length; t++) {
  if (t > turns[next] - MEAN || t === 0) {
    ex.render(N, GRID, PIX, PAL, 4, L.PRM);
    const s = io.frameSums();
    if (s.n) io.setMean(4, Math.round(s.r / s.n) | (Math.round(s.g / s.n) << 8) | (Math.round(s.b / s.n) << 16));
    if (t > 0 || turns[0] === 0) { for (let i = 0; i < N; i++) for (let k = 0; k < 3; k++) sum[3 * i + k] += m8[PIX + 4 * i + k]; many++; }
  }
  if (t === turns[next]) {
    fs.writeSync(file, Uint8Array.from(sum, x => Math.round(x / many)));
    sum.fill(0); many = 0; next++;
  }
  io.setPair(1, t & 1);
  m8.copyWithin(SNAP, GRID, GRID + 16 * N);
  ex.links_snapshot(SNAP - GRID);
  for (const ph of Band.linkPhases(t).all) ex.links(W, H, GRID, L.PRM, ph, STATES);
}
console.log(`kind ${kind}: ${turns.at(-1)} turns, ${((Date.now() - begun) / 1000).toFixed(1)} s`);
