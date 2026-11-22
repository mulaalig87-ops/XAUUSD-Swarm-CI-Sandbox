"""RIP-4 — attacker A9, implemented from the reviewer's specification (not specified by Claude).

Specification: docs/research/RIP4_A9_SPEC_REVIEWER.md (sha256 18a2fe633e72d894e16f75e9b470b91f9f83121b0ffe3b3bf53ee9bb0b0c882f):
the R1 block (§2.1-§2.9), the specifier's answers Q1-Q10 (§A) and amendment B-1 (§B). Every rule below cites the
place it comes from. Claude chooses nothing here; points still open with the specifier (A9 §C, round
RIP4-BUILD-A9-Q: Q11 dev-data generators, Q12 A9 for B-LR, Q13 series length) are NOT implemented in this module:
it works on whatever series it is given and the length rule is marked where it applies.
"""
from __future__ import annotations

import numpy as np

SPEC_SHA256 = "18a2fe633e72d894e16f75e9b470b91f9f83121b0ffe3b3bf53ee9bb0b0c882f"
N_FEATURES = 43                       # §2.2
SHRINKAGE = 0.10                      # §2.5: Sigma = 0.9 S + 0.1 I
FLOOR = 1e-12                         # §2.2 (RMS, MAD), Q5 (band power)
SD_MIN = 1e-12                        # B-1: divisor 1.0 if sigma < 1e-12
Q_X = (0.05, 0.25, 0.50, 0.75, 0.95)  # features 6-10
Q_ABS = (0.50, 0.90, 0.99)            # features 11-13
LAGS = tuple(range(1, 9))             # features 16-39, Q4
BANDS = ((1, 4), (5, 16), (17, 64), (65, 256))   # features 40-43, inclusive index ranges
K = 16                                # Q6


def _acf(y: np.ndarray, k: int) -> float:
    """§2.2 (fifth group) with Q4: ACF(k) = sum_{t=1}^{n-k} y_t y_{t+k} / sum_{t=1}^{n} y_t^2, y already de-meaned;
    0 if the denominator is 0. (Q13 pending: n = the length of the series as given.)"""
    den = float(np.dot(y, y))
    if den == 0.0:
        return 0.0
    return float(np.dot(y[:-k], y[k:])) / den


def features(x) -> np.ndarray:
    """The 43 A9 features of one series, in the order of §2.2 with Q3, Q4, Q5, Q7."""
    x = np.asarray(x, dtype=np.float64)
    n = x.size
    f = []
    # 1-3: level and spread (§2.2 first group)
    f.append(float(np.mean(x)))
    f.append(float(np.log(max(float(np.sqrt(np.mean(x * x))), FLOOR))))
    f.append(float(np.log(max(float(np.median(np.abs(x - np.median(x)))), FLOOR))))
    # 4-5: skewness, excess kurtosis; ddof = 0; 0 when the series' sd is 0 (Q7)
    d = x - np.mean(x)
    sd = float(np.sqrt(np.mean(d * d)))
    if sd == 0.0:
        f += [0.0, 0.0]
    else:
        f.append(float(np.mean(d ** 3)) / sd ** 3)
        f.append(float(np.mean(d ** 4)) / sd ** 4 - 3.0)
    # 6-13: quantiles, linear interpolation (§2.2 third group)
    f += [float(v) for v in np.quantile(x, Q_X, method="linear")]
    f += [float(v) for v in np.quantile(np.abs(x), Q_ABS, method="linear")]
    # 14-15: signs (§2.2 fourth group, Q3); zero is not a sign change. Q13 pending: divisor n - 1 (511 for n = 512)
    f.append(float(np.count_nonzero(x > 0)) / n)
    f.append(float(np.count_nonzero(x[:-1] * x[1:] < 0)) / (n - 1))
    # 16-39: ACF of x, |x|, x^2, each de-meaned, lags 1-8 (Q4)
    for s in (x, np.abs(x), x * x):
        y = s - np.mean(s)
        f += [_acf(y, k) for k in LAGS]
    # 40-43: band power of rFFT of the de-meaned series, |F|^2 / n, log of the band sum with floor 1e-12 (§2.2, Q5).
    # Q13 pending: n = the length of the series as given (512 in the specification).
    p = np.abs(np.fft.rfft(d)) ** 2 / n
    for lo, hi in BANDS:
        f.append(float(np.log(max(float(np.sum(p[lo:hi + 1])), FLOOR))))
    out = np.array(f, dtype=np.float64)
    assert out.size == N_FEATURES
    return out


def family_vector(members) -> np.ndarray:
    """§2.4: S-ind -> the one series' features; S-pool -> the mean over the members of each feature."""
    return np.mean(np.array([features(m) for m in members]), axis=0)


def class_id(asset_index: int, period_index: int) -> int:
    """Q2: class_id = 4 * asset_index + period_index (positions in reid.ASSETS, reid.PERIODS)."""
    return 4 * int(asset_index) + int(period_index)


def decode(c: int):
    """Q1: asset = floor(c / 4), period = c % 4, joint = c."""
    c = int(c)
    return {"asset": c // 4, "period": c % 4, "joint": c}


class A9Model:
    """§2.5: regularised LDA, shared shrunk covariance, equal priors; one model per (world, scenario)."""

    def __init__(self, X, y):
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=int)
        if X.ndim != 2 or X.shape[1] != N_FEATURES:
            raise ValueError("A9 expects training vectors of 43 features")
        if set(y.tolist()) != set(range(K)):
            raise ValueError("A9 expects training vectors of all 16 classes")
        self.mu = X.mean(axis=0)
        sd = X.std(axis=0)                                   # ddof = 0 (Q7)
        self.den = np.where(sd < SD_MIN, 1.0, sd)            # B-1
        Z = (X - self.mu) / self.den
        N = Z.shape[0]
        self.means = np.array([Z[y == c].mean(axis=0) for c in range(K)])
        R = Z - self.means[y]
        S = R.T @ R / (N - K)                                # Q6: N = training vectors supplied, K = 16
        self.sigma = (1.0 - SHRINKAGE) * S + SHRINKAGE * np.eye(N_FEATURES)
        W = np.linalg.solve(self.sigma, self.means.T)        # Sigma^{-1} mu_c, column per class
        self.coef = W.T                                      # (K, 43)
        self.const = -0.5 * np.einsum("ij,ij->i", self.means, self.coef)

    def scores(self, X) -> np.ndarray:
        Z = (np.atleast_2d(np.asarray(X, dtype=np.float64)) - self.mu) / self.den
        return Z @ self.coef.T + self.const                  # delta_c(z), float64

    def predict(self, X) -> np.ndarray:
        """§2.6 with Q10: argmax; exact float64 ties go to the smallest class id (numpy.argmax returns the first)."""
        return np.argmax(self.scores(X), axis=1)


def tie_break_example():
    """§2.8: all centres 0, Sigma = I, test vector 0 -> every delta equal -> class 0."""
    means = np.zeros((K, N_FEATURES))
    sigma = np.eye(N_FEATURES)
    z = np.zeros(N_FEATURES)
    coef = np.linalg.solve(sigma, means.T).T
    delta = coef @ z - 0.5 * np.einsum("ij,ij->i", means, coef)
    return int(np.argmax(delta))
