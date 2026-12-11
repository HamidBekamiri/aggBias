# Recorded R price-model example

Run `Rscript examples/R_price_us.R` after installing aggBias 0.3.0, from a
repository checkout. The script loads the same supplied 71-industry CSV as the
[Python price example](../python_price_us_output/README.md).

This run used R 3.6.3, K=2..12, ten starts, at most 20 passes and seed 123.
Price moments are zero mean and covariance `0.01^2 I` for unit-cost changes.
Price errors are valued at baseline sector output, in billion USD.

The R frontier suggests **K=5**. At that common K:

| Grouping | Quantity RMS bias | Monetary price-response RMS bias |
| --- | ---: | ---: |
| Quantity grouping | 338.3407 | 26.503716 |
| Price grouping | 1070.1364 | 7.685878 |

Each column uses its own fixed shock distribution; compare groupings within a
column. The quantity column uses default final-demand moments `diag(f^2)`.
The raw price curve increases slightly at K=9. This is a local-search result,
and the elbow depends on the searched K range and partitions found.

The Python example suggests K=4 with its random starts at the same budget.
R and Python random generators differ. Independent response/moment tests match
across languages; identical searched partitions or elbows are not guaranteed.

The illustrative +1% utilities unit-cost shock has about **7.424%** L1 monetary
price-response error for the R price grouping. Its final-demand-weighted price
index is preserved to numerical precision; that does not make sector prices exact.

Outputs: [summary.txt](summary.txt), [price_frontier.csv](price_frontier.csv),
[cross_evaluation.csv](cross_evaluation.csv), [price_groups.csv](price_groups.csv),
[price_responses.csv](price_responses.csv), and PNG/PDF diagnostics.

![R price diagnostics](diagnostics.png)
