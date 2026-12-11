# agg-bias Python 0.2.0

Adds the Python implementation and a complete example using the supplied
71-industry US input-output data to the aggBias repository.

- Match the R elbow and maximum-bias sector-count selectors, retaining raw
  frontier results and returning no selection when the criterion is unmet.
- Add optional Matplotlib frontier, marginal-gain and convergence diagnostics.
- Fix closed-block handling for supplied starts with different group labels.
- Validate fixed shock moments once per search, avoiding repeated covariance
  decompositions during trial moves without changing the objective.
- Add documentation, eight numerical/selection/plot tests, and an end-to-end
  data workflow with recorded inputs, settings, outputs and six-panel plots.

## Install and run

From a repository checkout or the example bundle:

```sh
python3 -m pip install './python[plot]'
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 examples/python_us.py
```

Alternatively install `agg_bias-0.2.0-py3-none-any.whl`. It requires NumPy;
install its `[plot]` extra for plots. The source distribution is also included.

The recorded default example searches K=2..12 with ten starts at every K and
suggests K=4, with neutral RMS bias 362.485696 billion USD. This is a geometric
heuristic for the tested settings; the raw frontier increases at K=10, so it
does not establish an economically or globally optimal sector count. The
shock-specific example uses an illustrative 1% government-purchase shock, not
historically estimated shock moments. See the data notes and example walkthrough.

Validation: eight tests pass from an isolated wheel installation; the complete
71-industry data workflow and unmet-threshold/pass-limit workflow both run
successfully. Python 3.9.23, NumPy 2.0.2, Matplotlib 3.9.4.

Published as the Git tag `python-v0.2.0`; the existing R `v0.2.0` tag is preserved.
This update distributes through GitHub rather than PyPI. The research-package
license is preserved. The bundle contains the extracted input CSV; it does not
contain the supplied manuscript archive or source workbook.
