# Validation

Version 0.3.0 price-model validation on 2026-12-11:

- R 3.6.3: fresh build and R CMD check --no-manual --no-build-vignettes,
  Status OK, running method.R, price.R and selection.R.
- Python 3.9.23 / NumPy 2.0.2 / Matplotlib 3.9.4: built wheel/source archive;
  installed wheel in an isolated target; all 12 tests passed.
- Independent price equations and a shared cross-language expected-loss fixture
  match 0.0037079229653450094. Additional checks cover exact finite-scenario
  moment averaging, priority weights, output weighting, identity partitions,
  monetary scaling, cost-shock variance scaling, exact-shock loss, equivalent
  level-cost/Ghosh representation and final-demand price-index preservation.
- Small exhaustive partition tests find different quantity and price groupings;
  price searches also pass constraints, frontier and selection tests.
- Complete Python 71-industry comparison, K=2..12, ten starts, max_pass=20,
  seed=123: both elbows suggest K=4, with differing partitions. Price RMS at
  that K is 9.081351 for the price grouping versus 30.467572 for the quantity
  grouping under the same independent 1% unit-cost shock process. Quantity
  RMS is respectively 1068.433068 versus 362.485696 under its default process.
  Results are local search outcomes, not global/economic-optimum claims.
- Verified the illustrative utilities cost shock and final-demand-weighted
  price-index preservation. Exported/visually inspected the comparison figure.
- Installed Python package also runs the zero default cost-variance/no-elbow
  workflow without dividing by zero in cross-evaluation plots.
- Complete R 71-industry price example also ran with K=2..12, ten starts,
  max_pass=20, seed=123. R suggests K=5; at that K price RMS is 7.685878
  for the price grouping versus 26.503716 for the quantity grouping. R's RNG
  differs from Python's, so the two searched frontiers/elbows need not agree.
  The R example exports its actual settings and results separately.

Python version 0.2.0 validated on 2026-12-11 with Python 3.9.23,
NumPy 2.0.2 and Matplotlib 3.9.4:

- Built wheel and source distribution without dependency downloads.
- Installed the wheel into an isolated temporary target; all eight tests passed.
- Tests include the shared R/notebook numerical fixture, covariance and constraint
  validation, reproducibility, closed-label invariance, weighted cached loss,
  elbow/threshold selection, optional plotting imports and plotted values.
- Ran the complete supplied 71-industry US example from the installed wheel,
  using K=2..12, ten starts, max_pass=20, seed=123. Suggested K=4; raw frontier
  is nonmonotone at K=10. All 110 frontier starts converged locally. The result
  remains a heuristic for these assumptions and search settings.
- Verified aggregate baseline preservation, bias-matrix shock responses,
  no worsening of exact-shock loss with the neutral grouping included as a start,
  and all illustrative constraints. Exported CSVs, settings/data hash, search
  histories, and a six-panel PNG/PDF; visually inspected the figure.
- Ran the full workflow with an unmet threshold and a one-pass limit; confirmed
  no selected K and correct pass-limit/illustration diagnostics.

R version 0.2.0 validated on 2026-12-11 with R 3.6.3:

- Fresh source build and `R CMD check --no-manual --no-build-vignettes`: Status OK.
- Original method tests and new selection/plot tests pass, including known elbow,
  monetary-scale invariance, unequal K spacing, flat/linear/increasing curves,
  insufficient points, threshold success/failure, raw nonmonotone results,
  selected-fit alignment, single-K and zero-bias gain plots.
- Regression test confirms closed blocks in supplied starts work independently
  of group labels; equivalent partitions now produce the same optimized loss.
- Ran `examples/choose_sector_count.R`: synthetic 9-industry example selects K=2,
  exports frontier/group CSVs and PNG/PDF diagnostics. Visually inspected the PNG.
  This selection illustrates the heuristic, not a result for the empirical data.
- Versioned check log: `checks/aggBias_0.2.0-00check.log`.

## Earlier validation

Validated locally on 2026-11-06 with R 3.6.3, Python 3.9.23 and NumPy 2.0.2.

- R source package built using R CMD build; checked using R CMD check --no-manual.
- Python wheel built without downloading dependencies, installed into an isolated
  temporary target, and tested with unittest.
- Both implementations match the shared expected squared bias fixture:
  0.0577558030809696 (within 1e-12).
- Tests cover independent notebook-formula calculation, full-detail zero bias,
  aggregation baseline consistency, exact-shock loss, zero-response shares,
  hard constraints, reproducibility, nonincreasing search loss and frontiers.
- See aggBias.Rcheck/00check.log for the complete R check report.

The supplied empirical tables and full paper results have not been replicated.
These checks validate the core numerical equations and software behavior only.
