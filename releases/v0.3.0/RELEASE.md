# aggBias / agg-bias 0.3.0: price-model aggregation

Add the manuscript's linear Leontief price model to both R and Python, including
price-specific partition search, sector-count frontiers, elbow selection and plots.

## Behavior

- R: `price_model(Z, f, shock_sd=0.01)` and `price_response()`.
- Python: `PriceModel(Z, f, shock_sd=0.01)` and `model.price_response()`.
- Prices respond to unit-cost shocks as delta_p = transpose(L) delta_v.
- Cost shocks and detailed prices are aggregated using output weights
  W = inverse(diag(x_group)) transpose(G) diag(x).
- The objective uses monetary sector-price errors valued at baseline output:
  M = transpose(G) diag(x) transpose(L) - diag(x_group) transpose(Lstar) W.
- Default price moments: mean zero, covariance shock_sd squared times identity.
  Supplied moments must describe unit-cost changes. Known shocks require an
  explicitly zero covariance. Default quantity shocks remain unchanged.
- Existing searches, constraints, priorities, frontiers and selectors use the
  model-specific bias operator. Diagnostic plots label price-response bias.
- R now validates fixed shock moments once per search, as Python already did.

## Example

`examples/python_price_us.py` and `examples/R_price_us.R` load the approved
71-industry US CSV. They export the price frontier, selected grouping, price
responses, aggregate table, cross-evaluation and PNG/PDF plots. The Python
example independently repeats the quantity frontier at the same search settings.

The recorded Python run (K=2..12, ten starts, 20 passes, seed=123) suggests K=4
for both directions but finds different partitions. Under a fixed price shock
process, RMS price-response bias is 9.081351 for the price grouping and 30.467572
for the quantity grouping (billion USD). This is a local-search comparison, not
a guarantee of an economically optimal sector count. Quantity and price scores
under different shock distributions cannot be compared as accuracy rankings.

## Validation and installation

R CMD check: Status OK, including original and new tests. Python: all 12 tests
pass from an isolated wheel installation. Tests independently verify responses,
output weights, exact moment averaging, a shared numerical fixture, units,
constraints, identity partitions, and final-demand price-index preservation.

```sh
R CMD INSTALL aggBias_0.3.0.tar.gz
python3 -m pip install 'agg_bias-0.3.0-py3-none-any.whl[plot]'
```

The package license and maintainer metadata are preserved. No new empirical
dataset is introduced; examples use the previously approved supplied US CSV.
Earlier release tags and files are retained unchanged. GitHub tags: v0.3.0 and
python-v0.3.0. No CRAN or PyPI submission is part of this release.
