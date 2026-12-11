# aggBias

R and Python libraries for selecting industry groups with low
input-output aggregation bias.

R and Python version **0.3.0** include quantity and Leontief price models,
sector-count selection, diagnostic plots,
and a fix for closed-block labels in supplied starting partitions. R uses
standard R packages only. Python requires NumPy, with optional Matplotlib plots.

## Python and a full example using the supplied data

From a checkout of this repository:

```sh
python3 -m pip install './python[plot]'
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 examples/python_us.py
```

Or install the tagged Python version directly:

```sh
python3 -m pip install 'agg-bias[plot] @ git+https://github.com/HamidBekamiri/aggBias.git@python-v0.3.0#subdirectory=python'
```

The [full example](examples/python_us.py) reads all 71 industries from the
[supplied US table](data/README.md), searches K=2..12 with the same ten-start
budget at every K, suggests an elbow, and exports aggregate flows, final demand,
group assignments, shock responses and plots. It also demonstrates exact-shock
optimization, priorities and hard constraints. See the [walkthrough and recorded
results](examples/python_us_output/README.md) and [Python API documentation](python/README.md).

![US-data Python diagnostics](examples/python_us_output/diagnostics.png)

With the included settings the heuristic suggests K=4. This is a result for the
tested K range, neutral shock assumptions and search effort, not a confirmed
economic optimum. The raw frontier has an increase at K=10; additional search
could change the curve or recommendation. R and Python use different random
generators and need not find identical groupings.

The [version 0.3.0 release files](releases/v0.3.0) include R/Python packages and
the price-model comparison. The earlier [Python 0.2.0 files](releases/python-v0.2.0) include a wheel, source
distribution, and an example bundle with data and recorded outputs. Distribution
is through GitHub; this update does not publish to PyPI.

## Optimize aggregation for a price model

Version 0.3.0 adds a price-specific objective, search frontier and elbow using
the same table Z and final demand f:

```python
from agg_bias import PriceModel, frontier, select_aggregation_level, plot_frontier

price = PriceModel(Z, f, shock_sd=0.01)
price_front = frontier(price, range(2, 13), n_random=10, max_pass=20, seed=123)
choice = select_aggregation_level(price_front)
plot_frontier(price_front, selection=choice)
```

The R equivalents are `price_model(Z, f)`, `aggregation_frontier(price, 2:12, ...)`,
`select_aggregation_level()` and `plot()`. Price shocks change primary-input
costs per unit of output. Industry prices respond as `L' delta_v`; sector cost
shocks and prices use baseline-output weights. The objective values sector
price-response errors at baseline output, so its RMS is in monetary units,
not percent. Default shocks have mean zero and covariance `0.01^2 I`.
See [the Python price API](python/README.md#price-model-select-groups-and-k-for-price-response-accuracy)
and `help("price_model", package="aggBias")` in R for exact shock conventions.

Run the complete supplied-data comparison:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 examples/python_price_us.py
Rscript examples/R_price_us.R
```

The [price-model walkthrough](examples/python_price_us_output/README.md) includes
both frontiers, groupings, a fixed-K cross-evaluation, illustrative utility-cost
shock responses, exports and plots. In the recorded Python run both elbows
suggest K=4, while their partitions differ. Under the same cost-shock process,
RMS monetary price-response bias falls from 30.47 for the quantity grouping to
9.08 billion USD for the price grouping. Its quantity performance is worse under
the default demand-shock process. These are local search results for the tested
settings; the preferred K and grouping can change with shocks or search effort.
The [recorded R price run](examples/R_price_us_output/README.md) suggests K=5
with its random starts at the same budget. The price equations match in shared
tests; language-specific random searches need not find identical elbows.

![Price-model comparison](examples/python_price_us_output/diagnostics.png)

## R installation

Install the development version from GitHub:

```r
install.packages("remotes")
remotes::install_github("HamidBekamiri/aggBias", subdir = "aggBias")
```

Load the package:

```r
library(aggBias)
```

To install this exact version, add `ref = "v0.3.0"` to `install_github()`.
Alternatively download [aggBias_0.3.0.tar.gz](releases/v0.3.0/aggBias_0.3.0.tar.gz)
and run `R CMD INSTALL aggBias_0.3.0.tar.gz`.

## Overview

aggBias provides tools for evaluating input-output
aggregation bias and selecting industry groupings
that reduce information loss during aggregation.

Rows of the transaction matrix are suppliers and columns are purchasers.
Final demand and shocks are in monetary levels. RMS bias is in those same units,
not percent. If shock moments are omitted, the package uses zero mean and
covariance `diag(f^2)`. Supply `mu` and `covariance` for a shock-informed analysis.

## Choose the number of aggregate sectors

The number of sectors is a user choice; 10 is not a package default. Search
several sector counts with the same settings, then inspect an elbow or impose
an acceptable bias limit:

```r
Z <- matrix(c(10,2,1,3,12,2,1,3,8), 3, byrow = TRUE)
model <- io_model(Z, c(20,25,15))

front <- aggregation_frontier(model, ks = 1:3,
                              n_random = 50, max_pass = 20, seed = 1)
choice <- select_aggregation_level(front)
choice$k
choice$reason

plot(front, selection = choice)
plot(front, type = "gain", selection = choice)
if (!is.null(choice$fit)) plot(choice$fit)

# Smallest tested K meeting an RMS bias limit in the input monetary units:
limited <- select_aggregation_level(front, "threshold", max_bias = 0.5)
```

For a larger model, change `ks` to the desired range, for example `2:20` for a
model with at least 20 industries. Keep the same search settings and shock
moments for every K.

The elbow is the largest normalized gap below the line joining the first and
last frontier points, accounting for actual K spacing. The default minimum gap
is 5% of the endpoint bias reduction (`min_strength = 0.05`). The selector returns
`k = NA` and `fit = NULL` if there is no clear elbow; threshold selection also
returns NA when no tested K meets the limit.

This is a heuristic balance of model size and bias. The result depends on the
tested K range, shock moments and local search effort. It is not a guarantee of
the globally best partition or an economically optimal sector count. Raw results
are used rather than cumulative minima. Inspect `choice$nonmonotone` and any
negative marginal gains; stronger search may change the result. The supplied
paper's preliminary Danish elbow around four sectors does not determine the
answer for other data.

## Diagnostic plots and example

- `plot(front)` shows RMS bias against the tested number of sectors.
- `plot(front, type = "gain")` shows percentage reductions between adjacent
  tested sector counts, including negative gains when they occur.
- `plot(choice$fit)` shows every start's search history. Solid endpoints mean
  convergence; crosses mean the pass limit was reached.

Plots use base R graphics and can be saved using `png()` or `pdf()`.
The complete [synthetic example](examples/choose_sector_count.R) exports
the frontier, selected grouping, and a three-panel PNG/PDF. After installation,
run `Rscript examples/choose_sector_count.R` from this repository's root.

![Synthetic aggregation frontier and search diagnostics](examples/frontier_demo/frontier_diagnostics.png)

The synthetic example is illustrative, not an estimate for the US or Denmark.
The existing [CSV example](example/README.md) remains available.

## Version 0.3.0 downloads and validation

- [R source package](releases/v0.3.0/aggBias_0.3.0.tar.gz)
- [Python wheel](releases/v0.3.0/agg_bias-0.3.0-py3-none-any.whl) and [source archive](releases/v0.3.0/agg_bias-0.3.0.tar.gz)
- [Complete price-model example bundle](releases/v0.3.0/aggBias-0.3.0-price-example.zip)
- [Release notes](releases/v0.3.0/RELEASE.md) and [SHA-256 checksums](releases/v0.3.0/SHA256SUMS.txt)
- [R CMD check log](releases/v0.3.0/00check.log): Status OK on R 3.6.3.
  All 12 Python tests pass from an isolated wheel installation. Tests include
  independent price equations, a shared R/Python numerical fixture, exact moment
  averaging, weights, constraints, units and price-index preservation.

To check from source, run `R CMD build aggBias` followed by
`R CMD check --no-manual aggBias_0.3.0.tar.gz`.

## Citation

If you use aggBias in academic research,
please cite the software and its accompanying
methodological publication.

## License

See [aggBias/LICENSE](aggBias/LICENSE). The existing research-package maintainer
metadata and all-rights-retained license are preserved.
