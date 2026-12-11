# aggBias 0.2.0

Select the number of aggregate sectors from a searched bias frontier and inspect
the trade-off between model size and aggregation error.

- Add `select_aggregation_level()` with a normalized endpoint-chord elbow
  heuristic and a maximum-RMS-bias threshold option.
- Return no selection when an elbow is unclear or no tested K meets the limit.
- Add `plot()` methods for raw bias frontiers, marginal gains, and per-start
  search convergence, including the selected K and convergence status.
- Fix closed-block handling for supplied starts with different group labels.
- Add R documentation, selection/plot tests, and a synthetic example with
  exported PNG/PDF diagnostics and CSV results.

## Install

```sh
R CMD INSTALL aggBias_0.2.0.tar.gz
```

```r
library(aggBias)
front <- aggregation_frontier(model, 2:20, n_random=50, seed=1)
choice <- select_aggregation_level(front)
choice$k
plot(front, selection=choice)
plot(front, type="gain", selection=choice)
if (!is.null(choice$fit)) plot(choice$fit)
```

Use the same search settings and shock moments for every K. Elbow selection is
a heuristic and depends on the tested K range and local search results. The
included synthetic example is not an empirical estimate for the US or Denmark.

Validation: fresh build and `R CMD check --no-manual --no-build-vignettes`
completed with Status OK on R 3.6.3, including original and new tests.

Python remains at version 0.1.0; this release updates R only. The existing
research-package maintainer metadata and all-rights-retained license are
preserved. The release bundle excludes the supplied manuscript archive,
reference documents, and empirical data.
