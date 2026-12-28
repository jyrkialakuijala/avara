"""Products of a sparse matrix of small signed integers with activations of 32-bit floats, in Rust (sparse_rust), with AVX-512 where the processor has it.

  cargo build --release --manifest-path idea_generator/sparse_rust/Cargo.toml        builds it; without it scipy does the same, more slowly

  Matrix(weights, left, right)     diag(left) weights diag(right); m @ x, m.diffuse(x, leak, steps), m.octaves(x, count); m.T is another Matrix
x is one vector (n,) or several, one in each column (n, k): several at once are much faster than one after another.
"""
import ctypes
import os

import numpy as np
import scipy.sparse as sp

import matrix

LIBRARY = matrix.path("sparse_rust/target/release/libsparse_rust.so")


def load(path=LIBRARY):
    if not os.path.exists(path):
        return None
    lib, size, some = ctypes.CDLL(path), ctypes.c_size_t, ctypes.c_void_p
    lib.matrix_new.argtypes, lib.matrix_new.restype = [size, size, size] + [some] * 5, some
    lib.matrix_free.argtypes, lib.matrix_free.restype = [some], None
    lib.matrix_avx512.argtypes, lib.matrix_avx512.restype = [some, ctypes.c_int], ctypes.c_int
    lib.matrix_multiply.argtypes, lib.matrix_multiply.restype = [some, some, size, some], None
    lib.matrix_diffuse.argtypes, lib.matrix_diffuse.restype = [some, some, size, ctypes.c_float, size, some], None
    lib.matrix_octaves.argtypes, lib.matrix_octaves.restype = [some, some, size, size, some], None
    lib.random_normal.argtypes, lib.random_normal.restype = [some, size, some], None
    return lib


LIB = load()


def unit(x):
    return x / (np.linalg.norm(x, axis=0, keepdims=True) + 1e-9)


def normal(rng, count):
    """Box-Muller; the same numbers with and without the library, but for the last bits"""
    if LIB:
        state, out = np.array(rng.s, np.uint64), np.empty(count, np.float32)
        LIB.random_normal(state.ctypes.data, count, out.ctypes.data)
        rng.s = [int(s) for s in state]
        return out
    u = np.array([rng.uniform() for _ in range(2 * ((count + 1) // 2))]).reshape(2, -1)
    r, a = np.sqrt(-2 * np.log(1 - u[0])), 2 * np.pi * u[1]
    return np.concatenate([r * np.cos(a), r * np.sin(a)])[:count].astype(np.float32)


class Matrix:
    def __init__(self, weights, left, right, library=True):
        w = sp.csr_matrix(weights)
        w.sum_duplicates()
        if w.nnz and max(abs(int(w.data.min())), abs(int(w.data.max()))) > 127:
            raise ValueError("the weights must fit into 8 bits")
        self.weights, self.shape = w.astype(np.int8), w.shape
        self.left, self.right = (np.ascontiguousarray(s, np.float32) for s in (left, right))
        if self.left.shape != w.shape[:1] or self.right.shape != w.shape[1:]:
            raise ValueError("a scale has the wrong length")
        self.lib, self.handle = LIB if library else None, None
        if self.lib:
            start, column = (np.ascontiguousarray(a, np.int32) for a in (w.indptr, w.indices))
            self.handle = self.lib.matrix_new(*w.shape, w.nnz, *(a.ctypes.data for a in (start, column, self.weights.data, self.left, self.right)))
            if not self.handle:
                raise ValueError("the matrix has more than 65536 columns, or broken links")
        else:
            self.floats = (sp.diags(self.left) @ w.astype(np.float32) @ sp.diags(self.right)).tocsr().astype(np.float32)

    def __del__(self):
        if getattr(self, "handle", None):
            self.lib.matrix_free(self.handle)

    @property
    def T(self):
        return Matrix(self.weights.T, self.right, self.left, bool(self.lib))

    def avx512(self, use=True):
        """Whether the products use it; use=False turns it off, for tests"""
        return bool(self.handle and self.lib.matrix_avx512(self.handle, use))

    def _call(self, function, x, *rest):
        x = np.ascontiguousarray(x, np.float32)
        if x.ndim not in (1, 2) or x.shape[0] != self.shape[1] or not x.size:
            raise ValueError(f"a matrix of {self.shape} with activations of {x.shape}")
        out = np.empty(self.shape[:1] + x.shape[1:], np.float32)
        function(self.handle, x.ctypes.data, x.shape[1] if x.ndim > 1 else 1, *rest, out.ctypes.data)
        return out

    def _square(self):
        if self.shape[0] != self.shape[1]:
            raise ValueError("only for a square matrix")

    def __matmul__(self, x):
        return self._call(self.lib.matrix_multiply, x) if self.handle else self.floats @ x

    def diffuse(self, start, leak, steps):
        self._square()
        if self.handle:
            return self._call(self.lib.matrix_diffuse, start, leak, steps)
        x = start
        for _ in range(steps):
            x = leak * start + (1 - leak) * (self.floats @ x)
        return x

    def octaves(self, x, count):
        """The sum of x after 0, 1, 3, 7, ... products, each normalized, and normalized: the same power in each octave of steps"""
        self._square()
        if self.handle:
            return self._call(self.lib.matrix_octaves, x, count)
        out = np.zeros_like(x)
        for k in range(count):
            out += unit(x)
            for _ in range(1 << k if k + 1 < count else 0):
                x = self.floats @ x
        return unit(out)
