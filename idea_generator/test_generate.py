import unittest

import json
import generate  # first: it finds avara's rng.py
import chiptune
import ideas
import ask
import associate
import matrix
import sparse
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from rng import Rng


class Tests(unittest.TestCase):
    def test_same_seed_same_idea(self):
        self.assertEqual(generate.draw_idea(Rng(7)), generate.draw_idea(Rng(7)))
        self.assertNotEqual(generate.draw_idea(Rng(7)), generate.draw_idea(Rng(8)))

    def test_source_has_the_whole_idea(self):
        idea = generate.draw_idea(Rng(7))
        text = generate.source_text(idea)
        for key in ("hero", "ability", "flaw", "place", "want", "opponent", "twist"):
            self.assertIn(idea[key], text)

    def test_tunes(self):
        for seed in range(500):
            for mood, spec in ideas.MOODS.items():
                tune = chiptune.compose(Rng(seed), mood, spec, ideas.DUTIES)
                self.assertEqual(len(tune["lead"]), 32)
                for d in tune["lead"]:
                    if d is not None:
                        self.assertTrue(40 <= chiptune.pitch(tune, d) <= 100)


class Associations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mind = associate.Mind()

    def test_pack_keeps_signed_weights(self):
        r, links = Rng(3), {}
        for _ in range(4000):
            links[r.below(300), r.below(300)] = r.below(15) - 7, r.below(8)
        links = {k: v for k, v in links.items() if v[0]}
        weights, kinds = matrix.unpack(matrix.pack(300, links))
        self.assertEqual({(int(a), int(b)): (int(w), int(k)) for a, b, w, k in zip(*weights.nonzero(), weights.data, kinds)}, links)

    def test_full_matrix_is_small(self):
        n = len(self.mind.names)
        full = {(a, b): (7, 1) for a in range(n) for b in range(matrix.LINKS_MOST + 5)}
        self.assertLess(len(matrix.pack(n, full)), 2e6)

    def test_rust_is_scipy(self):
        """The same thoughts with and without the library, with and without AVX-512"""
        if not sparse.LIB:
            self.skipTest("sparse_rust is not built")
        fast, r = self.mind.matrix, Rng(4)
        slow = sparse.Matrix(fast.weights, fast.left, fast.right, library=False)
        part = [sparse.Matrix(fast.weights[:, :77], fast.left, fast.right[:77], library) for library in (True, False)]    # not square
        n, library = len(self.mind.names), sparse.LIB
        try:
            for avx512 in (True, False):
                fast.avx512(avx512)
                for shape in ((n,), (n, 1), (n, 3), (n, 70)):
                    x = sparse.normal(r, int(np.prod(shape))).reshape(shape)
                    for a, b in ((fast @ x, slow @ x), (fast.diffuse(x, .3, 5), slow.diffuse(x, .3, 5)), (fast.octaves(x, 4), slow.octaves(x, 4)),
                                 (fast.T @ x, slow @ x), (part[0] @ x[:77], part[1] @ x[:77]), (part[0].T @ x, part[1].T @ x)):
                        self.assertEqual((a.shape, a.dtype), (b.shape, b.dtype))
                        np.testing.assert_allclose(a, b, atol=3e-6 * abs(b).max())
            fast.avx512(True)
            with self.assertRaises(ValueError):
                fast @ np.ones(n - 1, np.float32)
            for count in (1, 2, 7, 1000):
                a, b = Rng(5), Rng(5)
                x = sparse.normal(a, count)
                sparse.LIB = None
                np.testing.assert_allclose(x, sparse.normal(b, count), rtol=1e-6)
                sparse.LIB = library
                self.assertEqual(a.s, b.s)
        finally:
            sparse.LIB = library
            fast.avx512(True)

    def test_activations(self):
        x = self.mind.think([self.mind.find("clock")], Rng(1), 1.0)
        self.assertEqual(x.dtype, np.float32)
        self.assertTrue(np.isfinite(x).all())
        self.assertLess(abs(spl.eigsh(self.mind.S, k=1, return_eigenvectors=False)[0]), 1.0001)
        np.testing.assert_array_equal(x, self.mind.think([self.mind.find("clock")], Rng(1), 1.0))

    def test_thoughts_depend_on_the_start(self):
        """With the same noise, different starts must bring different things to mind, and what they bring must be near the start"""
        starts = [[self.mind.find(w) for w in pair] for pair in (("memory", "grief"), ("galaxy", "city"), ("clock", "ocean"), ("bread", "war"), ("robot", "garden"))]
        near = []
        for s in starts:
            start = np.zeros(len(self.mind.names), np.float32)
            start[s] = 1
            near.append(np.argsort(np.argsort(-self.mind.diffuse(start))) / len(start))
        for wild in (0, .5, 1):
            ranks, shared = [], []                                  # one train of thought may go far astray, about one of 15 does at wild = 1: so several seeds
            for seed in range(1, 17 if wild else 2):
                found = [self.mind.surprises(s, self.mind.think(s, Rng(seed), wild), 10) for s in starts]
                shared.append([len(set(a) & set(b)) for n, a in enumerate(found) for b in found[:n]])
                ranks.append([np.median(near[n][a]) for n, a in enumerate(found)])
            # at wild = 1 the noise is sometimes stronger than the start, and single pairs share 4 or 5 of their 10: there the limit is for all pairs together
            self.assertTrue((np.median(shared, 0 if wild < 1 else None) < 4).all(), (wild, shared))
            self.assertTrue((np.median(ranks, 0) < 1 / 5).all(), (wild, ranks))
            self.assertLess(np.median(ranks), 1 / 10, wild)

    def test_noise_does_not_favor_hubs(self):
        """The noise has about the same power at the concepts with the most and with the fewest links, so no word comes up whatever the start is"""
        r, order = Rng(3), np.asarray(abs(self.mind.weights).sum(0)).ravel().argsort()
        power = np.mean([self.mind.pink(r) ** 2 for _ in range(30)], axis=0)
        tenth = len(order) // 10
        self.assertLess(power[order[-tenth:]].mean() / power[order[:tenth]].mean(), 1.5)

    def test_shapes_are_what_they_are_called(self):
        """For a sign that it does not want to show, avara takes a form by chance: such concepts are not offered"""
        import pictures  # noqa: F401  (first: symbols and its forms import each other)
        import symbols
        for name in associate.read_drawable() - {""}:
            if name.replace(" ", "_") not in {**symbols.DRAWN, **symbols.forms.FORMS, **symbols.forms.SKY}:
                own = set(symbols.named(name))
                for seed in range(3):
                    kind, sign = symbols.find(name, Rng(seed))
                    self.assertTrue(kind == "glyph" and tuple(sign) in own, name)

    def test_scene_of_two_starts(self):
        """Both starts are in the picture, or something for them; no shape twice"""
        can, find = associate.read_drawable(), self.mind.find
        self.assertFalse(can & {"suit", "lighthouse", "carpet"})          # avara has signs of these names that show something else
        shapes = associate.scene_of(self.mind, [find("robot"), find("garden")], find("scarf"), can)["with"]["shapes"]
        self.assertEqual((shapes[:2], len(set(shapes)), shapes[2] in can), (["robot", "scarf"], 3, True))

    def test_aliases(self):
        """Each leads to a concept and hides none; the endings do not take a word away from the concept that it means"""
        names, _, _ = matrix.read_concepts()
        find = matrix.Finder(names)
        for line in open(matrix.path("aliases.txt"), encoding="utf-8"):
            if " = " in line and line[0] != "#":
                word, concept = line.strip().split(" = ")
                self.assertNotIn(word, find.index)
                self.assertEqual(names[find(word)], concept)
        self.assertEqual(names[find("stripes")], "stripe")

    def test_opposite_is_negative(self):
        order, chaos = self.mind.find("order"), self.mind.find("chaos")
        self.assertLess(self.mind.weights[order, chaos], 0)

    def test_every_concept_can_think(self):
        r = Rng(5)
        for _ in range(60):
            i = r.below(len(self.mind.names))
            self.assertTrue(self.mind.surprises([i], self.mind.think([i], r, .5), 4), self.mind.names[i])

    def test_scene_is_valid_in_avara(self):
        import pictures
        for a, b in (("clock", "sunflower"), ("whale", "airship")):
            s = self.mind.scene(self.mind.find(a), self.mind.find(b))
            self.assertEqual(pictures.PICTURES[s["picture"]].wrong(s["with"]), [])

    def test_reading_of_answers(self):
        text = "Here:\n- **umbrella** | looks: mushroom, dome | moves: open | sounds: | feels: calm, umbrella | nonsense: x\nkite | looks: a\nother | looks: b | moves: c | feels: d"
        rows = ask.read_links(text, {"umbrella", "kite"})
        self.assertEqual(rows, [dict(concept="umbrella", links=dict(looks=["mushroom", "dome"], moves=["open"], feels=["calm"]))])


    def test_a_sparse_answer_counts_if_it_is_whole(self):
        whole = "grief | looks: | moves: sink | sounds: | causes: tears | feels: | like: | opposite:"
        self.assertEqual(ask.read_links(whole, {"grief"}), [dict(concept="grief", links=dict(moves=["sink"], causes=["tears"]))])
        self.assertEqual(ask.read_links("grief | looks: rain | moves: sink", {"grief"}), [])
        self.assertEqual(ask.read_links("grief | looks: | moves: | sounds: | causes: | feels: | like: | opposite:", {"grief"}), [])

    def test_old_pairs_do_not_hide_new_ones(self):
        class Small:
            names = [f"c{n}" for n in range(14)]
            families = {n: {n} for n in names}
            weights, rare = sp.csr_matrix((14, 14), dtype=np.int8), np.ones(14, np.float32)

            def diffuse(self, start):
                x = np.zeros_like(start)
                x[1:, 0] = np.arange(13, 0, -1)              # c0 has 13 others, c13 is the weakest
                return x

            def whiten(self, x, amount):
                return x
        asked = {("c0", f"c{n}") for n in range(1, 13)}
        self.assertEqual(ask.expected(Small(), 10, asked, Rng(1)), [("c0", "c13")])
        self.assertEqual(len(ask.expected(Small(), 100, set(), Rng(1))), 12)

    def test_no_question_is_no_question(self):
        real, asked, known = (ask.ask, ask.keep, matrix.build, ask.answers), [], ask.answers()
        some = next(r["concept"] for r in known if "links" in r)      # all have been asked by now: this one is asked again
        ask.ask, ask.keep, matrix.build = lambda text: asked.append(text) or "1: 0", lambda rows: None, lambda: None
        ask.answers = lambda: [r for r in known if r.get("concept") != some]
        try:
            for step in (ask.links, ask.judge):
                for most in (0, 1):
                    asked.clear()
                    step(most)
                    self.assertEqual(len(asked), most)
        finally:
            ask.ask, ask.keep, matrix.build, ask.answers = real

    def test_order_of_concepts_counts(self):
        names = list(self.mind.names)
        names[0], names[1] = names[1], names[0]
        self.assertNotEqual(matrix.fingerprint(names), matrix.fingerprint(self.mind.names))

    def test_seeds_in_a_text(self):
        for name in ("x-ray", "yo-yo", "needle in a haystack", "jack-in-the-box"):
            self.assertEqual(associate.seeds_in(self.mind, f"It is like {name}."), [self.mind.names.index(name)], name)
        self.assertEqual(associate.seeds_in(self.mind, "the mushroom-knight"), [self.mind.find("mushroom"), self.mind.find("knight")])

    def test_the_only_drawable_one_is_found_far_down(self):
        seed = self.mind.find("clock")
        x = np.linspace(2, 1, len(self.mind.names), dtype=np.float32)
        near = {seed, *self.mind.weights[seed].indices, *self.mind.weights[:, seed].nonzero()[0]}
        far = next(i for i in range(3000, len(x)) if i not in near and not self.mind.families[self.mind.names[i]] & self.mind.families["clock"] and "clock" not in self.mind.names[i])
        self.assertEqual(self.mind.surprises([seed], x, 1, {self.mind.names[far]}), [far])


if __name__ == "__main__":
    unittest.main()
