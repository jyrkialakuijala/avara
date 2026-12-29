"""The picture "justice": a court, the police, a prison. Without gavels, wigs and uniforms, which belong to a few countries only; and nobody is cast for a role by their looks (people.py).

  court    two sides speak, in turn and equally long, and one listens. What each one brings lies on a balance: a real one, a damped pendulum whose rest is where the weights say
  police   somebody calls in the night. A car goes the fastest way through the streets (E. Dijkstra), and where it was dark there is light
  prison   the sun walks through a cell, as the geometry of a window says, and the days are counted on the wall. With "release" the door opens in the end

  python3 justice.py       tests
"""
import copy
import heapq
import math

import numpy as np

import people
import pictures  # noqa: F401  (first: it and the modules below need each other)
from conflict import draw_all
from modern import arc, box
from performers import body, window
from rng import Rng
from stage import step
from work import Work, mid

TAU = 2 * math.pi
PIECES = 6                                                    # of evidence, in turn


def balance(seconds, weights, times, n=2400):
    """The angle of the beam: w'' = torque - stiffness w - friction w'. -> t, w; w > 0: the right side is heavier"""
    t, dt = np.linspace(0, seconds, n, retstep=True)
    w, speed, out = 0.0, 0.0, np.zeros(n)
    for i in range(n):
        load = sum((1 if k % 2 else -1) * m * step(t[i], b - .05, b + .05) for k, (m, b) in enumerate(zip(weights, times)))
        for _ in range(4):
            speed += dt / 4 * (2.8 * load - 9.0 * w - 3.6 * speed)
            w += dt / 4 * speed
        out[i] = w
    return t, out


NX, NY = 8, 6


def route(cost, a, b):
    """The fastest way from a to b over the crossings; cost[(p, q)]: s for a street"""
    best, before, todo = {a: 0.0}, {}, [(0.0, a)]
    while todo:
        d, p = heapq.heappop(todo)
        if p == b:
            break
        if d > best[p]:
            continue
        for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)):
            if (p, q) in cost and d + cost[p, q] < best.get(q, 1e9):
                best[q], before[q] = d + cost[p, q], p
                heapq.heappush(todo, (best[q], q))
    way = [b]
    while way[-1] != a:
        way.append(before[way[-1]])
    return way[::-1], best[b]


def sunbeam(hour, sill, top, x0, x1, wall):
    """Where the light of a window (from sill to top, x0 to x1, in a wall "wall" away) falls on the floor. hour: -1 .. 1 from morning to evening -> four corners (x, depth)"""
    high = math.radians(18 + 30 * (1 - hour * hour))
    side = math.tan(math.radians(52) * hour)
    far = lambda z: z / math.tan(high)
    return [(x - side * far(z), wall - far(z)) for x, z in ((x0, sill), (x1, sill), (x1, top), (x0, top))]


class Justice(Work):
    """Law and what follows from it: court (two sides speak equally long, what they bring is weighed on a balance, and one listens and decides), police (a call in the night, a car finds the fastest way through the town, and there is light), prison (the sun walks through a cell while days are counted on the wall; with release the door opens in the end)"""
    about = ("a court, a trial, law, judgment, evidence, fairness, a hearing, both sides, a decision that is weighed (court); police, an emergency, a call for help, safety, protection, a search, a crime in the night (police); "
             "prison, punishment, guilt, captivity, waiting, time that is lost, hope, release, a second chance (prison). release: does the door of the prison open in the end")
    options = dict(what="court", release=True)
    WHATS = ["court", "police", "prison"]

    def make(self, r):
        super().make(r)
        self.weights = [.75 + .6 * self.chance[k] for k in range(PIECES)]
        lead = sum(self.weights[1::2]) - sum(self.weights[::2])
        if abs(lead) < .8:                                               # (it has to be seen who has the better reasons)
            self.weights[4 + (lead > 0)] += .8 - abs(lead)
        self.courses = {}
        cost = {}
        for i in range(NX):
            for j in range(NY):
                for q in ((i + 1, j), (i, j + 1)):
                    if q[0] < NX and q[1] < NY:
                        cost[(i, j), q] = cost[q, (i, j)] = 1.0 + 2.6 * self.chance[100 + 17 * i + 5 * j + (q[0] > i)] ** 2
        self.cost, self.start, self.goal = cost, (0, NY - 1), (NX - 2, 1)
        self.way, self.lasts = route(cost, self.start, self.goal)

    def who(self, k, age="adult"):
        return people.families(9, self.seed, self.audience)[k % 9].member(k // 9, age)

    # ---- court
    def times(self):
        """When each piece lies on the balance, s"""
        return [(.12 + .11 * (k + .8)) * self.seconds for k in range(PIECES)]

    def draw_court(self, v, t):
        p, T, floor, times = self.p, self.seconds, 112.0, self.times()
        if T not in self.courses:
            self.courses[T] = balance(T + 8, self.weights, times)
        w = float(np.interp(t, *self.courses[T]))
        turn = int(min(PIECES - 1, max(0, (p - .12) / .11))) if .12 <= p < .78 else None
        done = step(p, .84, .92)
        v.path([(-184, floor), (184, floor), (184, 130), (-184, 130)], 0, "steel", 1, closed=True, fill=v.pal.mix("background", "steel", .35))
        for x in (-150, -90, 90, 150):                                  # the hall
            v.path([(x, -132), (x, floor)], 13, v.pal.mix("background", "main", .22), 1)
        v.path([(-172, -132), (172, -132)], 9, v.pal.mix("background", "main", .30), 1)
        v.glow(0, -90, 130, .16 + .25 * done)
        # the one who listens
        look = 0.0 if turn is None else (1 if turn % 2 else -1) * .8
        body(v, (0, -48), 104, v.pal.mix("steel", "background", .25), self.who(4, "old"), [(-17, -57), (17, -57)], [(-6, -14), (6, -14)], face=look, turn=.95, nod=.05 * math.sin(1.4 * t) + .06 * look, mouth=done * (1 - step(p, .97, 1)) * (.5 + .5 * math.sin(8 * t)))
        v.path(box(0, -30, 104, 48, 3), .9, "light", .7, closed=True, fill=self.wood(v, .35))
        v.path(box(0, -53, 114, 6, 2), .8, "light", .8, closed=True, fill=self.wood(v, .15))
        # the balance
        top, long = 14.0, 50.0
        v.path([(0, top), (0, floor - 4)], 3.6, "silver", 1, cap=True)
        v.path([(-22, floor - 2), (22, floor - 2)], 5, "silver", 1, cap=True)
        ends = [(s * long * math.cos(w), top + s * long * math.sin(w)) for s in (-1, 1)]
        v.path([ends[0], ends[1]], 3, "silver", 1, cap=True)
        v.dot(0, top, 4.2, "accent")
        pans = []
        for x, y in ends:
            v.lines([((x, y), (x - 21, y + 44)), ((x, y), (x + 21, y + 44))], .8, "silver", .8)
            v.path(arc(x, y + 44, 23, 0, math.pi, .34), 1, "silver", 1, closed=True, fill=v.pal.mix("silver", "background", .35))
            pans.append((x, y + 44))
        put_down = 0
        for k, (m, b) in enumerate(zip(self.weights, times)):
            side, s = k % 2, 2 * (k % 2) - 1
            f = step(t, b - .075 * T, b)
            if f <= 0:
                continue
            goal = pans[side][0] + (-10, 10, 0)[k // 2], pans[side][1] - (5, 5, 15)[k // 2]
            x, y = mid((s * 104, 22), goal, f)
            y -= 26 * math.sin(math.pi * f)
            q = 6.6 * m ** .5
            v.path(box(x, y, 2 * q, 1.5 * q, 1.5), .8, "text", .7, closed=True, fill=v.pal.mix(("light", "accent")[side], "background", .12))
            v.spark(x, y, 1 - step(t, b, b + .8), 1.1, ("light", "accent")[side])
            put_down += f >= 1
        # the two sides
        for side in (0, 1):
            s, h = 2 * side - 1, 118.0
            px, talk = s * 142.0, 0.0
            if turn is not None and turn % 2 == side:
                q = (p - .12) / .11 - turn
                talk = step(q, 0, .12) * (1 - step(q, .88, 1))
            hands = [(px - s * (20 + 16 * talk), floor - 58 - 16 * talk + 4 * math.sin(2.6 * t) * talk), (px - s * (15 + 10 * talk), floor - 56 - 5 * math.sin(2.1 * t) * talk)]
            body(v, (px, floor - .478 * h), h, v.pal.mix(("main", "accent")[side], "background", .15), self.who(1 + 5 * side), hands if s > 0 else hands[::-1], [(px - 7, floor - 2), (px + 7, floor - 2)], face=-s, mouth=talk * (.5 + .5 * math.sin(8 * t)))
            v.path(box(px - s * 24, floor - 22, 26, 44, 2), .8, "light", .7, closed=True, fill=self.wood(v, .28))
            if v.pal.dark:
                v.glow(px, floor - 104, 36, .26 * talk)
        v.spark(0, top, done, 1.5)
        v.tick(put_down + 1e-6, 0, 0, "wood", .9, height=.5)            # (the same for both sides)

    # ---- police
    def draw_police(self, v, t):
        p, step_x, step_y = self.p, 46.0, 44.0
        at = lambda q: ((q[0] - (NX - 1) / 2) * step_x, (q[1] - (NY - 1) / 2) * step_y)
        call, there = step(p, .08, .13), step(p, .64, .70)
        home = at(self.goal)[0] + step_x / 2, at(self.goal)[1] + step_y / 2
        near, whole = step(p, .60, .80), v
        with window(v):
            v = copy.copy(v)                                         # the camera goes to them
            v.z, v.cx, v.cy = v.z * (1 + 1.5 * near), v.cx + (home[0] - 4 - v.cx) * near, v.cy + (home[1] - 2 - v.cy) * near
            v.path([(-400, -400), (400, -400), (400, 400), (-400, 400)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "steel", .22))
            for i in range(-1, NX):
                for j in range(-1, NY):                                 # blocks of houses, and their windows
                    x, y = at((i + .5, j + .5))
                    k = (i + 1) * 7 + j + 1
                    goal = (i, j) == self.goal
                    v.path(box(x, y, step_x - 11, step_y - 11, 3), .5, "steel", .5, closed=True, fill=v.pal.mix("background", "main", .16 + .12 * self.chance[k]))
                    far = math.hypot(x - home[0], y - home[1])
                    for m in range(6):
                        wx, wy = x + (m % 3 - 1) * 10, y + (m // 3 - .5) * 13
                        lit = .12 + .5 * (self.chance[200 + 6 * k + m] < .16)
                        lit += (.85 - lit) * step(there * 260 - far, 0, 60) * (self.chance[300 + 5 * k + m] < .75)
                        if goal:
                            lit = max(lit, call * (m == 1))
                        v.path(box(wx, wy, 5.5, 6.5, .8), 0, "accent", 1, closed=True, fill=v.pal.mix("accent", "text", .25), fill_a=min(1, lit))
            v.glow(*home, 95, .40 * there)
            if call > 0 and there < 1:                                   # the call goes out
                for k in range(3):
                    f = (.55 * t + k / 3) % 1
                    v.path(arc(home[0] - 0, home[1] - 6, 8 + 70 * f), 1.4, "accent", call * (1 - there) * (1 - f) ** 1.5, closed=True)
            # the car: each street takes its time
            clock = np.cumsum([0.0] + [self.cost[a, b] for a, b in zip(self.way, self.way[1:])]) / self.lasts
            places = np.array([at(q) for q in self.way])
            where = lambda s: tuple(float(np.interp(min(1, max(0, (s / self.seconds - .17) / .47)), clock, places[:, d])) for d in (0, 1))
            drives = step(p, .15, .18)
            if drives > 0:
                v.path([where(s) for s in np.linspace(.17 * self.seconds, max(t, .171 * self.seconds), 60)], 2.4, "light", .40 * drives * (1 - .6 * there), cap=True)
                (x, y), (x0, y0) = where(t), where(t - .12)
                w = math.atan2(y - y0, x - x0) if math.hypot(x - x0, y - y0) > .01 else math.atan2(*(places[-1] - places[-2])[::-1])
                c, s = math.cos(w), math.sin(w)
                body_ = [(x + c * a - s * b, y + s * a + c * b) for a, b in box(0, 0, 15, 8, 2.5)]
                v.glow(x + 13 * c, y + 13 * s, 24, .5 * drives, "light")
                v.path(body_, .8, "text", drives, closed=True, fill=v.pal.mix("text", "main", .15), fill_a=drives)
                flash = .5 + .5 * math.sin(TAU * 1.0 * t)               # (once in a second: slow enough for everybody's eyes)
                on = drives * (1 - .75 * there)
                v.spark(x - 2 * s, y + 2 * c, on * flash, .9, "light")
                v.spark(x + 2 * s, y - 2 * c, on * (1 - flash), .9, "accent")
            if there > 0:                                               # and somebody is there
                gx, gy = at(self.goal)
                for k, dx in ((0, 16), (1, 31)):
                    h = 40
                    x = gx + dx + (6 * (1 - there) if k == 0 else 0)
                    hand = (gx + 23.5, gy + 24 - .5 * h)
                    out = (x + (-7 if k == 0 else 7), gy + 24 - .42 * h)
                    body(v, (x, gy + 24 - .478 * h), h, v.pal.mix(("light", "accent")[k], "background", .10), self.who(2 + 5 * k), (out, hand) if k == 0 else (hand, out), [(x - 3, gy + 23), (x + 3, gy + 23)], face=1 - 2 * k, a=there)
        whole.tick(float(np.interp(min(1, max(0, (p - .17) / .47)), clock, np.arange(len(clock)))), 0, 0, "card", .6, height=.6)

    # ---- prison
    DAYS = 30

    def draw_prison(self, v, t):
        p, back, floor = self.p, 52.0, 128.0
        free = step(p, .72, .82) if self.release else 0.0
        days = min(self.DAYS, max(0.0, (p - .06) / .62 * self.DAYS))
        lap = 3.0                                                        # suns in the scene: some of the days are seen
        hour = 2 * ((p / .70 * lap) % 1) - 1 if p < .70 else -1 + 2 * (p - .70) / .30 * .45
        sun = math.sqrt(max(0.0, 1 - hour * hour))
        light = v.pal.mix("accent", "text", .45) if v.pal.dark else v.pal.mix("background", (1, 1, 1), .85)      # (light is light, also in a light film)
        wall = v.pal.mix("background", "steel", .42 + .10 * sun)
        flat = lambda x, d: (x * (1 + .42 * d), back + (floor - back) * d)      # the floor: d from 0 (the wall) to 1 (we)
        with window(v):
            v.path([(-186, -146), (186, -146), (186, back), (-186, back)], 0, "steel", 1, closed=True, fill=wall)
            v.path([(-186, back), (186, back), (186, 146), (-186, 146)], 0, "steel", 1, closed=True, fill=v.pal.mix("background", "steel", .26))
            for j in range(9):                                          # bricks
                y = back - 22 * j
                v.path([(-186, y), (186, y)], .6, "background", .45)
                v.lines([((x + 22 * (j % 2), y), (x + 22 * (j % 2), y - 22)) for x in range(-198, 187, 44)], .6, "background", .45)
            # the window, with bars, and the sky of the hour
            x0, x1, y0, y1 = -34.0, 34.0, -112.0, -62.0
            sky = v.pal.mix(v.pal.mix("background", "main", .5), v.pal.mix("light", "text", .3) if v.pal.dark else light, sun)
            v.path([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 4, v.pal.mix("steel", "background", .5), 1, closed=True, fill=sky)
            if v.pal.dark:
                v.glow(-20 * hour, -87 - 10 * sun, 60, .55 * sun)
            v.lines([((x, y0), (x, y1)) for x in np.linspace(x0, x1, 6)[1:-1]], 3.2, "background", 1)
            # its light on the floor
            strips = np.linspace(x0, x1, 6)
            for a, b in zip(strips, strips[1:]):
                c = sunbeam(hour, 114.0, 164.0, a + 1.6, b - 1.6, 0.0)
                spot = [flat(max(-190, min(190, x)), min(1.3, -d / 330.0)) for x, d in c]
                v.path(spot, 0, "accent", 1, closed=True, fill=light, fill_a=(.55 if v.pal.dark else .85) * sun)
            # the days, in fives
            for k in range(int(days) + 1):
                a = step(days - k, 0, .5)
                if k >= self.DAYS or a <= 0:
                    continue
                group, m = divmod(k, 5)
                gx, gy = -160 + 34 * (group % 3), -94 + 34 * (group // 3)
                q = ((gx + 6 * m, gy), (gx + 6 * m + 1, gy + 20)) if m < 4 else ((gx - 5, gy + 17), (gx + 23, gy + 3))
                v.path([q[0], mid(*q, a)], 1.7, "silver", .9, cap=True)
            # the door
            dx, dw, dh = 126.0, 58.0, 146.0
            v.path([(dx - dw / 2, back), (dx - dw / 2, back - dh), (dx + dw / 2, back - dh), (dx + dw / 2, back)], 3, "background", 1, closed=True, fill=v.pal.mix("background", light, free))
            if v.pal.dark:
                v.glow(dx, back - 60, 150, .6 * free)
            if free > 0:
                v.path([flat(dx - dw / 2, 0), flat(dx + dw / 2, 0), flat(dx - 10, .9), flat(dx - 90, .9)], 0, "accent", 1, closed=True, fill=light, fill_a=(.40 if v.pal.dark else .85) * free)
            leaf = dw * (1 - .86 * free)                                # it turns on its right side
            lx = dx + dw / 2 - leaf
            v.path([(lx, back), (lx, back - dh), (dx + dw / 2, back - dh), (dx + dw / 2, back)], 1.2, "silver", .9, closed=True, fill=v.pal.mix("steel", "background", .30))
            v.path(box(lx + leaf / 2, back - 112, .42 * leaf, 11, 1), 1, "silver", .9, closed=True, fill="background")
            v.dot(lx + .14 * leaf, back - 66, 2.6, "silver")
            # the bed, and who sits there
            v.path([(-150, back + 22), (-28, back + 22), (-28, back + 32), (-150, back + 32)], .8, "silver", .6, closed=True, fill=v.pal.mix("steel", "background", .25))
            v.lines([((x, back + 32), (x, back + 54)) for x in (-144, -34)], 3, "steel", 1)
            up, go = (step(p, .77, .83), step(p, .84, .98)) if self.release else (0.0, 0.0)
            h, foot = 122.0, back + 54.0
            x = -74 + 188 * go
            foot -= 44 * go
            h *= 1 - .10 * go
            hip = (x, (foot - .27 * h) * (1 - up) + (foot - .478 * h) * up)
            walk = 9.5 * TAU * go / 6
            swing = 13 * math.sin(walk) * (0 < go < 1)
            feet = [(x + 30 * (1 - up) - 6 * up - swing, foot), (x + 34 * (1 - up) + 6 * up + swing, foot - 2)]
            sit = [(x + 34, hip[1] - 12), (x + 38, hip[1] - 8)]
            hands = [mid(a, b, up) for a, b in zip(sit, ((x - 12 + .6 * swing, foot - .42 * h), (x + 13 - .6 * swing, foot - .42 * h)))]
            low = (1 - step(p, .73, .79)) if self.release else 1.0
            body(v, hip, h, v.pal.mix("main", "silver", .25), self.who(3), hands, feet, lean=.20 * (1 - up), face=1, nod=.42 * low + .04 * math.sin(.9 * t), a=1 - .7 * step(go, .8, 1))
        v.tick(days, -120, -60, "stone", .7, height=.35)


def test():
    for seed in range(40):
        q = Justice(dict(what="court"), Rng(seed))
        q.seconds = 16.0
        t, w = balance(24.0, q.weights, q.times())
        load = sum(q.weights[1::2]) - sum(q.weights[::2])
        assert abs(w[-1] - 2.8 / 9 * load) < .01 and w[-1] * load > 0 and abs(w).max() < .8, (seed, load, w[-1], abs(w).max())
        assert np.ptp(np.diff(q.times())) < 1e-9, "one side has more time"
        # the way is really the fastest: Bellman and Ford find the same
        best = {q.start: 0.0}
        for _ in range(NX * NY):
            for (a, b), c in q.cost.items():
                if a in best:
                    best[b] = min(best.get(b, 1e9), best[a] + c)
        assert abs(best[q.goal] - q.lasts) < 1e-9 and abs(sum(q.cost[e] for e in zip(q.way, q.way[1:])) - q.lasts) < 1e-9
    noon, early, late = (sunbeam(h, 114.0, 164.0, -34, 34, 0.0) for h in (0, -.7, .7))
    assert abs(sum(x for x, _ in noon)) < 1e-9 and early[0][0] > noon[0][0] > late[0][0] and early[0][1] < noon[0][1], "the light goes the wrong way"
    draw_all(Justice)
    print("justice all right")


if __name__ == "__main__":
    test()
