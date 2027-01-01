"""The causality matrix: what each concept does to every other concept on the list.

  python3 idea_generator/causality.py             builds causality.bin
  python3 idea_generator/causality.py what fire   what fire does, strongest first
  python3 idea_generator/causality.py stats       coverage, size, and the relation spread
  python3 idea_generator/causality.py net         net = helps / (hinders + C), a sharpness-tuned opinion score
  python3 idea_generator/causality.py test        round-trips the packed matrix

Each edge is (target, kind, strength). The kind says what the relation is and whether it helps or hinders;
the strength is 1..7, how strong it is. The kinds, in two families:

  helps                                   hinders
  causes     A brings B about            blocks     A stops B from happening
  enables    A makes B possible/likely   hinders    A makes B harder or less likely
  speeds     A makes B faster or more    slows      A makes B happen more slowly
  catalyzes  A prompts B, unspent

Only `causes` chains: if A causes B and B causes C then A causes C, more weakly. The helps/kinds do not chain,
so a "blocks" never mutates into a false "causes" further down. Chained edges are marked as derived in the file,
and `load(direct=True)` leaves them out: a trace over n steps (chains.py) needs the direct ones alone. The matrix is sparse and small; the concept
order is the one in concepts.txt, so indices line up with associations.bin.
"""
import argparse
import json
import os
import re
import sys

import numpy as np
import scipy.sparse as sp

import matrix

HERE = os.path.dirname(os.path.abspath(__file__))
MAGIC = b"CAUSE3\0\0"
CAUSE_MOST = 120              # at most this many relations one concept has, so the file stays bounded
CHAIN_DECAY = 0.5             # a cause of a cause is worth half as much, rounded
MIN_CHAIN = 2                 # a chained causes edge below this strength is dropped

KINDS = ["causes", "enables", "speeds", "catalyzes", "blocks", "hinders", "slows"]
KIND_ID = {k: i for i, k in enumerate(KINDS)}
NEGATIVE = {"blocks", "hinders", "slows"}
DERIVED = 8                   # the bit of a chained edge in the relation byte; the 7 kinds need the 3 bits below it
NEG_IDS = frozenset(KIND_ID[k] for k in NEGATIVE)


def path(name):
    return os.path.join(HERE, name)


# ---------------------------------------------------------------- sources

def parse_target(spec):
    """'smoke: 7' -> ('smoke', 'causes', 7);  'rain: speeds 4' -> ('rain', 'speeds', 4);  'ice: blocks' -> 6"""
    spec = spec.strip()
    if ":" in spec:
        text, _, rest = spec.partition(":")
    else:
        text, rest = spec, ""
    tokens = rest.split()
    kind, strength = "causes", 6
    if tokens:
        if tokens[-1].isdigit():
            strength = int(tokens.pop())
        if tokens and tokens[0] in KIND_ID:
            kind = tokens.pop(0)
        if tokens:                                   # something we did not understand; keep the text, default kind
            text = text + " " + " ".join(tokens)
    strength = max(1, min(7, strength))
    return text.strip(), kind, strength


def read_causes(names, find):
    """{(from, to): (kind_id, strength)} from causes.txt; reports targets that are no concepts"""
    edges, lost = {}, {}
    if not os.path.exists(path("causes.txt")):
        return edges, lost
    for line in open(path("causes.txt"), encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        m = re.fullmatch(r"(.+?)\s*->\s*(.+)", line)
        if not m:
            continue
        a = find(m[1])
        if a is None:
            lost[m[1].strip()] = lost.get(m[1].strip(), 0) + 1
            continue
        for spec in m[2].split(","):
            if not spec.strip():
                continue
            text, kind, strength = parse_target(spec)
            b = find(text)
            if b is None:
                lost[text] = lost.get(text, 0) + 1
            elif b != a:
                put(edges, a, b, kind, strength)
    return edges, lost


def put(edges, a, b, kind, strength):
    """Keep the strongest relation between a pair; a first source wins a tie"""
    cur = edges.get((a, b))
    if cur is None or strength > cur[1]:
        edges[a, b] = (KIND_ID[kind], strength)


def read_mined(names, find):
    """{(from, to): (causes, strength)} from the local model's causes, graded 6, 5, 4 by the order given"""
    edges = {}
    if not os.path.exists(path("answers.jsonl")):
        return edges
    for line in open(path("answers.jsonl"), encoding="utf-8"):
        row = json.loads(line)
        a = find.index.get(row["concept"])
        if a is None or "to" in row:
            continue
        for place, word in enumerate(matrix.meant("causes", row.get("links", {}).get("causes", []))[:3]):
            b = find(word)
            if b is not None and b != a:
                put(edges, a, b, "causes", 6 - place)
    return edges


def chain(direct, hops=2):
    """A cause of a cause causes too, more weakly: chains of up to `hops` direct links. Only `causes` chains; the other kinds stay direct.
    Each round adds one direct link. What falls below MIN_CHAIN is dropped, and a direct edge is never replaced."""
    cause = KIND_ID["causes"]
    out, adj = dict(direct), {}
    for (a, b), (k, w) in direct.items():
        if k == cause:
            adj.setdefault(a, []).append((b, w))
    layer = {pair: w for pair, (k, w) in direct.items() if k == cause}
    for _ in range(hops - 1):
        longer = {}
        for (a, b), w in layer.items():
            for c, v in adj.get(b, ()):
                strength = int(round(min(w, v) * CHAIN_DECAY))
                if c != a and strength >= MIN_CHAIN and strength > longer.get((a, c), 0):
                    longer[a, c] = strength
        for pair, w in longer.items():
            if pair not in direct and (pair not in out or w > out[pair][1]):
                out[pair] = (cause, w)
        layer = longer
    return out


# ---------------------------------------------------------------- pack / unpack

def pack(count, edges, direct=None):
    """CSR with 16-bit targets and one relation byte per edge: 3 bits kind, 1 bit derived, 4 bits strength. All count as direct if `direct` is not given"""
    rows = [[] for _ in range(count)]
    for (a, b), (k, w) in edges.items():
        rows[a].append((b, k | (DERIVED if direct is not None and (a, b) not in direct else 0), w))
    indptr, indices, rel = [0], [], []
    for row in rows:
        row.sort(key=lambda t: (-t[2], t[0]))          # strongest first, then by index: deterministic
        for b, k, w in row[:CAUSE_MOST]:
            indices.append(b)
            rel.append((k & 15) | ((w & 15) << 4))
        indptr.append(len(indices))
    head = MAGIC + np.array([count, len(indices)], "<u4").tobytes()
    return (head + np.array(indptr, "<u4").tobytes()
            + np.array(indices, "<u2").tobytes() + np.array(rel, np.uint8).tobytes())


def unpack(data, direct=False):
    """(signed-strength csr, kind csr) sharing one sparsity structure; strength is negative for hinders kinds. direct: without the derived edges"""
    assert data[:8] == MAGIC, "causality.bin has another format: run causality.py"
    count, nnz = np.frombuffer(data, "<u4", 2, 8)
    indptr = np.frombuffer(data, "<u4", count + 1, 16)
    indices = np.frombuffer(data, "<u2", nnz, 16 + 4 * (count + 1))
    rel = np.frombuffer(data, np.uint8, nnz, 16 + 4 * (count + 1) + 2 * nnz)
    if direct:
        stay = (rel & DERIVED) == 0
        indptr = np.concatenate([[0], np.cumsum(stay)])[indptr]
        indices, rel = indices[stay], rel[stay]
    kinds = (rel & 7).astype(np.int8)
    strength = (rel >> 4).astype(np.int8)
    signed = np.where(np.isin(kinds, list(NEG_IDS)), -strength, strength)
    S = sp.csr_matrix((signed, indices.astype(np.int32), indptr), shape=(count, count))
    K = sp.csr_matrix((kinds, indices.astype(np.int32), indptr), shape=(count, count))
    return S, K


def load(names=None, direct=False):
    """([concept], signed-strength csr, kind csr), with direct=True without the chained edges; (None, None, None) if causality.bin is missing or stale"""
    if names is None:
        names, _, _ = matrix.read_concepts()
    if not os.path.exists(path("causality.bin")):
        return None, None, None
    data = open(path("causality.bin"), "rb").read()
    if not data.endswith(matrix.fingerprint(names)) or data[:8] != MAGIC:
        return None, None, None
    S, K = unpack(data[:-16], direct)
    return names, S, K


def normalize(S):
    """Layer and batch normalization of the causal matrix, the way associate.Mind normalizes associations.

    Layer: each concept's outgoing influence is divided by the square root of its out-degree, so a
    concept that causes many things does not shout louder than one that causes few. Batch: each
    target's incoming influence is divided by the square root of its in-degree, so a target that
    everything causes is not a magnet. Together they keep the causal signal entropic — spread over
    the concepts and well-conditioned, instead of collapsed onto a few hubs."""
    S = S.astype(np.float32)
    mag = np.abs(S)
    out = np.asarray(mag.sum(axis=1)).ravel()
    inc = np.asarray(mag.sum(axis=0)).ravel()
    return (sp.diags((1.0 / np.sqrt(out + 1.0)).astype(np.float32))
            @ S
            @ sp.diags((1.0 / np.sqrt(inc + 1.0)).astype(np.float32))).tocsr()


# ---------------------------------------------------------------- build

def build(hops=2, quiet=False):
    names, families, groups = matrix.read_concepts()
    find = matrix.Finder(names)
    curated, lost = read_causes(names, find)
    mined = read_mined(names, find)
    direct = dict(mined)
    for (a, b), (k, w) in curated.items():            # by hand is the strongest source; it wins ties
        cur = direct.get((a, b))
        if cur is None or w >= cur[1]:
            direct[a, b] = (k, w)
    edges = chain(direct, hops) if hops > 1 else dict(direct)

    rows = {}
    for (a, b), kv in edges.items():
        rows.setdefault(a, []).append((b, kv))
    final = {}
    for a, row in rows.items():
        row.sort(key=lambda t: (-t[1][1], t[0]))
        for b, kv in row[:CAUSE_MOST]:
            final[a, b] = kv

    data = pack(len(names), final, direct) + matrix.fingerprint(names)
    with open(path("causality.bin.new"), "wb") as f:
        f.write(data)
    os.replace(path("causality.bin.new"), path("causality.bin"))

    S, K = unpack(data[:-16])
    n_src = int((np.diff(S.indptr) > 0).sum())
    n_direct = sum(1 for e in final if e in direct)
    if not quiet:
        print(f"{len(names)} concepts, {S.nnz} causal edges over {n_src} sources "
              f"({n_direct} direct — {len(curated)} by hand, {len(mined)} mined — and {S.nnz - n_direct} chained), "
              f"{len(data) / 1e6:.2f} MB; at most {len(names) * CAUSE_MOST * 2.5 / 1e6:.2f} MB")
        spread = {}
        for k in K.data:
            spread[k] = spread.get(k, 0) + 1
        print("relations: " + ", ".join(f"{KINDS[k]}:{spread.get(k, 0)}" for k in range(len(KINDS))))
        if lost:
            print(f"{len(lost)} targets in causes.txt are no concepts; the most frequent:",
                  sorted(lost, key=lambda k: -lost[k])[:20])
    return names, S, K


# ---------------------------------------------------------------- reports

def what(concept, top=30):
    names, S, K = load()
    if S is None:
        raise SystemExit("no causality.bin for this concepts.txt: run python3 idea_generator/causality.py")
    a = matrix.Finder(names)(concept)
    if a is None:
        raise SystemExit(f"'{concept}' is no concept")
    srow, krow = S[a].tocoo(), K[a].tocoo()
    order = np.argsort(-np.abs(srow.data))
    near = set(load(names, direct=True)[1][a].indices)
    print(f"{names[a]}:")
    for i in order[:top]:
        kind = KINDS[int(krow.data[i])]
        mark = "-" if kind in NEGATIVE else "+"
        print(f"  {mark}{abs(int(srow.data[i]))}  {kind:9}  {names[srow.col[i]]}{'' if srow.col[i] in near else '   (derived)'}")
    if not len(srow.data):
        print("  (nothing on the list)")


def stats():
    names, S, K = load()
    if S is None:
        raise SystemExit("no causality.bin for this concepts.txt: run python3 idea_generator/causality.py")
    deg = np.diff(S.indptr)
    print(f"{len(names)} concepts, {S.nnz} edges, {os.path.getsize(path('causality.bin')) / 1e6:.2f} MB")
    print(f"concepts that relate to something: {(deg > 0).sum()} ({(deg > 0).mean():.0%}); "
          f"average {deg[deg > 0].mean():.1f}, most {deg.max()} ({names[int(deg.argmax())]})")
    spread = {}
    for k in K.data:
        spread[k] = spread.get(k, 0) + 1
    print("relations: " + ", ".join(f"{KINDS[k]}:{spread.get(k, 0)}" for k in range(len(KINDS))))
    neg = sum(v for k, v in spread.items() if k in NEG_IDS)
    print(f"negative (hinder) edges: {neg} ({neg / S.nnz:.0%}); positive: {S.nnz - neg}")


def net(C=0.001, top=15, concept=None):
    """net = helps / (hinders + C), over each concept's outgoing relations on the layer+batch
    normalized matrix, so the signal is entropic: spread over the concepts, not owned by a few hubs.

    helps = causes+enables+speeds+catalyzes (positive in the matrix); hinders = blocks+hinders+slows.
    C is the smoothing: small C keeps opinions sharp (a concept that blocks nothing soars), large C mutes them.
    A negative C is allowed but inverts the score for concepts that block nothing."""
    names, S, K = load()
    if S is None:
        raise SystemExit("no causality.bin for this concepts.txt: run python3 idea_generator/causality.py")
    find = matrix.Finder(names)
    n = len(names)
    Sn = normalize(S)                                   # the entropic signal: layer + batch normalized
    helps = np.zeros(n)
    hinders = np.zeros(n)
    for a in range(n):
        d = Sn.data[Sn.indptr[a]:Sn.indptr[a + 1]]
        helps[a] = d[d > 0].sum()
        hinders[a] = -d[d < 0].sum()
    score = helps / (hinders + C)

    if concept:
        a = find(concept)
        if a is None:
            raise SystemExit(f"'{concept}' is no concept")
        print(f"{names[a]}   helps {helps[a]:.3f} / (hinders {hinders[a]:.3f} + {C})   =   net {score[a]:.2f}")
        srow, krow = S[a].tocoo(), K[a].tocoo()
        pos = sorted(((abs(int(srow.data[i])), KINDS[int(krow.data[i])], names[srow.col[i]])
                      for i in range(len(srow.data)) if srow.data[i] > 0), reverse=True)
        neg = sorted(((abs(int(srow.data[i])), KINDS[int(krow.data[i])], names[srow.col[i]])
                      for i in range(len(srow.data)) if srow.data[i] < 0), reverse=True)
        print(f"  helps ({len(pos)}):")
        for w, k, t in pos[:top]:
            print(f"    +{w:<2} {k:9} {t}")
        print(f"  hinders ({len(neg)}):")
        for w, k, t in neg[:top]:
            print(f"    -{w:<2} {k:9} {t}")
        if not neg:
            print("    (nothing)")
    else:
        order = np.argsort(-score)
        print(f"net = helps / (hinders + {C}) on the layer+batch normalized matrix    "
              f"helps = causes+enables+speeds+catalyzes, hinders = blocks+hinders+slows")
        print("sharpest opinions (most productive / enabling):")
        for a in order[:top]:
            print(f"  net {score[a]:10.2f}   helps {helps[a]:7.3f}   hinders {hinders[a]:6.3f}   {names[a]}")
        hind = np.argsort(-hinders)
        print("most obstructive (by hinders):")
        shown = 0
        for a in hind:
            if hinders[a] == 0 or shown >= top:
                break
            print(f"  hinders {hinders[a]:6.3f}   net {score[a]:10.2f}   {names[a]}")
            shown += 1


def test():
    names, _, _ = matrix.read_concepts()
    edges = {(0, 1): (0, 7), (0, 2): (4, 5), (1, 2): (2, 3), (2, 3): (6, 1), (3, 0): (1, 6), (5, 4): (3, 2)}
    S, K = unpack(pack(len(names), edges))
    for (a, b), (k, w) in edges.items():
        assert K[a, b] == k, f"{a}->{b}: kind {k} packed as {K[a, b]}"
        want = -w if k in NEG_IDS else w
        assert S[a, b] == want, f"{a}->{b}: strength {w} packed as {S[a, b]}"
    assert S.nnz == len(edges)
    S, K = unpack(pack(len(names), edges, {(0, 1), (2, 3), (3, 0)}), direct=True)
    assert S.nnz == 3 and S[0, 1] == 7 and S[2, 3] == -1 and S[3, 0] == 6 and K[3, 0] == 1
    # a row of causes: each further step is one link longer, and weak ones end
    line = {(n, n + 1): (0, 7) for n in range(6)}
    assert set(chain(line, 1)) == set(line)
    assert {b - a for a, b in chain(line, 2)} == {1, 2} and chain(line, 2)[0, 2] == (0, 4)
    assert {b - a for a, b in chain(line, 6)} == {1, 2, 3} and chain(line, 6)[0, 3] == (0, 2)     # 7, 4, 2, then 1: dropped
    assert chain({(0, 1): (4, 7), (1, 2): (0, 7)}, 3).keys() == {(0, 1), (1, 2)}                  # blocks does not chain
    assert chain({(0, 1): (0, 7), (1, 2): (0, 7), (0, 2): (0, 1)}, 2)[0, 2] == (0, 1)             # a direct edge stays
    print("round-trip ok;", len(edges), "edges survive packing; chains all right")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="build", choices=["build", "what", "stats", "net", "test"])
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--no-chains", action="store_true")
    ap.add_argument("--hops", type=int, default=2)
    ap.add_argument("--c", type=float, default=0.001, help="smoothing constant for the net score; small = sharp")
    args = ap.parse_args()
    if args.cmd == "build":
        build(hops=1 if args.no_chains else args.hops)
    elif args.cmd == "what":
        what(args.arg or "")
    elif args.cmd == "stats":
        stats()
    elif args.cmd == "net":
        net(C=args.c, concept=args.arg)
    else:
        test()
