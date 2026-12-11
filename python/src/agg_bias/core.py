"""Rows of Z supply inputs to column industries; shock draws are rows."""
from dataclasses import dataclass
import numpy as np


def _array(x):
    a = np.asarray(x, dtype=float)
    if not np.all(np.isfinite(a)):
        raise ValueError("Inputs must be finite")
    return a


def make_G(group):
    """Return membership matrix; columns follow sorted unique labels."""
    a = np.asarray(group)
    if a.ndim != 1 or a.size == 0:
        raise ValueError("group must be a nonempty vector")
    if any(v is None or (isinstance(v, float) and not np.isfinite(v)) for v in a):
        raise ValueError("Missing group labels")
    _, labels = np.unique(a, return_inverse=True)
    return np.eye(labels.max() + 1)[labels]


@dataclass
class IOModel:
    """Balanced demand model with x = rowSums(Z) + f and L = (I-A)^-1."""
    Z: object
    f: object
    model_type = "quantity"

    def __post_init__(self):
        self.Z, self.f = _array(self.Z).copy(), _array(self.f).copy()
        n = self.f.size
        if self.f.shape != (n,) or self.Z.shape != (n, n) or n == 0:
            raise ValueError("Z must be square and f a matching vector")
        self.n = n
        self.x = self.Z.sum(axis=1) + self.f
        if np.any(self.x <= 0):
            raise ValueError("Every baseline industry output must be positive")
        self.A = self.Z / self.x
        try:
            self.L = np.linalg.solve(np.eye(n) - self.A, np.eye(n))
        except np.linalg.LinAlgError as exc:
            raise ValueError("I-A is singular") from exc

    def aggregate(self, group):
        """Sum flows and final demand into the proposed groups."""
        G = make_G(group)
        if G.shape[0] != self.n:
            raise ValueError("group length must match industries")
        return IOModel(G.T @ self.Z @ G, G.T @ self.f)

    def bias_matrix(self, group):
        """M = G' L - L* G'; positive error means detailed minus aggregate."""
        agg = self.aggregate(group)
        G = make_G(group)
        return G.T @ self.L - agg.L @ G.T

    def expected_bias(self, group, mu=None, covariance=None, weights=None):
        """Expected squared error using the model's default shock process.

        IOModel defaults to covariance diag(f**2); PriceModel defaults to
        shock_sd**2 * I for unit-cost changes. Both default means are zero.

        Rung 2: supply mean and covariance. Rung 3: supply the exact shock
        as mu and an all-zero covariance. Priority weights are industry-level;
        each group's weight is its maximum member priority, as in the notebook.
        """
        return _prepare_objective(self, mu, covariance, weights)(group)

    def bias_share(self, group, shocks):
        """Per-draw L1 error divided by L1 detailed response; zero gives NaN."""
        shocks = _array(shocks)
        if shocks.ndim != 2 or shocks.shape[1] != self.n:
            raise ValueError("shocks must have draws in rows and industries in columns")
        truth = shocks @ self._grouped_response_map(group).T
        denom = np.abs(truth).sum(axis=1)
        return np.divide(np.abs(shocks @ self.bias_matrix(group).T).sum(axis=1), denom,
                         out=np.full(len(shocks), np.nan), where=denom > 0)

    def _grouped_response_map(self, group):
        return make_G(group).T @ self.L

    def _default_covariance(self):
        return np.diag(self.f**2)


class PriceModel(IOModel):
    """Leontief price model with unit-cost shocks and baseline prices of one.

    Price changes are L.T @ delta_v. Sector cost/price changes use output
    weights W = diag(1/x_group) @ G.T @ diag(x). Bias and expected_bias value
    sector price errors at baseline output, so RMS bias is in monetary units.
    Default moments are zero mean and shock_sd**2 * I (shock_sd=0.01).
    Supplied mu/covariance must also describe unit-cost changes, not dollar
    changes. Optimize/frontier/selection work with this model unchanged.
    """
    model_type = "price"

    def __init__(self, Z, f, shock_sd=0.01):
        if not np.isscalar(shock_sd) or not np.isfinite(shock_sd) or shock_sd < 0:
            raise ValueError("shock_sd must be finite and nonnegative")
        super().__init__(Z, f)
        self.shock_sd = float(shock_sd)

    def aggregate(self, group):
        G = make_G(group)
        if G.shape[0] != self.n:
            raise ValueError("group length must match industries")
        return PriceModel(G.T @ self.Z @ G, G.T @ self.f, self.shock_sd)

    def _grouped_response_map(self, group):
        G = make_G(group)
        if G.shape[0] != self.n:
            raise ValueError("group length must match industries")
        return (G.T * self.x) @ self.L.T

    def _default_covariance(self):
        return np.eye(self.n) * self.shock_sd**2

    def bias_matrix(self, group):
        """Monetary price-error map: G.T Dx L.T - DX Lstar.T W."""
        aggregate = self.aggregate(group)
        weighted_sum = make_G(group).T * self.x
        W = weighted_sum / aggregate.x[:, None]
        return weighted_sum @ self.L.T - aggregate.x[:, None] * (aggregate.L.T @ W)

    def price_response(self, shocks, group=None, *, aggregated=False, monetary=False):
        """Return price changes for a vector or rows of unit-cost shocks.

        Without group: detailed industry prices. With group: output-weighted
        detailed prices, or coarse-model prices if aggregated=True. Setting
        monetary=True multiplies prices by industry/sector baseline output.
        At baseline prices of one, multiply the default result by 100 for %.
        """
        shocks = _array(shocks)
        if shocks.ndim not in (1, 2) or shocks.shape[-1] != self.n:
            raise ValueError("shocks must be a vector or rows of unit-cost shocks matching industries")
        if group is None:
            if aggregated:
                raise ValueError("aggregated=True requires group")
            operator, output = self.L.T, self.x
        else:
            aggregate = self.aggregate(group)
            W = (make_G(group).T * self.x) / aggregate.x[:, None]
            operator = aggregate.L.T @ W if aggregated else W @ self.L.T
            output = aggregate.x
        result = shocks @ operator.T
        return result * output if monetary else result


def _prepare_objective(model, mu, covariance, weights):
    # Validate fixed moments once per search, rather than at every trial move.
    mean = np.zeros(model.n) if mu is None else _array(mu)
    S = model._default_covariance() if covariance is None else _array(covariance)
    if mean.shape != (model.n,) or S.shape != (model.n, model.n):
        raise ValueError("Shock moments have incorrect dimensions")
    if not np.allclose(S, S.T) or np.linalg.eigvalsh(S).min() < -1e-10 * max(1, np.linalg.norm(S, 2)):
        raise ValueError("covariance must be symmetric positive semidefinite")
    priorities = None if weights is None else _array(weights)
    if priorities is not None and (priorities.shape != (model.n,) or np.any(priorities < 0)):
        raise ValueError("weights must be nonnegative industry priorities")

    def objective(group):
        M = model.bias_matrix(group)
        if priorities is not None:
            G = make_G(group)
            w = [priorities[G[:, j] == 1].max() for j in range(G.shape[1])]
            M = M * np.sqrt(w)[:, None]
        return max(0., float(np.sum((M @ mean)**2) + np.sum((M @ S) * M)))

    return objective


def optimize(model, k, mu=None, covariance=None, *, starts=None, n_random=5,
             seed=1, max_pass=20, tolerance=1e-9, weights=None,
             closed=(), must_link=(), cannot_link=()):
    """Multistart greedy search; constraints use ZERO-based industry indices.

    closed blocks occupy exclusive groups; must_link blocks may share groups.
    Blocks must be disjoint. Returns best assignment and diagnostics for every
    start. Group labels in results are 1..k. No global optimum is guaranteed.
    """
    n = model.n
    for value, name, minimum in [(k, "k", 1), (n_random, "n_random", 0), (max_pass, "max_pass", 1)]:
        if not isinstance(value, (int, np.integer)) or value < minimum:
            raise ValueError(f"{name} must be an integer >= {minimum}")
    if k > n or not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Invalid k or tolerance")
    blocks = [list(b) for b in list(closed) + list(must_link)]
    members = [i for b in blocks for i in b]
    pairs = [list(p) for p in cannot_link]
    if any(not b for b in blocks) or len(set(members)) != len(members):
        raise ValueError("Constraint blocks must be nonempty and disjoint")
    if any(not isinstance(i, (int, np.integer)) or i < 0 or i >= n for i in members + [i for p in pairs for i in p]):
        raise ValueError("Constraint indices out of range")
    if any(len(p) != 2 or p[0] == p[1] for p in pairs):
        raise ValueError("cannot_link requires distinct pairs")
    p = len(closed)
    units = blocks[p:] + [[i] for i in range(n) if i not in members]
    groups = list(range(p + 1, k + 1))
    if p > k or len(units) < len(groups) or (units and not groups):
        raise ValueError("Insufficient groups or movable units")

    def valid(a):
        return (all(a[i] != a[j] for i, j in pairs)
                and all(len(set(a[b])) == 1 for b in blocks)
                and all(np.array_equal(np.flatnonzero(a == a[b[0]]), np.sort(b)) for b in blocks[:p]))

    rng = np.random.default_rng(seed)
    initial = [] if starts is None else [np.asarray(a).copy() for a in starts]
    for _ in range(n_random):
        for attempt in range(1000):
            a = np.zeros(n, dtype=int)
            for j, b in enumerate(blocks[:p]):
                a[b] = j + 1
            labels = rng.permutation(np.resize(groups, len(units))) if units else []
            for unit, label in zip(units, labels):
                a[unit] = label
            if valid(a):
                initial.append(a)
                break
        else:
            raise ValueError("No feasible start found in 1000 attempts; this is not proof of infeasibility")
    if not initial:
        raise ValueError("Provide starts or n_random > 0")
    objective = _prepare_objective(model, mu, covariance, weights)
    runs = []
    for a in initial:
        if a.shape != (n,) or set(a) != set(range(1, k + 1)) or not valid(a):
            raise ValueError("Invalid starting partition or violated constraint")
        a = a.astype(int)
        movable_groups = [g for g in range(1, k + 1) if g not in {a[b[0]] for b in blocks[:p]}]
        loss = objective(a)
        history = [loss]
        for pass_index in range(max_pass):
            improved = False
            for unit in units:
                old = a[unit[0]]
                if np.sum(a == old) == len(unit):
                    continue
                target = old
                for g in movable_groups:
                    if g == old:
                        continue
                    trial = a.copy()
                    trial[unit] = g
                    if not valid(trial):
                        continue
                    value = objective(trial)
                    if value < loss - tolerance:
                        loss, target = value, g
                if target != old:
                    a[unit] = target
                    improved = True
            history.append(loss)
            if not improved:
                break
        runs.append(dict(group=a.copy(), loss=loss, converged=not improved,
                         passes=pass_index + 1, history=history))
    best = min(runs, key=lambda r: r['loss'])
    return dict(group=best['group'].copy(), loss=best['loss'], model_type=model.model_type,
                rms_bias=np.sqrt(best['loss']), runs=runs)


def frontier(model, ks, mu=None, covariance=None, **kwargs):
    """Equal-budget searches at each K; report raw and cumulative best RMS.

    Cumulative best is descriptive and need not be feasible at the current K.
    No automatic knee selection or monotonicity of raw local optima is assumed.
    """
    ks = sorted(set(ks))
    if not ks:
        raise ValueError("ks cannot be empty")
    rows = []
    best = np.inf
    previous = None
    for k in ks:
        fit = optimize(model, k, mu, covariance, **kwargs)
        rms = fit['rms_bias']
        best = min(best, rms)
        gain = np.nan if previous is None or previous == 0 else 100 * (previous-rms)/previous
        rows.append(dict(k=k, rms_bias=rms, best_so_far=best, marginal_gain_pct=gain,
                         model_type=model.model_type, fit=fit))
        previous = rms
    return rows
