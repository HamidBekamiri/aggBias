# Price-model aggregation: full US-data comparison

Version 0.3.0 implements the supplied manuscript's Leontief price model in both
R and Python. This example uses the [supplied 71-industry table](../../data/README.md)
to optimize price-response accuracy and choose its number of aggregate sectors.

## Run

From a repository checkout:

```sh
python3 -m pip install './python[plot]'
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 examples/python_price_us.py
```

The recorded Python run used K=2..12, ten starts, at most 20 passes and seed 123
for both model directions. It ran with Python 3.9.23, NumPy 2.0.2 and Matplotlib
3.9.4. The Python default run takes about 2–3 minutes in the development
environment. For a smaller check, append `--ks 2 4 6 --n-random 2 --max-pass 3`.
The companion R example is `examples/R_price_us.R`; run it after installing R
aggBias 0.3.0. R and Python use different random generators, so equal numerical
equations do not imply identical searched partitions or elbows.

## Input and process

The baseline table supplies monetary flows Z and final demand f. The models
share `x = rowSums(Z) + f`, `A = Z diag(1/x)` and `L = (I-A)^-1`.

- Quantity responses are `delta_x = L delta_f`. The default final-demand shock
  distribution has mean zero and covariance `diag(f^2)` in monetary units.
- Price responses are `delta_p = L' delta_v`. Costs change per unit of output;
  default shocks have mean zero and covariance `0.01^2 I`. An input value of
  0.01 is a cost increase of one percent of baseline output price. Baseline
  industry prices are one; quantities and imported-input prices stay fixed.
- For groups G, output weights `W = diag(1/x*) G' diag(x)` average industry costs
  and prices. Detailed sector prices are `W L' delta_v`; coarse-model prices
  are `L*' W delta_v`. Multiplying their difference by sector output gives the
  monetary price-response error used by the objective.
- Search each K with the same budget, build a separate frontier for each model,
  and apply the same elbow rule. Then compare both searched groupings at the
  price-selected K under each fixed shock distribution.

## Recorded Python results

Both frontiers suggested **K=4**, while their industry groupings differ.

| Grouping at K=4 | Quantity RMS bias | Monetary price-response RMS bias |
| --- | ---: | ---: |
| Quantity grouping | 362.485696 | 30.467572 |
| Price grouping | 1068.433068 | 9.081351 |

Both columns are in billion USD, but use different shock distributions.
Compare entries **within each column**. Under the fixed cost-shock process, the
price grouping reduces RMS price-response bias by about **70.2%** relative to
the quantity grouping. Its quantity performance is worse under the default
final-demand process. About 46.2% of industry pairs differ in whether they are
assigned together. Group-number permutations do not affect that calculation.

These are best-found local search results for the tested range and assumptions;
they do not guarantee global partitions or an economically optimal K. The price
frontier is decreasing in this run; the quantity frontier increases at K=10.
The same K for both models is an empirical outcome here, not a requirement.
The recorded R price example suggests K=5 with its random starts under the same
search budget; see [R outputs](../R_price_us_output/README.md). This difference
is search sensitivity, not a difference in the validated price equations.
With no clear price elbow, the summary retains `price_selected_k=null` and marks
the largest-tested-K grouping as an illustration only.

## A concrete price shock

The example separately applies a +1% unit-cost shock to utilities (industry code
22). It exports industry costs, detailed sector price changes, coarse sector
price changes, their percentages and monetary errors. For the price grouping,
the L1 monetary price-response bias is about **6.325%** for this one shock. This
is separate from the distribution-based RMS objective above.

The final-demand-weighted price index changes by about **0.020395%** in both
the detailed and coarse models; their difference is numerical roundoff. This
preservation does not eliminate sectoral price errors. The example verifies
that identity and the monetary bias equation explicitly.

## Outputs

- `quantity_frontier.csv`, `price_frontier.csv`: raw RMS, cumulative best,
  marginal gains and elbow scores for each direction.
- `quantity_groups.csv`, `price_groups.csv`: both groupings at the same K.
- [cross_evaluation.csv](cross_evaluation.csv): the within-column comparison above.
- `aggregate_transactions.csv`, `aggregate_final_demand.csv`: price-group IO table.
- `illustrative_cost_shock.csv`, `price_responses.csv`: the explicit shock and responses.
- `search_runs.csv`, [summary.json](summary.json): convergence and reproducibility details.
- [diagnostics.png](diagnostics.png), [diagnostics.pdf](diagnostics.pdf): the two frontiers,
  price gains, price convergence, normalized cross-evaluation and price responses.

![Price and quantity comparison](diagnostics.png)
