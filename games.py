"""The picture "game": thinking games as analogies. Each is played by its real rules, and what is shown as a number is calculated.

  python3 games.py        tests the rules: the chess moves are legal and end in mate, the ladder ends in a capture, the chances are counted
"""
import functools
import itertools
import math

import cairo
import numpy as np

import symbols
from pictures import Picture
from rng import Rng
from stage import step, window

TAU = 2 * math.pi


def shuffled(r, some):
    some = list(some)
    for i in range(len(some) - 1, 0, -1):
        j = r.below(i + 1)
        some[i], some[j] = some[j], some[i]
    return some


# ------------------------------------------------------------------ chess
# Morphy against the Duke of Brunswick and Count Isouard, Paris 1858 ("the Opera Game"): White gives the queen, and mates
OPERA = ("e2e4 e7e5 g1f3 d7d6 d2d4 c8g4 d4e5 g4f3 d1f3 d6e5 f1c4 g8f6 f3b3 d8e7 b1c3 c7c6 c1g5 b7b5 c3b5 c6b5 c4b5 b8d7 e1c1 a8d8 d1d7 d8d7 h1d1 e7e6 b5d7 f6d7 b3b8 d7b8 d1d8").split()


def start_board():
    board = {}
    for x, k in enumerate("rnbqkbnr"):
        board[x, 0], board[x, 1], board[x, 6], board[x, 7] = k.upper(), "P", "p", k
    return board


def square(s):
    return "abcdefgh".index(s[0]), int(s[1]) - 1


def moved(board, m):
    """The board after a move such as e2e4; castling moves the rook, too"""
    a, b = square(m[:2]), square(m[2:4])
    out = dict(board)
    k = out.pop(a)
    out[b] = k
    if k in "Kk" and abs(a[0] - b[0]) == 2:
        rook = (0 if b[0] == 2 else 7, a[1])
        out[(3 if b[0] == 2 else 5, a[1])] = out.pop(rook)
    return out


def reaches(board, a, b):
    """Can the piece on a go to b, by its way of moving? (without: does its king stand in check then; castling; en passant)"""
    k, target = board[a], board.get(b)
    if a == b or target and target.isupper() == k.isupper():
        return False
    dx, dy = b[0] - a[0], b[1] - a[1]
    kind = k.lower()
    if kind == "n":
        return sorted((abs(dx), abs(dy))) == [1, 2]
    if kind == "k":
        return max(abs(dx), abs(dy)) == 1
    if kind == "p":
        way = 1 if k.isupper() else -1
        if dx == 0:
            return not target and (dy == way or dy == 2 * way and a[1] == (1 if way > 0 else 6) and (a[0], a[1] + way) not in board)
        return abs(dx) == 1 and dy == way and target is not None
    straight, diagonal = dx == 0 or dy == 0, abs(dx) == abs(dy)
    if not (straight and kind in "rq" or diagonal and kind in "bq"):
        return False
    n = max(abs(dx), abs(dy))
    return all((a[0] + dx // n * q, a[1] + dy // n * q) not in board for q in range(1, n))


def in_check(board, white):
    king = next(p for p, k in board.items() if k == ("K" if white else "k"))
    return any(k.isupper() != white and reaches(board, p, king) for p, k in board.items())


def any_move(board, white):
    """Is there a legal move? (without castling)"""
    for a, k in board.items():
        if k.isupper() == white:
            for b in itertools.product(range(8), range(8)):
                if reaches(board, a, b):
                    after = dict(board)
                    after[b] = after.pop(a)
                    if not in_check(after, white):
                        return True
    return False


@functools.lru_cache(4)
def tour(seed):
    """A knight visits every square once (Warnsdorff's rule: always to the square with the fewest ways on)"""
    r = Rng(seed)
    jumps = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]
    while True:
        at = (r.below(8), r.below(8))
        way, seen = [at], {at}
        ways = lambda p: [(p[0] + a, p[1] + b) for a, b in jumps if 0 <= p[0] + a < 8 and 0 <= p[1] + b < 8 and (p[0] + a, p[1] + b) not in seen]
        while some := ways(way[-1]):
            few = min(len(ways(q)) for q in some)
            some = [q for q in some if len(ways(q)) == few]
            way.append(some[r.below(len(some))])
            seen.add(way[-1])
        if len(way) == 64:
            return way


# ------------------------------------------------------------------ go
def group(board, p, n):
    """(the stones that hang together with p, their liberties)"""
    seen, free, todo = {p}, set(), [p]
    while todo:
        x, y = todo.pop()
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if not (0 <= q[0] < n and 0 <= q[1] < n):
                continue
            if q not in board:
                free.add(q)
            elif board[q] == board[p] and q not in seen:
                seen.add(q)
                todo.append(q)
    return seen, free


def play(board, p, color, n):
    """(the board after a stone, what it captured); None if it is not allowed"""
    if p in board:
        return None
    board, gone = {**board, p: color}, set()
    for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)):
        if board.get(q, color) != color:
            some, free = group(board, q, n)
            if not free:
                gone |= some
    board = {q: c for q, c in board.items() if q not in gone}
    return (board, gone) if group(board, p, n)[1] else None


@functools.lru_cache(2)
def ladder(n=13):
    """A white stone flees, Black keeps it in atari until the edge: [(place, color, captured)], by search"""
    board = {(3, 3): "w", (2, 3): "b", (3, 2): "b", (4, 2): "b"}
    first = [(p, c, set()) for p, c in board.items()]

    def chase(board, depth):
        """Black to move: the moves up to the capture, or None"""
        some, free = group(board, (3, 3), n)
        if len(free) == 1:
            p = next(iter(free))
            after = play(board, p, "b", n)
            return [(p, "b", after[1])] if after else None
        if len(free) != 2 or depth > 70:
            return None
        for p in sorted(free):
            after = play(board, p, "b", n)
            if not after or len(group(after[0], (3, 3), n)[1]) != 1 or len(group(after[0], p, n)[1]) < 2:
                continue
            q = next(iter(group(after[0], (3, 3), n)[1]))
            flee = play(after[0], q, "w", n)
            if not flee:
                continue
            if flee[1]:
                continue
            rest = chase(flee[0], depth + 1)
            if rest:
                return [(p, "b", set()), (q, "w", set())] + rest
        return None
    return first + chase(board, 0)


@functools.lru_cache(4)
def territory(seed, n=13, stones=44):
    """Two players who each take the place that gives the most influence: not a masters' game, but every move is allowed"""
    r = Rng(seed)
    board, out = {}, []
    y, x = np.mgrid[0:n, 0:n]
    edge = np.minimum(np.minimum(x, n - 1 - x), np.minimum(y, n - 1 - y))
    for k in range(stones):
        c, best = "bw"[k % 2], None
        own = field(board, n) * (1 if c == "b" else -1)
        for p in itertools.product(range(n), range(n)):
            if p in board or edge[p[1], p[0]] < (2 if k < 14 else 1):
                continue
            here = own[p[1], p[0]]
            near = min((abs(p[0] - q[0]) + abs(p[1] - q[1]) for q in board), default=9)
            worth = -abs(here + .15) * 1.4 - .5 * (near < (4 if k < 10 else 2)) - .10 * abs(int(edge[p[1], p[0]]) - 3) + .35 * r.uniform(0, 1)
            if best is None or worth > best[0]:
                after = play(board, p, c, n)
                if after:
                    best = worth, p, after
        board = best[2][0]
        out.append((best[1], c, best[2][1]))
    return out


def field(board, n):
    """The influence of the stones at each place: Black above 0, White below"""
    y, x = np.mgrid[0:n, 0:n]
    out = np.zeros((n, n))
    for (a, b), c in board.items():
        out += (1 if c == "b" else -1) * np.exp(-np.hypot(x - a, y - b) / 1.7)
    return np.tanh(1.3 * out)


# ------------------------------------------------------------------ poker
def worth(cards):
    """The value of five cards, to compare; a card is (2 .. 14, suit)"""
    ranks = sorted((c[0] for c in cards), reverse=True)
    count = sorted(((ranks.count(q), q) for q in set(ranks)), reverse=True)
    flush = len({c[1] for c in cards}) == 1
    straight = len(count) == 5 and (ranks[0] - ranks[4] == 4 or ranks == [14, 5, 4, 3, 2])
    high = 5 if ranks == [14, 5, 4, 3, 2] else ranks[0]
    shape = tuple(n for n, _ in count)
    kind = 8 if flush and straight else 7 if shape == (4, 1) else 6 if shape == (3, 2) else 5 if flush else 4 if straight else 3 if shape == (3, 1, 1) else 2 if shape == (2, 2, 1) else 1 if shape == (2, 1, 1, 1) else 0
    return (kind, high) if straight else (kind, *(q for _, q in count))


NAMES = ["high card", "a pair", "two pairs", "three of a kind", "a straight", "a flush", "a full house", "four of a kind", "a straight flush"]


def best(cards):
    return max(worth(c) for c in itertools.combinations(cards, 5))


HANDS = [(14, 0), (13, 0)], [(12, 1), (12, 2)]               # ace and king of spades; queens of hearts and diamonds
TABLE = [(2, 0), (7, 0), (12, 3), (9, 1), (4, 0)]            # the queens get their third, and in the end the spades their fifth


@functools.lru_cache(8)
def chance(shown):
    """The first hand's chance to win when so many cards lie open: all possible ends counted (before the flop: 1500 drawn at random)"""
    known = HANDS[0] + HANDS[1] + TABLE[:shown]
    rest = [c for c in itertools.product(range(2, 15), range(4)) if c not in known]
    if shown == 0:
        r = Rng(52)
        ends = [shuffled(r, rest)[:5] for _ in range(1500)]
    else:
        ends = itertools.combinations(rest, 5 - shown)
    won = n = 0
    for e in ends:
        table = TABLE[:shown] + list(e)
        a, b = best(HANDS[0] + table), best(HANDS[1] + table)
        won, n = won + (1 if a > b else .5 if a == b else 0), n + 1
    return won / n


# ------------------------------------------------------------------ solitaire, sudoku, hanoi
@functools.lru_cache(4)
def patience(seed):
    """A deal of seven columns that comes out: found backwards. (columns, the order in which the cards go to the four piles)"""
    r = Rng(seed)
    left, columns, order = [13] * 4, [[] for _ in range(7)], []
    while any(left):                                         # backwards: the last card that went up comes down first
        s = shuffled(r, [q for q in range(4) if left[q]])[0]
        j = shuffled(r, [q for q in range(7) if len(columns[q]) < 9])[0]
        columns[j].append((left[s], s))
        order.append((left[s], s))
        left[s] -= 1
    return columns, order[::-1]


def singles(grid):
    """Solves a sudoku by single candidates only: [(row, column, digit)], or None if that is not enough"""
    grid, out = dict(grid), []
    can = lambda p: set(range(1, 10)) - {grid[q] for q in peers(p) if q in grid}
    while len(grid) < 81:
        for p in itertools.product(range(9), range(9)):
            if p in grid:
                continue
            c = can(p)
            if not c:
                return None
            if len(c) == 1:
                break
        else:
            return None
        grid[p] = c.pop()
        out.append((*p, grid[p]))
    return out


@functools.lru_cache(100)
def peers(p):
    a, b = p
    return {(a, k) for k in range(9)} | {(k, b) for k in range(9)} | {(a // 3 * 3 + i, b // 3 * 3 + j) for i in range(3) for j in range(3)} - {p}


@functools.lru_cache(4)
def sudoku(seed):
    """(what is given, the steps to the end): a full grid with its digits mixed, from which cells are taken while it can still be solved by simple reasoning"""
    r = Rng(seed)
    digits = shuffled(r, range(1, 10))
    rows = [3 * a + b for a in shuffled(r, range(3)) for b in shuffled(r, range(3))]
    columns = [3 * a + b for a in shuffled(r, range(3)) for b in shuffled(r, range(3))]
    grid = {(i, j): digits[(3 * (a % 3) + a // 3 + b) % 9] for i, a in enumerate(rows) for j, b in enumerate(columns)}
    steps = []
    for p in shuffled(r, list(grid)):
        if len(grid) <= 34:
            break
        d = grid.pop(p)
        q = singles({**grid})
        if q is None:
            grid[p] = d
        else:
            steps = q
    return grid, steps


def hanoi(n, a=0, b=2):
    return [] if n == 0 else hanoi(n - 1, a, 3 - a - b) + [(a, b)] + hanoi(n - 1, 3 - a - b, b)


# ------------------------------------------------------------------ the picture
class Game(Picture):
    """A thinking game that plays itself by its real rules: chess, go, poker, solitaire, dominoes, sudoku or the tower of Hanoi"""
    about = ("strategy, decisions, plans, risk, competition, patience, how AI learned to play. what: chess_sacrifice (giving up the queen to win: a short loss for a larger aim), knights_tour (one path through everything), "
             "go_ladder (a chase whose end was decided long before), go_territory (influence and balance, many small steps), poker (deciding without knowing everything; chance), solitaire (order out of a mixed deck, patience), "
             "dominoes (each one is 1.5 times larger: a small cause, a large effect), sudoku (each answer makes the next one possible), hanoi (a large task made of smaller ones; doubling)")
    options = dict(what="chess_sacrifice", names=True)
    seconds, weather, title = 16.0, None, ""
    WHATS = ["chess_sacrifice", "knights_tour", "go_ladder", "go_territory", "poker", "solitaire", "dominoes", "sudoku", "hanoi"]

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("what", "chess_sacrifice") not in cls.WHATS:
            out.append(f"game: 'what' is one of {', '.join(cls.WHATS)}")
        return out

    def make(self, r):
        self.seed = r.below(1 << 30)

    def draw(self, v, t, u):
        self.v, self.t, self.a = v, t, step(t, 0, 1.2)
        getattr(self, self.what)()

    def beats(self, n, first=1.8, least=.05, most=1.5):
        """(how many of n moves are made, how far the present one is, s for each); the moves end 2 s before the scene does"""
        each = min(most, max(least, (self.seconds - first - 2.2) / max(1, n)))
        q = max(0.0, (self.t - first) / each)
        k = min(n, int(q))
        return k, (step(q - k, 0, .62) if k < n else 0.0), each

    def flash(self, k, each, first=1.8, long=.35):
        """The light of the move that was made last"""
        return math.exp(-max(0, self.t - first - k * each) / long) if k else 0.0

    # -------------------------------- chess
    def white(self):
        return self.v.pal.mix("light" if self.v.pal.dark else "background", (1, 1, 1), .85)

    def board(self, size=30.0, n=8):
        v, h = self.v, size * n / 2
        dark = v.pal.mix("background", "main", .34)
        v.rects([(-h + size * i, -h + size * j, size, size) for i in range(n) for j in range(n) if (i + j) % 2], dark, self.a)
        v.path([(-h, -h), (h, -h), (h, h), (-h, h)], 1.0, "main", .8 * self.a, closed=True)
        return lambda p: (-h + size * (p[0] + .5), h - size * (p[1] + .5))

    def piece(self, k, x, y, size, a=1.0, glow=0.0):
        font = chess_font()
        v, white = self.v, k.isupper()
        lines = symbols.outline(font, chr(0x265A + "kqrbnp".index(k.lower())))
        fill = v.pal.mix("light", (1, 1, 1), .85) if white else v.pal.mix("accent", "background", .12)
        whole(v, [(p * size + (x, y)).tolist() for p in lines], fill, a, v.pal.mix("text", "background", .1) if not v.pal.dark else None)
        if glow > .02:
            v.spark(x, y, glow, 1.2, "light" if white else "accent")

    def chess_sacrifice(self):
        n = max(5, min(len(OPERA), int((self.seconds - 4) / 1.45)))
        n -= (len(OPERA) - n) % 2 == 1                       # White begins what is shown
        board = start_board()
        for m in OPERA[:len(OPERA) - n]:
            board = moved(board, m)
        moves = OPERA[len(OPERA) - n:]
        k, f, each = self.beats(n)
        for m in moves[:k]:
            board = moved(board, m)
        at = self.board()
        after = moved(board, moves[k]) if k < n else board
        going = square(moves[k][:2]) if k < n else None
        self.v.tick(k + f / .95, *at(square(moves[min(k, n - 1)][2:4])), "wood", height=.35)
        goal = square(moves[k][2:4]) if k < n else None
        for p, kind in board.items():
            if p == going:
                continue
            here = after.get(p)
            a = 1 - step(f, .55, .95) if p == goal else 1.0
            if here != kind and p != goal:                   # (the rook of the castling)
                a = 1 - f
            self.piece(kind, *at(p), 11.5, a * self.a)
        if k:
            a, b = square(moves[k - 1][:2]), square(moves[k - 1][2:4])
            e = self.flash(k, each, long=.7)
            self.v.path([at(a), at(b)], 1.2, "accent", .75 * e + .15)
            self.v.spark(*at(b), e * .9, 1.0, "light" if board[b].isupper() else "accent")
        if going:
            (x, y), (x2, y2) = at(going), at(goal)
            lift = 7 * math.sin(math.pi * f)
            self.piece(board[going], x + (x2 - x) * f, y + (y2 - y) * f - lift, 11.5 * (1 + .12 * math.sin(math.pi * f)), self.a, .5 * math.sin(math.pi * f))
        if k == n:                                           # mate: who looks at the king
            king = next(p for p, q in board.items() if q == "k")
            q = step(self.t, 1.8 + n * each + .2, 1.8 + n * each + 1.4)
            for p, kind in board.items():
                if kind.isupper() and reaches(board, p, king):
                    self.v.path([at(p), at(king)], 1.6, "light", q)
            self.v.path([(at(king)[0] + 15 * math.cos(w), at(king)[1] + 15 * math.sin(w)) for w in np.linspace(0, TAU, 33)], 1.4, "accent", q, closed=True)
            self.v.spark(*at(king), q * (.7 + .2 * math.sin(2 * self.t)), 1.5)
        if self.names:
            self.v.words(0, 138, "Morphy, Paris 1858", 8, "silver", self.a, align=.5)

    def knights_tour(self):
        way = tour(self.seed)
        k, f, each = self.beats(63, 1.5, .05, .6)
        at, v = self.board(), self.v
        for i, p in enumerate(way[:k + 1]):
            v.dot(*at(p), 2.4, v.pal.mix("main", "accent", i / 63), .9)
        for i in range(k):
            v.path([at(way[i]), at(way[i + 1])], 1.1, v.pal.mix("light", "accent", i / 63), .75)
        a, b = at(way[k]), at(way[min(63, k + 1)])
        v.tick(k + f, *a, "wood")
        x, y = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f - 6 * math.sin(math.pi * f)
        self.piece("N", x, y, 12, self.a)
        v.glow(x, y, 20, .5 * self.a)
        v.spark(*a, .8 * self.flash(k, each, 1.5, .2), .9, "light" if k % 2 else "accent")

    # -------------------------------- go
    def stones(self, moves, first, least, most, waves=False, tail=None):
        n, v = 13, self.v
        size = 21.0
        h = size * (n - 1) / 2
        at = lambda p: (-h + size * p[0], h - size * p[1])
        for q in range(n):
            g = step(self.t, .1 + .05 * q, .7 + .05 * q)
            v.lines([(at((0, q)), (at((0, q))[0] + 2 * h * g, at((0, q))[1])), (at((q, 0)), (at((q, 0))[0], at((q, 0))[1] - 2 * h * g))], .5, "steel", .9)
        v.dots([at(p) for p in ((3, 3), (9, 3), (3, 9), (9, 9), (6, 6))], 1.6, "steel", self.a)
        k, f, each = self.beats(len(moves) - first, 1.8, least, most)
        k += first
        board, gone, when = {}, set(), 0
        v.tick(k + f, *at(moves[min(k, len(moves) - 1)][0]), "stone", height=.6 if k % 2 else .3)
        for i, (p, c, took) in enumerate(moves[:k]):
            board = {q: d for q, d in board.items() if q not in took}
            board[p] = c
            if took:
                gone, when = took, i + 1 - first
        if waves:                                            # whose land is it: a soft field between the stones
            z = field(board, n)
            for (j, i), q in np.ndenumerate(z):
                if (i, j) not in board and abs(q) > .12:
                    s = size * .42 * min(1, abs(q) * 1.1)
                    x, y = at((i, j))
                    v.rects([(x - s, y - s, 2 * s, 2 * s)], "main" if q > 0 else "accent", .42 * min(1, abs(q)))
        r = size * .47
        for i, (p, c) in enumerate(board.items()):
            x, y = at(p)
            fresh = self.flash(k - first, each, 1.8, .18) if k > first and p == moves[k - 1][0] else 0
            grow = 1 + .25 * fresh
            v.dot(x, y, r * grow, v.pal.mix("main", "background", .25) if c == "b" else self.white(), self.a)
            v.path([(x + r * .62 * math.cos(w), y + r * .62 * math.sin(w)) for w in np.linspace(3.5, 5.0, 9)], .9, "light" if c == "b" else "background", .55 * self.a)
            if fresh > .03:
                v.spark(x, y, fresh, .9, "light" if c == "b" else "accent")
            if c == "w" and not v.pal.dark:                  # white on white needs an edge
                v.path([(x + r * math.cos(w), y + r * math.sin(w)) for w in np.linspace(0, TAU, 25)], .6, "text", .8 * self.a, closed=True)
        if gone:                                             # captured: they rise and are gone
            s = self.t - 1.8 - when * each
            for i, p in enumerate(sorted(gone)):
                q = step(s, .05 * i, .05 * i + 1.3)
                if q < 1:
                    x, y = at(p)
                    v.dot(x + 26 * q * math.sin(i), y - 60 * q, r * (1 - .5 * q), self.white(), 1 - q)
                    v.spark(x + 26 * q * math.sin(i), y - 60 * q, .8 * (1 - q) * step(s, .05 * i, .05 * i + .1), .6)

    def go_ladder(self):
        self.stones(ladder(), 4, .12, .8)

    def go_territory(self):
        self.stones(territory(self.seed), 0, .12, .7, waves=True)

    # -------------------------------- cards
    def card(self, x, y, c, size=1.0, open_=1.0, a=1.0, glow=0.0):
        """A card; open_ 0 .. 1: it turns over"""
        v = self.v
        w, h = 19 * size * max(.04, abs(2 * open_ - 1)), 27 * size
        paper = v.pal.mix("text", "background", .06) if v.pal.dark else v.pal.mix("background", "main", .03)
        front = open_ > .5
        v.path([(x - w, y - h), (x + w, y - h), (x + w, y + h), (x - w, y + h)], .7, "main", a, closed=True, fill=paper if front else v.pal.mix("background", "main", .5), fill_a=a)
        if not front:
            v.lines([((x - w * .8 + 1.6 * w * k / 4, y - h * .85), (x + w * .8 - 1.6 * w * (4 - k) / 4 * 1, y + h * .85)) for k in range(5)], .5, "light", .6 * a)
            return
        if w < 8 * size:
            return
        rank, s = c
        ink = v.pal.mix("accent", "background" if not v.pal.dark else "accent", 0) if s in (1, 2) else (v.pal.mix("background", "main", .25) if v.pal.dark else "text")
        lines = symbols.outline(chess_font(), "♠♥♦♣"[s])
        for line in lines[:1]:
            v.path([(x + p * 9 * size, y + 6 * size + q * 9 * size) for p, q in line.tolist()], .3, ink, a, closed=True, fill=ink, fill_a=a)
        v.words(x - w * .82, y - h * .42, {1: "A", 14: "A", 11: "J", 12: "Q", 13: "K"}.get(rank, str(rank)), 14 * size, ink, a, bold=True)
        if glow > .02:
            v.spark(x, y, glow, 1.0 * size, "accent" if s in (1, 2) else "light")

    def poker(self):
        v, T = self.v, self.seconds
        times = [1.2, .22 * T, .27 * T, .32 * T, .52 * T, .74 * T]             # the hands; three cards; the fourth; the fifth
        up = [step(self.t, s, s + .7) for s in times[1:]]
        shown = sum(self.t > s + .4 for s in times[1:])
        shown = shown if shown in (0, 3, 4, 5) else 0
        for k, c in enumerate(TABLE):
            come = step(self.t, .4 + .12 * k, 1.1 + .12 * k)
            self.card(-88 + 44 * k, -8 - 90 * (1 - come), c, 1.0, up[k], come, .9 * math.exp(-max(0, self.t - times[1 + k] - .4) / .4) * (up[k] > .5))
        end = step(self.t, .84 * T, .84 * T + .8)
        for k, c in enumerate(HANDS[0]):
            self.card(-22 + 44 * k, 92 + 60 * (1 - self.a), c, 1.0, step(self.t, 1.0 + .3 * k, 1.8 + .3 * k), self.a)
        for k, c in enumerate(HANDS[1]):                     # what nobody knows until the end
            self.card(-22 + 44 * k, -106 - 60 * (1 - self.a), c, .86, end, self.a, .9 * end * math.exp(-max(0, self.t - .84 * T - .5) / .5))
        now, before = chance(shown), chance({0: 0, 3: 0, 4: 3, 5: 4}[shown])
        since = {0: 0, 3: times[3], 4: times[4], 5: times[5]}[shown]
        p = before + (now - before) * step(self.t, since + .4, since + 1.5)
        x, high = 148, 130.0
        v.rects([(x - 5, 65 - high, 10, high)], "steel", .5 * self.a)
        v.rects([(x - 5, 65 - high * p, 10, high * p)], "accent", self.a)
        v.spark(x, 65 - high * p, .8 * self.a, 1.0)
        if self.names:
            v.words(x, 82, f"{100 * p:.0f} %", 12, "accent", self.a, bold=True, align=.5)
            v.words(x, 94, "to win", 7, "silver", self.a, align=.5)
            v.words(-56, -104, "not seen", 9, "silver", self.a * (1 - end), align=1)
            for hand, y in ((HANDS[0], 134), (HANDS[1], -68)):
                v.words(0, y, NAMES[best(hand + TABLE)[0]], 9, "accent" if y > 0 else "silver", end, align=.5)
        won = step(self.t, .84 * T + .9, .84 * T + 1.8)
        for k in range(2):
            v.spark(-22 + 44 * k, 92, won * (.6 + .3 * math.sin(2 * self.t + k)), 1.5)

    def solitaire(self):
        v = self.v
        columns, order = patience(self.seed)
        k, f, each = self.beats(52, 2.2, .08, .45)
        gone = {c: i for i, c in enumerate(order)}
        v.tick(k + f, *(( -132 + 44 * (k % 7), 0) if k < 52 else (0, 0)), "card", name="play")
        v.tick(min(52, max(0, (self.t - .55) * 34)), 0, 0, "card", .6 * (self.t < 2.2), height=.4, name="deal")
        size = .62
        place = {c: (-132 + 44 * j, -38 + 17 * i) for j, col in enumerate(columns) for i, c in enumerate(col)}
        pile = lambda s: (0 + 44 * s, -112)
        for s in range(4):
            x, y = pile(s)
            v.path([(x - 12, y - 17), (x + 12, y - 17), (x + 12, y + 17), (x - 12, y + 17)], .7, "steel", self.a, closed=True)
        for s in range(4):                                   # only the upper two of each pile are seen
            here = [c for c in order[:k] if c[1] == s][-1:]
            for c in here:
                last = order[k - 1] == c
                self.card(*pile(s), c, size, 1.0, 1.0, self.flash(k, each, 2.2, .22) if last else 0)
        r = Rng(self.seed + 1)
        for j, col in enumerate(columns):
            for i, c in enumerate(col):
                q = (r.uniform(-1, 1), r.uniform(-1, 1))
                if gone[c] < k or gone[c] == k and f > 0:
                    continue
                g = step(self.t, .2 + .03 * (7 * i + j) * .6, 1.0 + .03 * (7 * i + j) * .6)
                x, y = place[c]
                self.card(x + 160 * q[0] * (1 - g), y + 110 * q[1] * (1 - g), c, size, 1.0, g)
        if k < 52 and f > 0:
            c = order[k]
            (x, y), (x2, y2) = place[c], pile(c[1])
            self.card(x + (x2 - x) * f, y + (y2 - y) * f - 18 * math.sin(math.pi * f), c, size * (1 + .15 * math.sin(math.pi * f)))
        if k == 52:                                          # done: they leap for joy
            s0 = self.t - 2.2 - 52 * each
            for n in range(8):
                s = s0 - .35 * n
                if s < 0:
                    continue
                x0, vx, y = pile(n % 4)[0], (-1 if n % 3 else 1) * (46 + 13 * (n % 5)), None
                for back in range(5, -1, -1):
                    q = s - .07 * back
                    if q < 0:
                        continue
                    floor, top, fall = 120.0, -112.0, 320.0
                    T0 = math.sqrt(2 * (floor - top) / fall)
                    speed, z = fall * T0 * .78, q - T0
                    y = top + fall * q * q / 2
                    while z > 0:                             # each leap is lower than the one before
                        long = 2 * speed / fall
                        if z < long:
                            y = floor - speed * z + fall * z * z / 2
                            break
                        z, speed = z - long, speed * .78
                        if speed < 8:
                            y = floor
                            break
                    x = x0 + vx * q
                    if abs(x) < 230:
                        self.card(x, y, (13 - n // 4, n % 4), size, 1.0, .25 + .75 * (back == 0))

    # -------------------------------- others
    def dominoes(self):
        """Each is 1.5 times as high as the one before; it falls when it is hit, and the view grows with them"""
        v, n, q = self.v, 15, 1.5
        k, f, each = self.beats(n, 2.2, .3, 1.3)
        now = k + max(0.0, min(1.0, (self.t - 2.2) / each - k)) if k < n else n
        v.tick(now, 0, 40, "wood" if now < 8 else "marimba", height=1 - now / n)
        eye = max(1.0, now - .6) + .8                        # the number whose size fills the picture
        height = lambda i: 105 * q ** (i - eye)
        gap = .72
        x = -40.0 - sum(gap * height(i) for i in range(int(eye))) - (eye % 1) * gap * height(int(eye))
        v.path([(-185, 100), (185, 100)], 1.2, "main", self.a)
        lean_all = math.acos(min(1, gap / 1.0)) * 0
        for i in range(n):
            h = height(i)
            wide = .14 * h
            s = min(1.6, max(0.0, now - i))
            most = math.atan2(gap - .02, math.sqrt(1 - gap * gap)) * 1.02 + lean_all
            lean = most * min(1, s) ** 2.2 if i + 1 < n else math.pi / 2 * min(1, s) ** 2.2
            c, e = math.cos(lean), math.sin(lean)
            body = [(x + a * c + b * e, 100 + a * e - b * c) for a, b in ((-wide, 0), (0, 0), (0, h), (-wide, h))]
            if x < 200 and x > -230 and h > .8:
                color = v.pal.mix("main", "accent", i / (n - 1))
                v.path(body, max(.5, min(1.2, .02 * h)), "light", self.a, closed=True, fill=color, fill_a=.85 * self.a)
                hit = math.exp(-abs(now - i - 1) / .10) if now > i + .8 else 0
                if hit > .03 and h > 4:
                    v.spark(*body[2], hit, .6 + .5 * min(2, h / 90), "accent" if i % 2 else "light")
            x += gap * h
        if self.names:
            v.words(0, 128, "each one 1.5 times as high", 9, "silver", self.a, align=.5)
            v.words(0, 143, f"the last: {q ** (n - 1):,.0f} times the first", 9, "accent", step(now, n - 1.5, n - .5), align=.5)

    def sudoku(self):
        v = self.v
        given, steps = sudoku(self.seed)
        k, f, each = self.beats(len(steps), 2.0, .08, .7)
        size, h = 27.0, 27.0 * 4.5
        v.tick(k + f, 0, 0, "wood", height=steps[min(k, len(steps) - 1)][2] / 10)
        at = lambda i, j: (-h + size * (j + .5), -h + size * (i + .5))
        for q in range(10):
            z = -h + size * q
            v.lines([((-h, z), (h, z)), ((z, -h), (z, h))], 1.5 if q % 3 == 0 else .5, "main" if q % 3 == 0 else "steel", self.a)
        if k < len(steps):                                   # what is asked: the row, the column and the block
            i, j, _ = steps[k]
            v.rects([(-h, -h + size * i, 2 * h, size), (-h + size * j, -h, size, 2 * h), (-h + 3 * size * (j // 3), -h + 3 * size * (i // 3), 3 * size, 3 * size)], "main", .13 * self.a)
            for p in peers((i, j)):
                if p in given or any(p == s[:2] for s in steps[:k]):
                    v.path([at(*p), at(i, j)], .4, "light", .28 * (1 - f))
        for (i, j), d in given.items():
            x, y = at(i, j)
            v.words(x, y + 6, str(d), 17, "text", self.a, bold=True, align=.5)
        for n, (i, j, d) in enumerate(steps[:k]):
            x, y = at(i, j)
            v.words(x, y + 6, str(d), 17, "accent", 1.0, align=.5)
            if n == k - 1:
                v.spark(x, y, .9 * self.flash(k, each, 2.0, .25), 1.0, "accent" if d % 2 else "light")

    def hanoi(self):
        n = 5
        moves, v = hanoi(n), self.v
        k, f, each = self.beats(len(moves), 1.8, .1, 1.0)
        rods = [list(range(n, 0, -1)), [], []]
        for a, b in moves[:k]:
            rods[b].append(rods[a].pop())
        px = lambda q: -116 + 116 * q
        v.tick(k + f, px(moves[min(k, len(moves) - 1)][1]), 60, "marimba", height=1 - rods[moves[min(k, len(moves) - 1)][0]][-1] / 6 if k < len(moves) else .5)
        v.path([(-178, 92), (178, 92)], 3, "main", self.a)
        for q in range(3):
            v.path([(px(q), 92), (px(q), -52)], 2.4, "steel", self.a)

        def disc(d, x, y, glow=0.0):
            w = 11 + 8.6 * d
            v.path([(x - w, y - 9), (x + w, y - 9), (x + w, y + 9), (x - w, y + 9)], .8, "light", self.a, closed=True, fill=v.pal.mix("main", "accent", (d - 1) / (n - 1)), fill_a=self.a)
            if glow > .02:
                v.spark(x, y, glow, 1.0, "light" if d % 2 else "accent")
        for q, rod in enumerate(rods):
            for j, d in enumerate(rod):
                if k < len(moves) and q == moves[k][0] and j == len(rod) - 1:
                    a, b = moves[k]
                    y, y2, top = 82 - 19 * j, 82 - 19 * len(rods[b]), -82
                    g, x = step(f, .28, .72), px(a)
                    yy = y + (top - y) * step(f, 0, .32) if f < .5 else top + (y2 - top) * step(f, .68, 1)
                    disc(d, x + (px(b) - x) * g, yy)
                else:
                    last = k and q == moves[k - 1][1] and j == len(rod) - 1
                    disc(d, px(q), 82 - 19 * j, self.flash(k, each, 1.8, .25) if last else 0)
        if self.names:
            v.words(0, 122, f"{k} of 2⁵ − 1 = 31", 11, "accent", self.a, align=.5)


def whole(v, lines, color, a, edge=None):
    """A shape of several closed lines, those inside being its holes"""
    c = v.c
    c.save()
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    c.new_path()
    for line in lines:
        c.move_to(*v.p(*line[0]))
        for q in line[1:]:
            c.line_to(*v.p(*q))
        c.close_path()
    path = c.copy_path()
    if hasattr(v, "shaded"):
        c.new_path()
        v.shaded(path, "fill", color, a)
        c.append_path(path)
    else:
        v.ink(color, a)
        c.fill_preserve()
    if edge:
        v.ink(edge, a)
        c.set_line_width(.7 * v.thick)
        c.stroke()
    c.new_path()
    c.restore()


@functools.lru_cache(1)
def chess_font():
    """A font that has the pieces and the suits as outlines"""
    for font in ("DejaVu Sans", "Noto Sans Symbols2", "Noto Sans Symbols 2", "FreeSerif", "Symbola", "Inter"):
        if len(symbols.outline(font, "♞")) and len(symbols.outline(font, "♠")):
            return font
    return "sans"


def test():
    board, white = start_board(), True
    for m in OPERA:
        a, b = square(m[:2]), square(m[2:4])
        assert board[a].isupper() == white, m
        if board[a] in "Kk" and abs(a[0] - b[0]) == 2:       # castling: the way is free, and not in check
            assert (0, 0) in board and not any((x, 0) in board for x in (1, 2, 3)) and not in_check(board, white)
        else:
            assert reaches(board, a, b), m
        board = moved(board, m)
        assert not in_check(board, white), m
        white = not white
    assert in_check(board, False) and not any_move(board, False), "this is no mate"
    assert "Q" not in board.values()                         # the queen was given
    way = tour(7)
    assert len(set(way)) == 64 and all(sorted((abs(a[0] - b[0]), abs(a[1] - b[1]))) == [1, 2] for a, b in zip(way, way[1:]))
    for moves in (ladder(), territory(3)):
        board = {}
        for n, (p, c, took) in enumerate(moves):
            after = play(board, p, c, 13)
            assert after and after[1] == took, (n, p)
            board = after[0]
    assert len(ladder()[-1][2]) > 12, "the ladder is short"
    assert worth([(14, 0), (2, 1), (3, 2), (4, 3), (5, 0)]) == (4, 5) and worth([(9, 0), (9, 1), (9, 2), (4, 3), (4, 0)])[0] == 6 and worth([(14, 0), (13, 0), (2, 0), (7, 0), (4, 0)]) > worth([(12, 0), (12, 1), (12, 2), (9, 1), (7, 0)])
    odds = [chance(k) for k in (0, 3, 4, 5)]
    assert .42 < odds[0] < .50 and odds[3] == 1 and abs(odds[2] - 7 / 44) < .001, odds           # nine spades are left, but the 9 and the 7... two of them pair the table
    columns, order = patience(5)
    left, up = [list(c) for c in columns], [0] * 4
    for c in order:
        assert any(q and q[-1] == c and q.pop() for q in left) and up[c[1]] == c[0] - 1, c
        up[c[1]] += 1
    assert up == [13] * 4
    given, steps = sudoku(5)
    full = {**given, **{(i, j): d for i, j, d in steps}}
    assert len(full) == 81 and all(full[p] != full[q] for p in full for q in peers(p) if p != q) and len(given) < 45
    rods = [list(range(5, 0, -1)), [], []]
    for a, b in hanoi(5):
        assert not rods[b] or rods[b][-1] > rods[a][-1]
        rods[b].append(rods[a].pop())
    assert len(rods[2]) == 5 and len(hanoi(5)) == 31
    print("games all right; the chances:", " ".join(f"{100 * q:.1f} %" for q in odds), "| ladder", len(ladder()), "stones | sudoku", len(given), "given")


if __name__ == "__main__":
    test()
