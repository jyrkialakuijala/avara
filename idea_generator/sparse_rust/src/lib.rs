//! The matrix operations of the idea generator, called from sparse.py through a C interface.
//!
//! A matrix is diag(left) W diag(right): W has small signed integers as weights, the scales and the activations are 32-bit floats.
//! Three bytes for each link (column: u16, weight: i8), so that the whole matrix stays in the L2 cache.
//! It is kept in two orders:
//!   sliced  for one vector: 16 rows of about the same length side by side, the activations gathered (SELL-16)
//!   rows    for several vectors at once: up to 64 columns side by side, no gathers (CSR)
//! Several vectors are n x k, row by row, as numpy has them.

#[cfg(target_arch = "x86_64")]
use std::arch::x86_64::*;

const LANES: usize = 16;
const WIDE: usize = 4; // registers side by side in the product with several vectors

pub struct Matrix {
    rows: usize,
    columns: usize,
    left: Vec<f32>,
    right: Vec<f32>,
    start: Vec<usize>, // of each row; one more at the end
    column: Vec<u16>,
    weight: Vec<i8>,
    order: Vec<u32>, // the rows, the longest first, padded with `rows` to a multiple of LANES
    slice: Vec<usize>, // where each slice of 16 rows starts, in units of LANES links; one more at the end
    slice_column: Vec<u16>,
    slice_weight: Vec<i8>,
    values: [f32; 256], // of a weight, by its byte
    avx512: bool,
}

impl Matrix {
    /// None if the links do not fit the shape
    pub fn new(rows: usize, columns: usize, start: &[i32], column: &[i32], weight: &[i8], left: &[f32], right: &[f32]) -> Option<Matrix> {
        if columns > 1 << 16 || rows >= u32::MAX as usize || start.len() != rows + 1 || left.len() != rows || right.len() != columns {
            return None;
        }
        if start[0] != 0 || start.windows(2).any(|w| w[0] > w[1]) || start[rows] as usize != column.len() || column.len() != weight.len() {
            return None;
        }
        if column.iter().any(|&c| c < 0 || c as usize >= columns) {
            return None;
        }
        let start: Vec<usize> = start.iter().map(|&s| s as usize).collect();
        let mut order: Vec<u32> = (0..rows as u32).collect();
        order.sort_by_key(|&r| std::cmp::Reverse(start[r as usize + 1] - start[r as usize]));
        order.resize(rows.div_ceil(LANES) * LANES, rows as u32);
        let (mut slice, mut slice_column, mut slice_weight) = (vec![0], Vec::new(), Vec::new());
        for some in order.chunks(LANES) {
            let longest = start[some[0] as usize + 1] - start[some[0] as usize];
            for k in 0..longest {
                for &r in some {
                    let r = r as usize;
                    let link = if r < rows && start[r] + k < start[r + 1] { Some(start[r] + k) } else { None };
                    slice_column.push(link.map_or(0, |l| column[l] as u16)); // (no link: weight 0)
                    slice_weight.push(link.map_or(0, |l| weight[l]));
                }
            }
            slice.push(slice_weight.len() / LANES);
        }
        Some(Matrix {
            rows,
            columns,
            left: left.to_vec(),
            right: right.to_vec(),
            start,
            column: column.iter().map(|&c| c as u16).collect(),
            weight: weight.to_vec(),
            order,
            slice,
            slice_column,
            slice_weight,
            values: std::array::from_fn(|b| b as u8 as i8 as f32),
            avx512: has_avx512(),
        })
    }

    /// out = keep * start + gain * (this x); start and x: n x k. `scaled` is room for columns * k numbers
    fn step(&self, x: &[f32], k: usize, gain: f32, start: Option<(&[f32], f32)>, scaled: &mut Vec<f32>, out: &mut [f32]) {
        assert!(k > 0 && x.len() == self.columns * k && out.len() == self.rows * k);
        assert!(start.is_none_or(|(s, _)| s.len() == out.len()));
        scaled.clear();
        if k == 1 {
            scaled.extend(x.iter().zip(&self.right).map(|(x, r)| x * r));
        } else {
            for (row, r) in x.chunks_exact(k).zip(&self.right) {
                scaled.extend(row.iter().map(|x| x * r));
            }
        }
        #[cfg(target_arch = "x86_64")]
        let fast = self.avx512;
        #[cfg(not(target_arch = "x86_64"))]
        let fast = false;
        if fast {
            // SAFETY: the processor has AVX-512 F; new() checked every column, the asserts above the lengths
            #[cfg(target_arch = "x86_64")]
            unsafe {
                if k == 1 {
                    self.one_avx512(scaled, out)
                } else {
                    self.several_avx512(scaled, k, out)
                }
            }
        } else {
            self.several_plain(scaled, k, out);
        }
        for (r, (row, l)) in out.chunks_exact_mut(k).zip(&self.left).enumerate() {
            let scale = gain * l;
            match start {
                Some((s, keep)) => row.iter_mut().zip(&s[r * k..]).for_each(|(y, s)| *y = keep * s + scale * *y),
                None => row.iter_mut().for_each(|y| *y *= scale),
            }
        }
    }

    fn several_plain(&self, x: &[f32], k: usize, out: &mut [f32]) {
        if k == 1 {
            for (y, ends) in out.iter_mut().zip(self.start.windows(2)) {
                let links = ends[0]..ends[1];
                *y = self.weight[links.clone()].iter().zip(&self.column[links]).map(|(&w, &c)| w as f32 * x[c as usize]).sum();
            }
            return;
        }
        for (r, row) in out.chunks_exact_mut(k).enumerate() {
            row.fill(0.0);
            for l in self.start[r]..self.start[r + 1] {
                let (w, c) = (self.weight[l] as f32, self.column[l] as usize * k);
                row.iter_mut().zip(&x[c..c + k]).for_each(|(y, x)| *y += w * x);
            }
        }
    }

    #[cfg(target_arch = "x86_64")]
    #[target_feature(enable = "avx512f")]
    unsafe fn one_avx512(&self, x: &[f32], out: &mut [f32]) {
        let (columns, weights) = (self.slice_column.as_ptr(), self.slice_weight.as_ptr());
        let mut sums = [0f32; LANES];
        for (s, rows) in self.order.chunks_exact(LANES).enumerate() {
            let mut sum = _mm512_setzero_ps();
            for l in self.slice[s]..self.slice[s + 1] {
                let c = _mm512_cvtepu16_epi32(_mm256_loadu_si256(columns.add(l * LANES).cast()));
                let w = _mm512_cvtepi32_ps(_mm512_cvtepi8_epi32(_mm_loadu_si128(weights.add(l * LANES).cast())));
                sum = _mm512_fmadd_ps(w, _mm512_i32gather_ps::<4>(c, x.as_ptr()), sum);
            }
            _mm512_storeu_ps(sums.as_mut_ptr(), sum);
            for (&r, &y) in rows.iter().zip(&sums) {
                if let Some(o) = out.get_mut(r as usize) {
                    *o = y;
                }
            }
        }
    }

    #[cfg(target_arch = "x86_64")]
    #[target_feature(enable = "avx512f")]
    unsafe fn several_avx512(&self, x: &[f32], k: usize, out: &mut [f32]) {
        let mut from = 0;
        while from < k {
            let count = (k - from).min(WIDE * LANES);
            match count.div_ceil(LANES) {
                1 => self.strip_avx512::<1>(x, k, from, count, out),
                2 => self.strip_avx512::<2>(x, k, from, count, out),
                3 => self.strip_avx512::<3>(x, k, from, count, out),
                _ => self.strip_avx512::<WIDE>(x, k, from, count, out),
            }
            from += count;
        }
    }

    /// `count` columns of the product, in N registers, the last one perhaps in part
    #[cfg(target_arch = "x86_64")]
    #[target_feature(enable = "avx512f")]
    unsafe fn strip_avx512<const N: usize>(&self, x: &[f32], k: usize, from: usize, count: usize, out: &mut [f32]) {
        let last: __mmask16 = 0xffff >> (N * LANES - count);
        let mask = |i: usize| if i + 1 == N { last } else { 0xffff };
        for r in 0..self.rows {
            let mut sum = [_mm512_setzero_ps(); N];
            for l in self.start[r]..self.start[r + 1] {
                let w = _mm512_set1_ps(self.values[*self.weight.get_unchecked(l) as u8 as usize]);
                let row = x.as_ptr().add(*self.column.get_unchecked(l) as usize * k + from);
                for i in 0..N {
                    sum[i] = _mm512_fmadd_ps(w, _mm512_maskz_loadu_ps(mask(i), row.add(i * LANES)), sum[i]);
                }
            }
            let to = out.as_mut_ptr().add(r * k + from);
            for i in 0..N {
                _mm512_mask_storeu_ps(to.add(i * LANES), mask(i), sum[i]);
            }
        }
    }

    pub fn multiply(&self, x: &[f32], k: usize, out: &mut [f32]) {
        self.step(x, k, 1.0, None, &mut Vec::new(), out);
    }

    /// `steps` times x <- leak * start + (1 - leak) * (this x), from x = start: a leaky integrator over the graph
    pub fn diffuse(&self, start: &[f32], k: usize, leak: f32, steps: usize, out: &mut [f32]) {
        assert!(self.rows == self.columns);
        let (mut x, mut y, mut room) = (start.to_vec(), vec![0f32; start.len()], Vec::new());
        for _ in 0..steps {
            self.step(&x, k, 1.0 - leak, Some((start, leak)), &mut room, &mut y);
            std::mem::swap(&mut x, &mut y);
        }
        out.copy_from_slice(&x);
    }

    /// The sum of x after 0, 1, 3, 7, ... steps, each normalized: the same power in each octave of diffusion steps
    pub fn octaves(&self, x: &[f32], k: usize, count: usize, out: &mut [f32]) {
        assert!(self.rows == self.columns);
        let (mut x, mut y, mut room) = (x.to_vec(), vec![0f32; x.len()], Vec::new());
        out.fill(0.0);
        for octave in 0..count {
            let scale = lengths(&x, k);
            for (o, x) in out.chunks_exact_mut(k).zip(x.chunks_exact(k)) {
                o.iter_mut().zip(x).zip(&scale).for_each(|((o, x), s)| *o += x * s);
            }
            if octave + 1 < count {
                for _ in 0..1usize << octave {
                    self.step(&x, k, 1.0, None, &mut room, &mut y);
                    std::mem::swap(&mut x, &mut y);
                }
            }
        }
        let scale = lengths(out, k);
        for o in out.chunks_exact_mut(k) {
            o.iter_mut().zip(&scale).for_each(|(o, s)| *o *= s);
        }
    }
}

fn has_avx512() -> bool {
    #[cfg(target_arch = "x86_64")]
    return is_x86_feature_detected!("avx512f");
    #[cfg(not(target_arch = "x86_64"))]
    false
}

/// What each column is multiplied by to have the length 1
fn lengths(x: &[f32], k: usize) -> Vec<f32> {
    let mut power = vec![0f64; k];
    for row in x.chunks_exact(k) {
        power.iter_mut().zip(row).for_each(|(p, &x)| *p += x as f64 * x as f64);
    }
    power.iter().map(|p| (1.0 / (p.sqrt() + 1e-9)) as f32).collect()
}

/// xoshiro256** (Blackman and Vigna), the same as avara's rng.py, which seeds it
fn next(s: &mut [u64; 4]) -> u64 {
    let r = s[1].wrapping_mul(5).rotate_left(7).wrapping_mul(9);
    let t = s[1] << 17;
    s[2] ^= s[0];
    s[3] ^= s[1];
    s[1] ^= s[2];
    s[0] ^= s[3];
    s[2] ^= t;
    s[3] = s[3].rotate_left(45);
    r
}

/// Box-Muller: first all the radii, then all the angles; first all the cosines, then all the sines
pub fn normal(state: &mut [u64; 4], out: &mut [f32]) {
    let half = out.len().div_ceil(2);
    let mut uniform = || (next(state) >> 11) as f64 * 2f64.powi(-53);
    let radius: Vec<f64> = (0..half).map(|_| (-2.0 * (1.0 - uniform()).ln()).sqrt()).collect();
    for (i, r) in radius.iter().enumerate() {
        let (sin, cos) = (2.0 * std::f64::consts::PI * uniform()).sin_cos();
        out[i] = (r * cos) as f32;
        if let Some(o) = out.get_mut(half + i) {
            *o = (r * sin) as f32;
        }
    }
}

// The C interface. sparse.py checks the lengths and the types of all arrays; `n` numbers are rows * k.

/// Null if the links do not fit the shape
/// # Safety
/// start: rows + 1 numbers; column and weight: start[rows] numbers; left: rows; right: columns
#[no_mangle]
pub unsafe extern "C" fn matrix_new(rows: usize, columns: usize, links: usize, start: *const i32, column: *const i32, weight: *const i8, left: *const f32, right: *const f32) -> *mut Matrix {
    use std::slice::from_raw_parts as s;
    match Matrix::new(rows, columns, s(start, rows + 1), s(column, links), s(weight, links), s(left, rows), s(right, columns)) {
        Some(m) => Box::into_raw(Box::new(m)),
        None => std::ptr::null_mut(),
    }
}

/// # Safety
/// m: from matrix_new, not used afterwards
#[no_mangle]
pub unsafe extern "C" fn matrix_free(m: *mut Matrix) {
    drop(Box::from_raw(m));
}

/// 1: the products use AVX-512; use = 0 turns it off, for tests
/// # Safety
/// m: from matrix_new
#[no_mangle]
pub unsafe extern "C" fn matrix_avx512(m: *mut Matrix, using: i32) -> i32 {
    (*m).avx512 = using != 0 && has_avx512();
    (*m).avx512 as i32
}

/// # Safety
/// x: columns * k numbers; out: rows * k, elsewhere
#[no_mangle]
pub unsafe extern "C" fn matrix_multiply(m: *const Matrix, x: *const f32, k: usize, out: *mut f32) {
    let m = &*m;
    m.multiply(std::slice::from_raw_parts(x, m.columns * k), k, std::slice::from_raw_parts_mut(out, m.rows * k));
}

/// # Safety
/// a square matrix; start and out: rows * k numbers, not the same
#[no_mangle]
pub unsafe extern "C" fn matrix_diffuse(m: *const Matrix, start: *const f32, k: usize, leak: f32, steps: usize, out: *mut f32) {
    let m = &*m;
    m.diffuse(std::slice::from_raw_parts(start, m.rows * k), k, leak, steps, std::slice::from_raw_parts_mut(out, m.rows * k));
}

/// # Safety
/// a square matrix; x and out: rows * k numbers, not the same
#[no_mangle]
pub unsafe extern "C" fn matrix_octaves(m: *const Matrix, x: *const f32, k: usize, count: usize, out: *mut f32) {
    let m = &*m;
    m.octaves(std::slice::from_raw_parts(x, m.rows * k), k, count, std::slice::from_raw_parts_mut(out, m.rows * k));
}

/// # Safety
/// state: 4 numbers, changed; out: count numbers
#[no_mangle]
pub unsafe extern "C" fn random_normal(state: *mut u64, count: usize, out: *mut f32) {
    normal(&mut *state.cast::<[u64; 4]>(), std::slice::from_raw_parts_mut(out, count));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn published_vectors() {
        let mut s = [1, 2, 3, 4];
        assert_eq!([(); 4].map(|_| next(&mut s)), [11520, 0, 1509978240, 1215971899390074240]);
    }

    /// Both orders of the links and the plain code against a dense product; with empty rows, and sizes that are no multiple of 16
    #[test]
    fn products() {
        let mut s = [1, 2, 3, 4];
        for (rows, columns) in [(1, 1), (16, 5), (37, 53), (200, 131)] {
            let mut below = |n: usize| (next(&mut s) >> 33) as usize % n;
            let dense: Vec<i8> = (0..rows * columns).map(|i| if i / columns % 5 == 3 || below(4) > 0 { 0 } else { below(29) as i8 - 14 }).collect();
            let (mut start, mut column, mut weight) = (vec![0], vec![], vec![]);
            for row in dense.chunks(columns) {
                for (c, &w) in row.iter().enumerate().filter(|(_, &w)| w != 0) {
                    column.push(c as i32);
                    weight.push(w);
                }
                start.push(column.len() as i32);
            }
            let left: Vec<f32> = (0..rows).map(|_| 0.5 + below(100) as f32 / 64.0).collect();
            let right: Vec<f32> = (0..columns).map(|_| 0.5 + below(100) as f32 / 64.0).collect();
            let mut m = Matrix::new(rows, columns, &start, &column, &weight, &left, &right).unwrap();
            for k in [1, 2, 15, 16, 17, 40, 64, 70, 130] {
                let x: Vec<f32> = (0..columns * k).map(|_| below(1000) as f32 / 500.0 - 1.0).collect();
                for avx512 in [false, has_avx512()] {
                    m.avx512 = avx512;
                    let mut out = vec![f32::NAN; rows * k];
                    m.multiply(&x, k, &mut out);
                    for r in 0..rows {
                        for j in 0..k {
                            let y: f64 = (0..columns).map(|c| dense[r * columns + c] as f64 * (left[r] * right[c]) as f64 * x[c * k + j] as f64).sum();
                            assert!((out[r * k + j] as f64 - y).abs() < 1e-3, "{rows} {columns} {k} {avx512}: {} {y}", out[r * k + j]);
                        }
                    }
                }
            }
        }
    }

    #[test]
    fn wrong_links_are_refused() {
        assert!(Matrix::new(1, 1, &[0, 1], &[1], &[1], &[1.0], &[1.0]).is_none());
        assert!(Matrix::new(2, 2, &[0, 2, 1], &[0], &[1], &[1.0; 2], &[1.0; 2]).is_none());
    }
}
