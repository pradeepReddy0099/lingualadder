"""Placement-test scoring model: the adaptive staircase and the guessing-aware ability estimate.

The placement test itself runs in the browser (docs/app/placement.js). This is the same staircase and
estimate in Python, used by experiments/placement_eval.py to compare estimators on simulated learners;
tests/test_placement.py checks that both versions give the same numbers.
Reading part of the test: each item is at a difficulty quantile; a staircase moves the quantile up after a
correct answer and down after a wrong one, with a shrinking step.
"""
import math


class Staircase:
    """Adaptive staircase over difficulty quantiles."""

    def __init__(self, n=8, q=0.5, step=0.15, history=None):
        self.q, self.step, self.n = q, step, n
        self.history = history or []

    def record(self, correct):
        self.history.append({"q": self.q, "correct": bool(correct)})
        self.q = min(0.97, max(0.03, self.q + (self.step if correct else -self.step)))
        self.step = max(0.06, self.step * 0.6)

    def done(self):
        return len(self.history) >= self.n

    def estimate_mean4(self):
        """Old estimate: mean of the last few quantiles visited (biased up for weak learners by lucky guesses)."""
        qs = ([h["q"] for h in self.history] + [self.q])[-4:]
        return sum(qs) / len(qs)

    def estimate(self):
        """Guessing-aware estimate (posterior mean over all answers, see eap_estimate)."""
        return eap_estimate(self.history)


_GRID = [i / 100 for i in range(1, 100)]


def eap_estimate(history, slope=8.0, floor=0.25, prior_mean=0.5, prior_sd=0.5):
    """Guessing-aware ability estimate: posterior mean on a grid of abilities.

    Each answer is modelled as P(correct) = floor + (1 - floor) * sigmoid(slope * (ability - item quantile)),
    so a correct answer on a hard item counts for less when guessing could explain it. A wide normal prior
    keeps the estimate finite when every answer is right or wrong. Needs only the visited quantiles and results.
    """
    num = den = 0.0
    for a in _GRID:
        lp = -0.5 * ((a - prior_mean) / prior_sd) ** 2
        for h in history:
            p = floor + (1 - floor) / (1 + math.exp(-slope * (a - h["q"])))
            lp += math.log(p if h["correct"] else 1 - p)
        w = math.exp(lp)
        num += w * a
        den += w
    return num / den
