# agg-bias 0.3.0 (Python)

Input-output aggregation with shock-aware bias, constrained multistart search,
sector-count selection, and diagnostic plots. NumPy is required; Matplotlib is
optional. Python 3.9 or later is supported.

## Install

From a checkout of `HamidBekamiri/aggBias`:

```sh
python3 -m pip install './python[plot]'
```

Or install the tagged Python release directly:

```sh
python3 -m pip install 'agg-bias[plot] @ git+https://github.com/HamidBekamiri/aggBias.git@python-v0.3.0#subdirectory=python'
```

For numerical calculations without plots, omit `[plot]`. This package is
distributed through GitHub and release files; no PyPI publication is implied.

## Small input / process / output example

```python
from agg_bias import IOModel, optimize, frontier, select_aggregation_level
from agg_bias import plot_frontier, plot_search

# Rows supply inputs to column industries. Final demand is in the same units.
model = IOModel([[10, 2, 1], [3, 12, 2], [1, 3, 8]], [20, 25, 15])
fit = optimize(model, k=2, n_random=10, seed=1)
print(fit['group'], fit['rms_bias'])
print(model.aggregate(fit['group']).Z)

results = frontier(model, range(1, 4), n_random=20, max_pass=20, seed=1)
choice = select_aggregation_level(results)
print(choice['k'], choice['reason'])
ax = plot_frontier(results, selection=choice)
ax.figure.savefig('frontier.png', dpi=140, bbox_inches='tight')
if choice['fit'] is not None:
    plot_search(choice['fit']).figure.savefig('search.png', bbox_inches='tight')
```

Industry 1 stays separate and industries 2 and 3 merge (group numbers can be
permuted). RMS bias is approximately 0.3874631. Aggregated flows are
`[[10, 3], [4, 25]]`, with final demand `[20, 40]`.

## API

| Function | Input and output |
| --- | --- |
| `IOModel(Z, f)` | Validates flows and demand; stores output `x`, coefficients `A`, and Leontief inverse `L`. |
| `PriceModel(Z, f, shock_sd=0.01)` | Leontief price model; same baseline, output-weighted aggregation and unit-cost shocks. |
| `price.price_response(shocks, group=None, aggregated=False, monetary=False)` | Detailed, output-weighted detailed, or coarse price changes; optional valuation at baseline output. |
| `make_G(group)` | Group labels to a membership matrix; columns use sorted labels. |
| `model.aggregate(group)` | Returns the group-level IOModel. |
| `model.bias_matrix(group)` | Returns `G.T @ L - L_aggregate @ G.T`. |
| `model.expected_bias(group, mu=None, covariance=None, weights=None)` | Expected squared aggregation error. |
| `model.bias_share(group, shocks)` | Per-draw L1 error / L1 detailed response; draws are rows. Zero response returns NaN. |
| `optimize(model, k, ...)` | Best found group labels, loss, RMS bias, and every start's history/convergence. |
| `frontier(model, ks, ...)` | List of dictionaries containing K, raw RMS, cumulative best, marginal gain, and fit. |
| `select_aggregation_level(results, method='elbow', ...)` | Suggested K, reason, elbow strength, nonmonotone flag, scored rows, and selected fit. |
| `plot_frontier(results, type='bias', selection=None, ax=None)` | Raw bias or `type='gain'` percentage gains; returns Matplotlib Axes. |
| `plot_search(fit, ax=None, legend=None)` | Per-start RMS bias by pass, with convergence endpoints; returns Axes. |

`k` is required; there is no default of 10. Local search does not guarantee a
global optimum. Use the same `n_random`, `max_pass`, moments and constraints for
every K. Seeds are local; identical R and Python seeds do not give identical
random starts. Group labels in both languages are 1..K, but Python constraint
indices are **zero-based**.

## Select K

The elbow is the largest normalized interior gap below the endpoint chord,
using actual K spacing and endpoint bias reduction. A gap must exceed
`min_strength=0.05`. Fewer than three points, flat/increasing endpoints, or a
weak bend return `k=None` and `fit=None`. Raw results are used; negative gains
remain visible, and `nonmonotone=True` signals increases in the searched curve.
This is a heuristic balance of size and bias that depends on the tested range.

An explicit error limit selects the smallest tested K meeting that limit:

```python
choice = select_aggregation_level(results, 'threshold', max_bias=1.0)
```

This also returns None if the limit is unmet. Bias is in input monetary units,
not a percent. Marginal gains compare adjacent tested K, which may be nonconsecutive.

## Price model: select groups and K for price-response accuracy

```python
from agg_bias import PriceModel, frontier, select_aggregation_level, plot_frontier

price = PriceModel(model.Z, model.f, shock_sd=0.01)
price_front = frontier(price, range(1, 4), n_random=20, max_pass=20, seed=1)
price_choice = select_aggregation_level(price_front)
print(price_choice['k'], price_choice['reason'])
plot_frontier(price_front, selection=price_choice)
print(price.price_response([0.01, 0, 0]))  # fractional price changes
```

The price response is `delta_p = L.T @ delta_v`, where `delta_v` changes primary
input costs per unit of output. Baseline prices equal one; an input shock of
0.01 is a cost increase of one percent of baseline output price. Multiply price
responses by 100 for percentage changes. Quantities, technical coefficients and
imported-input prices are held fixed.

For grouping G, let `Dx=diag(x)`, `DX=diag(G.T @ x)`, and
`W=inv(DX) @ G.T @ Dx`. Sector cost shocks are `W @ delta_v`, not sums.
Detailed sector prices are `W @ L.T @ delta_v`; coarse prices are
`L_aggregate.T @ W @ delta_v`. The monetary bias operator is
`M=G.T @ Dx @ L.T - DX @ L_aggregate.T @ W`.

The same expected squared bias formula and optimizer operate on M. The price
default is mean zero and covariance `shock_sd**2 * I`, following the manuscript's
independent unit-cost shock benchmark. Supplied means/covariances must also be
in unit-cost units. Omitting covariance retains that default even when mu is
given. For one known shock, use `mu=shock` and explicitly zero covariance.
`bias_share` compares monetary price-response errors to the detailed monetary
response; zero responses return NaN. `aggregate()` preserves PriceModel and
shock_sd. `price_response(..., monetary=True)` gives responses valued at baseline
output rather than fractional prices.

The quantity and price models generally prefer different partitions and can
suggest different K. Compare groupings within each objective under the same
shock distribution. Raw quantity and price RMS scores under different shock
assumptions are not a common accuracy ranking. A final-demand-weighted price
index can be preserved exactly while sector prices still have aggregation bias.

The implementation follows the US unit-cost price equations in the supplied
manuscript, including output weighting. The equivalent level-cost/Ghosh
representation uses dollar cost changes `Dx @ delta_v`; its moments must be
transformed as well. Simply transposing L inside the quantity objective would
use the wrong shock aggregation and units.

For the complete 71-industry comparison, run:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 examples/python_price_us.py
```

It computes both frontiers with the same settings, selects their elbows,
cross-evaluates both groupings at the price-selected K, applies an illustrative
1% unit-cost increase to utilities, and exports groupings, flows, price responses,
search diagnostics and six-panel PNG/PDF plots. If no price elbow is found, the
summary keeps `price_selected_k=null` and clearly labels an illustration fit.

## Shock information and constraints

The quantity default uses `mu=0`, `covariance=diag(f**2)`. The PriceModel default
instead uses unit-cost moments as explained above. Supply both estimated moments
for shock-informed analysis; a single table does not supply a historical shock
distribution. For one known shock, use that shock as `mu` and explicitly
zero covariance. Omitting covariance always uses the neutral default.

```python
import numpy as np
shock = np.array([1., 2., -1.])
known = optimize(model, 2, mu=shock, covariance=np.zeros((3, 3)), seed=1)
constrained = optimize(model, 2, closed=[[0]], must_link=[[1, 2]],
                       weights=[2., 1., 1.], seed=1)
```

Closed blocks occupy exclusive groups; must-link blocks move together;
cannot-link pairs stay apart. Blocks must be disjoint. Priority weights are
nonnegative industry priorities; each group's error weight is its largest
member priority. Weighted objectives have a different meaning from unweighted
bias. Balanced random starts may fail to find a feasible constraint partition;
that does not prove infeasibility. Supply feasible `starts` and `n_random=0`
when necessary.

## Full supplied US-data example

From the repository root, run:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 examples/python_us.py
```

The thread settings avoid excessive BLAS overhead on the small matrices in
local search. Defaults use all 71 industries, K=2..12, ten starts and at most
20 passes for every K. These settings are illustrative; broaden the K range
and strengthen the search when the frontier or convergence diagnostics warrant it.

The example loads `data/US_IO_2025_71.csv`, reconstructs final demand, searches
the neutral frontier, selects an elbow, aggregates the table, evaluates a 1%
government-purchase shock, reoptimizes for that exact shock, and demonstrates
hard constraints plus government-sector priorities. It writes:

- `frontier.csv`, `search_runs.csv`, and `summary.json` with settings and data hash.
- Industry mappings, aggregated transaction/demand tables and shock responses
  for neutral, known-shock and constrained fits.
- `diagnostics.png` and `diagnostics.pdf`: bias frontier, marginal gains,
  convergence, group sizes, shock responses, and aggregated flows.

If no K is selected, the summary retains `selected_k=null`; the largest-tested-K
fit is used only to illustrate the remaining calculations. Example:

```sh
python3 examples/python_us.py --ks 2 4 6 8 10 --n-random 20 --max-pass 30 --out results/us
```

The supplied table's extraction and rounding are described in `data/README.md`.
This example does not reproduce the paper's historically estimated shocks.

## Tests

```sh
PYTHONPATH=python/src python3 -m unittest discover -s python/tests -v
```

Tests cover the independent notebook-formula fixture shared with R, model
invariants, shock moments, constraints, deterministic search, closed-group label
invariance, elbow/threshold selection, optional plotting and plotted values.
