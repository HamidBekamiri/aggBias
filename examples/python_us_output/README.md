# Full Python example: supplied US table

This example uses the supplied 71-industry US domestic input-output table.
Read [the data notes](../../data/README.md) for extraction, units and rounding.
It demonstrates the library on the actual supplied data; it does not reproduce
the paper's historically calibrated shock process.

## Run

From the repository root:

```sh
python3 -m pip install './python[plot]'
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 examples/python_us.py
```

To run a smaller first check:

```sh
python3 examples/python_us.py --ks 2 4 6 --n-random 2 --max-pass 3 --out results/quick
```

The recorded run used Python 3.9.23, NumPy 2.0.2 and Matplotlib 3.9.4.
The default full example takes about 80 seconds in the development environment;
runtime and small numerical details depend on the machine and BLAS library.

## Input, process and output

1. Load all 71 intermediate-flow columns and match them to the industry rows.
2. Sum the five final-demand components, including the accounting adjustment.
   Build `IOModel(Z, f)`; calculate output, technical coefficients and Leontief inverse.
3. Use neutral shocks: mean zero, covariance `diag(f**2)`. Search K=2..12
   with ten random starts, at most 20 passes and seed 123 at every K.
4. Choose an elbow from raw RMS bias. Export the grouping, aggregated flows
   and final demand, then evaluate an illustrative 1% government-purchase shock.
5. Reoptimize specifically for that known shock using explicitly zero covariance.
   Include the neutral grouping as a start so the known-shock loss cannot worsen.
6. Separately demonstrate constraints and priorities: isolate industry 0, move
   industries 1 and 2 together, keep industries 0 and 3 apart, and give government
   industries priority 2 instead of 1. Python indices are zero-based.
7. Export tables, search histories and plots. Check baseline preservation,
   the bias-matrix equation, known-shock improvement and all supplied constraints.

## Recorded results

| Result | Value |
| --- | ---: |
| Suggested elbow | K = 4 |
| Neutral RMS aggregation bias at K=4 | 362.485696 billion USD |
| Industries in the four groups | 40, 3, 3, 25 |
| L1 aggregation error for the illustrative shock, neutral grouping | 2.251453% |
| L1 aggregation error for the same shock, known-shock grouping | 0.007149% |
| Exact-shock squared loss, neutral grouping | 1.153164 |
| Exact-shock squared loss, known-shock grouping | 0.0000146586 |

The two shock-error percentages are calculated relative to each grouping's
detailed response summed into its own groups. The underlying partitions differ;
the shock-specific grouping is optimized for this one realization, not for the
neutral shock distribution. The constrained fit's priority-weighted RMS score
has a different objective and should not be read as an unweighted bias comparison.

This K=4 is a heuristic suggestion for the tested range and settings. The
frontier has a small increase at K=10, despite all starts reporting convergence;
local convergence does not establish a global optimum. More starts, a wider
range or different shock moments may change the result. If no clear elbow is
found, `selected_k` remains null; the largest tested K is used only to illustrate
the later aggregation calculations. Use `--max-bias VALUE` to select by an
explicit RMS bias limit instead.

## Files

- [summary.json](summary.json): assumptions, search settings, selection, metrics,
  input-file checksum, convergence and elapsed search/export time.
- [frontier.csv](frontier.csv): raw RMS, cumulative best, marginal gain, elbow score.
- [search_runs.csv](search_runs.csv) and [search_histories.csv](search_histories.csv):
  convergence, pass counts, and per-pass squared losses for all frontier starts.
- `neutral_*`: industry mapping, aggregate transactions, demand/output and shock responses.
- `known_shock_*`: the same exports after optimizing for the exact illustrative shock.
- `constrained_*`: the same exports under illustrative hard constraints and priorities.
- [diagnostics.png](diagnostics.png) and [diagnostics.pdf](diagnostics.pdf): frontier,
  marginal gains, search convergence, group sizes, shock comparison and aggregate flows.

![US-data diagnostics](diagnostics.png)
