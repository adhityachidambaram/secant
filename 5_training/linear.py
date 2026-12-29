"""Is it the network, or only the new numbers? A linear model over all the numbers with the same loss, the same mix and the same copies."""
import sys
import numpy as np
import nets, train

class Linear(nets.Net):
    def __init__(self, columns, width=0, rounds=0, seed=0, p=0.0, context=False, prior=False):
        self.shape, self.p, self.w = dict(columns=columns, width=width, rounds=rounds, context=context, prior=False), 0.0, {}
        self.w["out.w"], self.w["out.b"] = nets.T(np.zeros((columns, 1), np.float32)), nets.T(np.zeros(1, np.float32))
        self.w["none.w"], self.w["none.b"] = nets.T(np.zeros((columns * 2, 1), np.float32)), nets.T(np.zeros(1, np.float32))
    def scores(self, b, r=None):
        x = nets.T(b.x)
        both = nets.cat([nets.most(x, b.all, b.of, b.k), nets.mean(x, b.all, b.of, b.k)])
        return nets.linear(x, self.w["out.w"], self.w["out.b"]), nets.linear(both, self.w["none.w"], self.w["none.b"])
train.Net = Linear
if __name__ == "__main__":
    train.main()
