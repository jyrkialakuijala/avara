"""The only random number generator of this project: xoshiro256** (Blackman and Vigna), seeded through splitmix64."""
M = (1 << 64) - 1


def splitmix64(x):
    while True:
        x = (x + 0x9E3779B97F4A7C15) & M
        z = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & M
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M
        yield z ^ (z >> 31)


def _rotl(x, k):
    return ((x << k) | (x >> (64 - k))) & M


class Rng:
    def __init__(self, seed):
        g = splitmix64(seed & M)
        self.s = [next(g) for _ in range(4)]

    def next(self):
        s = self.s
        r = (_rotl((s[1] * 5) & M, 7) * 9) & M
        t = (s[1] << 17) & M
        s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t
        s[3] = _rotl(s[3], 45)
        return r

    def uniform(self, a=0.0, b=1.0):
        return a + (b - a) * ((self.next() >> 11) * 2.0 ** -53)

    def below(self, n):
        return int(self.uniform() * n)


if __name__ == "__main__":  # published test vectors
    r = Rng(0); r.s = [1, 2, 3, 4]
    assert [r.next() for _ in range(4)] == [11520, 0, 1509978240, 1215971899390074240]
    g = splitmix64(1234567)
    assert [next(g), next(g)] == [6457827717110365317, 3203168211198807973]
    print("rng ok")
