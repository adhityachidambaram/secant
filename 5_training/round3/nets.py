"""Small networks in plain numpy, with their own learning rule, so that Secant needs no further package.

A network reads one outage at a time: a table with one row for each service, and who asks whom. It gives every service a score, and one score to "nobody".
The shares of exp(score) are its belief. Because every step treats all services alike, neither their names, their order nor their number matter."""
from __future__ import annotations

import numpy as np

F = np.float32


class T:
    """A number table that remembers how it was made, so that errors can be passed back."""

    def __init__(self, v, back=(), f=None):
        self.v, self.back, self.f, self.g = v, back, f, None

    def add(self, g):
        self.g = g if self.g is None else self.g + g


def backward(loss: T) -> None:
    order, seen = [], set()

    def walk(t):
        stack = [(t, False)]
        while stack:
            x, done = stack.pop()
            if done:
                order.append(x)
            elif id(x) not in seen:
                seen.add(id(x))
                stack.append((x, True))
                stack += [(b, False) for b in x.back]
    walk(loss)
    loss.g = np.ones_like(loss.v)
    for t in reversed(order):
        if t.f and t.g is not None:
            t.f(t.g)


def linear(x: T, w: T, b: T) -> T:
    def f(g):
        w.add(x.v.T @ g)
        b.add(g.sum(0))
        x.add(g @ w.v.T)
    return T(x.v @ w.v + b.v, (x, w, b), f)


def relu(x: T) -> T:
    on = x.v > 0
    y = np.where(on, x.v, 0.01 * x.v)
    return T(y, (x,), lambda g: x.add(np.where(on, g, 0.01 * g)))


def drop(x: T, p: float, r) -> T:
    if r is None or not p:
        return x
    m = (r.random(x.v.shape, F) >= p) / F(1 - p)
    return T(x.v * m, (x,), lambda g: x.add(g * m))


def cat(xs: list[T]) -> T:
    at = np.cumsum([0, *(x.v.shape[1] for x in xs)])

    def f(g):
        for x, a, b in zip(xs, at, at[1:]):
            x.add(g[:, a:b])
    return T(np.concatenate([x.v for x in xs], 1), tuple(xs), f)


def plus(x: T, y: T) -> T:
    def f(g):
        x.add(g)
        y.add(g)
    return T(x.v + y.v, (x, y), f)


def norm(x: T, a: T, b: T) -> T:
    """Each row to mean 0 and spread 1, then a learned scale: learning stays steady."""
    m = x.v.mean(1, keepdims=True)
    s = np.sqrt(((x.v - m) ** 2).mean(1, keepdims=True) + 1e-5)
    z = (x.v - m) / s

    def f(g):
        a.add((g * z).sum(0))
        b.add(g.sum(0))
        h = g * a.v
        x.add((h - h.mean(1, keepdims=True) - z * (h * z).mean(1, keepdims=True)) / s)
    return T(z * a.v + b.v, (x, a, b), f)


def most(x: T, rows: np.ndarray, to: np.ndarray, n: int) -> T:
    """For each of n places the largest value among the rows that belong to it, and 0 where none does. `to` is sorted."""
    out = np.zeros((n, x.v.shape[1]), F)
    if not len(rows):
        return T(out)
    v = x.v[rows]
    start = np.flatnonzero(np.r_[True, to[1:] != to[:-1]])
    top = np.maximum.reduceat(v, start)
    out[to[start]] = top

    def f(g):
        size = np.diff(np.r_[start, len(to)])
        hit = v == np.repeat(top, size, 0)
        share = hit / np.repeat(np.add.reduceat(hit, start).astype(F), size, 0)
        back = np.zeros_like(x.v)
        np.add.at(back, rows, g[to] * share.astype(F))
        x.add(back)
    return T(out, (x,), f)


def mean(x: T, rows: np.ndarray, to: np.ndarray, n: int) -> T:
    out = np.zeros((n, x.v.shape[1]), F)
    if not len(rows):
        return T(out)
    start = np.flatnonzero(np.r_[True, to[1:] != to[:-1]])
    size = np.diff(np.r_[start, len(to)]).astype(F)[:, None]
    out[to[start]] = np.add.reduceat(x.v[rows], start) / size
    per = np.zeros((n, 1), F)
    per[to[start]] = 1 / size

    def f(g):
        back = np.zeros_like(x.v)
        np.add.at(back, rows, (g * per)[to])
        x.add(back)
    return T(out, (x,), f)


def take(x: T, at: np.ndarray) -> T:
    def f(g):
        back = np.zeros_like(x.v)
        np.add.at(back, at, g)
        x.add(back)
    return T(x.v[at], (x,), f)


class Batch:
    def __init__(self, tables: list[dict], use: np.ndarray, mid: np.ndarray, scale: np.ndarray):
        size = [len(t["nodes"]) for t in tables]
        self.n, self.k = sum(size), len(tables)
        self.start = np.cumsum([0, *size])
        self.of = np.repeat(np.arange(self.k), size)
        self.x = np.clip((np.concatenate([t["x"][:, use] for t in tables]).astype(F) - mid) / scale, -8, 8)
        self.y = np.concatenate([t["y"] for t in tables])
        self.healthy = np.array([t["healthy"] for t in tables])
        e = np.concatenate([t["edges"] + a for t, a in zip(tables, self.start)]) if tables else np.zeros((0, 2), int)
        a, b = e[np.argsort(e[:, 0], kind="stable")], e[np.argsort(e[:, 1], kind="stable")]
        self.asks, self.asked = (a[:, 1], a[:, 0]), (b[:, 0], b[:, 1])  # (rows to read, the row they belong to)
        self.all = np.arange(self.n)
        self.weight = np.array([t.get("weight", 1.0) for t in tables], F)
        self.prior = np.concatenate([t["prior"] for t in tables]).astype(F)[:, None] if "prior" in tables[0] else None


class Net:
    """rounds = 0: every service by itself, next to the most and the mean of all (a set network). rounds > 0: services also hear from those they ask and those that ask them."""

    def __init__(self, columns: int, width: int = 48, rounds: int = 0, seed: int = 0, p: float = 0.1, context: bool = True, prior: bool = False):
        self.shape = dict(columns=columns, width=width, rounds=rounds, context=context, prior=prior)
        self.p, r = p, np.random.default_rng(seed)
        self.w: dict[str, T] = {}

        def layer(name, a, b, gain=1.0):
            self.w[name + ".w"], self.w[name + ".b"] = T((r.standard_normal((a, b)) * gain / a ** 0.5).astype(F)), T(np.zeros(b, F))

        def scale(name, a):
            self.w[name + ".s"], self.w[name + ".m"] = T(np.ones(a, F)), T(np.zeros(a, F))
        layer("in", columns, width)
        scale("in", width)
        parts = 1 + 2 * context
        for i in range(rounds):
            layer(f"r{i}", width * (5 + 2 * context), width)
            scale(f"r{i}", width)
        layer("mix", width * parts, width)
        scale("mix", width)
        layer("out", width, 1, 0.1)
        layer("none", width * 2, width // 2)
        layer("none2", width // 2, 1, 0.1)
        if prior:
            self.w["prior"] = T(np.ones((1, 1), F))
            self.w["prior.b"] = T(np.zeros(1, F))

    def step(self, name: str, x: T, r) -> T:
        w = self.w
        return drop(relu(norm(linear(x, w[name + ".w"], w[name + ".b"]), w[name + ".s"], w[name + ".m"])), self.p, r)

    def scores(self, b: Batch, r=None) -> tuple[T, T]:
        w, s = self.w, self.shape
        h = self.step("in", T(b.x), r)
        whole = lambda h: [take(most(h, b.all, b.of, b.k), b.of), take(mean(h, b.all, b.of, b.k), b.of)] if s["context"] else []
        for i in range(s["rounds"]):
            parts = [h, most(h, *b.asks, b.n), mean(h, *b.asks, b.n), most(h, *b.asked, b.n), mean(h, *b.asked, b.n), *whole(h)]
            h = plus(h, self.step(f"r{i}", cat(parts), r))
        h = plus(h, self.step("mix", cat([h, *whole(h)]), r))
        z = linear(h, w["out.w"], w["out.b"])
        if s["prior"]:
            z = plus(z, linear(T(b.prior), w["prior"], w["prior.b"]))
        none = linear(relu(linear(cat([most(h, b.all, b.of, b.k), mean(h, b.all, b.of, b.k)]), w["none.w"], w["none.b"])), w["none2.w"], w["none2.b"])
        return z, none

    def beliefs(self, b: Batch) -> tuple[np.ndarray, np.ndarray]:
        z, none = self.scores(b)
        return shares(z.v[:, 0], none.v[:, 0], b)

    def loss(self, b: Batch, r=None) -> T:
        z, none = self.scores(b, r)
        p, q = shares(z.v[:, 0], none.v[:, 0], b)
        good = np.add.reduceat(p * b.y, b.start[:-1])
        inside = np.where(b.healthy, q, good)
        c = b.weight / b.weight.sum()
        value = -(c * np.log(np.maximum(inside, 1e-7))).sum()

        def f(_):
            share = np.where(b.healthy[b.of], 0.0, p * b.y / np.maximum(good[b.of], 1e-7))
            z.add((c[b.of] * (p - share)).astype(F)[:, None])
            none.add((c * (q - b.healthy)).astype(F)[:, None])
        return T(np.asarray(value), (z, none), f)

    def numbers(self) -> dict[str, np.ndarray]:
        return {k: t.v for k, t in self.w.items()}


def shares(z: np.ndarray, none: np.ndarray, b: Batch) -> tuple[np.ndarray, np.ndarray]:
    top = np.maximum(np.maximum.reduceat(z, b.start[:-1]), none)
    e, q = np.exp(z - top[b.of]), np.exp(none - top)
    total = np.add.reduceat(e, b.start[:-1]) + q
    return e / total[b.of], q / total


class Adam:
    def __init__(self, w: dict[str, T], rate: float, decay: float = 1e-4):
        self.w, self.rate, self.decay, self.t = w, rate, decay, 0
        self.m, self.v = {k: np.zeros_like(t.v) for k, t in w.items()}, {k: np.zeros_like(t.v) for k, t in w.items()}

    def step(self, rate: float) -> None:
        self.t += 1
        size = sum(float((t.g ** 2).sum()) for t in self.w.values() if t.g is not None) ** 0.5
        cut = min(1.0, 2.0 / (size + 1e-9))
        for k, t in self.w.items():
            if t.g is None:
                continue
            g = t.g.reshape(t.v.shape) * cut
            self.m[k] = 0.9 * self.m[k] + 0.1 * g
            self.v[k] = 0.999 * self.v[k] + 0.001 * g * g
            t.v = (t.v - rate * (self.m[k] / (1 - 0.9 ** self.t) / (np.sqrt(self.v[k] / (1 - 0.999 ** self.t)) + 1e-8) + (self.decay * t.v if k.endswith(".w") else 0))).astype(F)
            t.g = None


if __name__ == "__main__":  # are the errors passed back rightly? Held against small shifts of every kind of number
    F = np.float64
    r = np.random.default_rng(0)
    made = []
    for i in range(5):
        n = int(r.integers(2, 6))
        y = np.zeros(n, bool)
        y[0] = i != 2
        made.append(dict(nodes=list(range(n)), x=r.standard_normal((n, 7)), y=y, healthy=i == 2, edges=np.array([(a, c) for a in range(n) for c in range(a + 1, n) if r.random() < 0.6], int).reshape(-1, 2), prior=r.standard_normal(n)))
    b = Batch(made, np.arange(7), np.zeros(7), np.ones(7))
    for shape in (dict(rounds=0), dict(rounds=2), dict(rounds=1, prior=True), dict(rounds=0, context=False)):
        net = Net(7, 6, seed=1, **shape)
        backward(net.loss(b))
        worst = 0.0
        for k, t in net.w.items():
            flat, g = t.v.reshape(-1), (t.g if t.g is not None else np.zeros_like(t.v)).reshape(-1)
            for j in r.integers(0, len(flat), 4):
                old = flat[j]
                flat[j] = old + 1e-5
                up = float(net.loss(b).v)
                flat[j] = old - 1e-5
                down = float(net.loss(b).v)
                flat[j] = old
                worst = max(worst, abs((up - down) / 2e-5 - g[j]))
        print(shape, "largest difference", worst)
