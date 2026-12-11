"""Full US-data example. Run after installing ../python with the plot extra.

From the project root: python3 examples/python_us.py
Use --help to change data, K range, equal search budget, or output directory.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from agg_bias import (IOModel, make_G, optimize, frontier, select_aggregation_level,
                      plot_frontier, plot_search, __version__)


COMPONENTS = ("Household consumption", "Private investment", "Exports",
              "Government purchases", "Accounting adj.")


def load_us_data(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        rows = list(reader)
        fields = reader.fieldnames or []
    codes = [row["Sector"] for row in rows]
    if not codes or len(set(codes)) != len(codes) or fields[1:1+len(codes)] != codes:
        raise ValueError("Transaction columns must match the unique industry rows in order")
    Z = np.array([[float(row[code]) for code in codes] for row in rows])
    f = np.array([sum(float(row[key]) for key in COMPONENTS) for row in rows])
    government = np.array([float(row["Government purchases"]) for row in rows])
    reported = np.array([float(row["Total output"]) for row in rows])
    return codes, [row["Description"] for row in rows], IOModel(Z, f), government, reported


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def response(model, group, shock):
    G = make_G(group)
    detailed = G.T @ model.L @ shock
    coarse = model.aggregate(group).L @ G.T @ shock
    return detailed, coarse


def export_fit(out, prefix, model, fit, codes, names, shock):
    group = fit["group"]
    aggregate = model.aggregate(group)
    write_csv(out / f"{prefix}_groups.csv", ["code", "industry", "group"],
              [dict(code=c, industry=n, group=int(g)) for c, n, g in zip(codes, names, group)])
    labels = [f"group_{j}" for j in range(1, aggregate.n+1)]
    write_csv(out / f"{prefix}_transactions.csv", ["supplier"] + labels,
              [dict(supplier=label, **dict(zip(labels, row))) for label, row in zip(labels, aggregate.Z)])
    write_csv(out / f"{prefix}_final_demand.csv", ["group", "final_demand", "output"],
              [dict(group=j+1, final_demand=f, output=x) for j, (f, x) in enumerate(zip(aggregate.f, aggregate.x))])
    detailed, coarse = response(model, group, shock)
    write_csv(out / f"{prefix}_shock_responses.csv", ["group", "detailed_response", "coarse_response", "error"],
              [dict(group=j+1, detailed_response=t, coarse_response=a, error=t-a)
               for j, (t, a) in enumerate(zip(detailed, coarse))])
    np.testing.assert_allclose(aggregate.x, make_G(group).T @ model.x, rtol=1e-12)
    np.testing.assert_allclose(detailed-coarse, model.bias_matrix(group) @ shock, rtol=1e-10, atol=1e-10)


def main(argv=None):
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=root / "data/US_IO_2025_71.csv")
    parser.add_argument("--out", type=Path, default=root / "examples/python_us_output")
    parser.add_argument("--ks", type=int, nargs="+", default=list(range(2, 13)))
    parser.add_argument("--n-random", type=int, default=10)
    parser.add_argument("--max-pass", type=int, default=20)
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument("--max-bias", type=float, help="Use a bias threshold instead of the elbow")
    args = parser.parse_args(argv)
    started = time.perf_counter()
    codes, names, model, government, reported = load_us_data(args.data)
    if any(k < 2 or k >= model.n for k in args.ks) or args.n_random < 1:
        parser.error("this example needs 2 <= K < industry count and n-random >= 1")
    args.out.mkdir(parents=True, exist_ok=True)
    settings = dict(n_random=args.n_random, max_pass=args.max_pass, seed=args.seed)
    print(f"Loaded {model.n} industries. Input monetary units: billion USD.", flush=True)
    # Frontier keeps the complete fit and all start histories for every K.
    # Run each K explicitly to show progress while retaining equal settings.
    results = []
    for k in sorted(set(args.ks)):
        row = frontier(model, [k], **settings)[0]
        row["best_so_far"] = min([r["rms_bias"] for r in results] + [row["rms_bias"]])
        previous = results[-1]["rms_bias"] if results else None
        row["marginal_gain_pct"] = (np.nan if previous is None or previous == 0 else
                                    100 * (previous-row["rms_bias"]) / previous)
        results.append(row)
        count = sum(run["converged"] for run in row["fit"]["runs"])
        print(f"K={k:2}: RMS bias={row['rms_bias']:.6g}; converged starts={count}/{args.n_random}", flush=True)
    choice = (select_aggregation_level(results) if args.max_bias is None else
              select_aggregation_level(results, "threshold", max_bias=args.max_bias))
    fit = choice["fit"]
    # Preserve the no-selection outcome. A separate illustration fit allows
    # users to inspect aggregation and shock calculations even without a knee.
    role = "selected" if fit is not None else "largest-tested-K illustration; no sector count selected"
    if fit is None:
        fit = results[-1]["fit"]
    k = len(set(fit["group"]))
    print(f"Selection: K={choice['k']}. {choice['reason']}", flush=True)

    # One illustrative shock; a single table cannot estimate historical moments.
    shock = 0.01 * government
    zero_covariance = np.zeros((model.n, model.n))
    known = optimize(model, k, mu=shock, covariance=zero_covariance,
                     starts=[fit["group"]], **settings)
    # Demonstrate optional priorities and hard constraints, using zero-based
    # industry indices. These constraints are illustrative research choices.
    weights = np.array([2.0 if code.startswith("G") else 1.0 for code in codes])
    constrained = optimize(model, k, weights=weights, closed=[[0]],
                           must_link=[[1, 2]], cannot_link=[[0, 3]], **settings)
    for prefix, result in (("neutral", fit), ("known_shock", known), ("constrained", constrained)):
        export_fit(args.out, prefix, model, result, codes, names, shock)

    write_csv(args.out / "frontier.csv", ["k", "rms_bias", "best_so_far", "marginal_gain_pct", "elbow_score"],
              [{field: ("" if not np.isfinite(row[field]) else row[field])
                for field in ("k", "rms_bias", "best_so_far", "marginal_gain_pct", "elbow_score")}
               for row in choice["table"]])
    write_csv(args.out / "search_runs.csv", ["k", "start", "loss", "rms_bias", "converged", "passes"],
              [dict(k=row["k"], start=j+1, loss=run["loss"], rms_bias=np.sqrt(run["loss"]),
                    converged=run["converged"], passes=run["passes"])
               for row in results for j, run in enumerate(row["fit"]["runs"])])
    write_csv(args.out / "search_histories.csv", ["k", "start", "pass", "loss", "converged"],
              [dict(k=row["k"], start=j+1, **{"pass":p}, loss=loss, converged=run["converged"])
               for row in results for j, run in enumerate(row["fit"]["runs"])
               for p, loss in enumerate(run["history"])])
    neutral_share = float(model.bias_share(fit["group"], shock[None, :])[0])
    known_share = float(model.bias_share(known["group"], shock[None, :])[0])
    neutral_known_loss = model.expected_bias(fit["group"], mu=shock, covariance=zero_covariance)
    assert known["loss"] <= neutral_known_loss + 1e-8
    assert constrained["group"][1] == constrained["group"][2]
    assert np.sum(constrained["group"] == constrained["group"][0]) == 1
    assert constrained["group"][0] != constrained["group"][3]

    summary = dict(package_version=__version__, industries=model.n,
                   data_file=args.data.name, data_sha256=hashlib.sha256(args.data.read_bytes()).hexdigest(),
                   units="billion USD", ks=sorted(set(args.ks)), search_settings=settings,
                   shock_assumptions="Neutral mean zero, covariance diag(f^2); level shocks",
                   selected_k=choice["k"], selection_method=choice["method"], selection_reason=choice["reason"],
                   max_bias=choice["max_bias"],
                   elbow_strength=choice["strength"], nonmonotone_frontier=choice["nonmonotone"],
                   demonstration_k=k, demonstration_fit_role=role, neutral_rms_bias=float(fit["rms_bias"]),
                   neutral_shock_error_pct=100*neutral_share, known_shock_error_pct=100*known_share,
                   neutral_exact_shock_loss=neutral_known_loss, optimized_exact_shock_loss=float(known["loss"]),
                   constrained_weighted_rms_bias=float(constrained["rms_bias"]),
                   constraint_note="Isolate industry 0; link 1 and 2; separate 0 and 3. Government priorities doubled.",
                   max_reported_output_difference=float(np.max(np.abs(model.x-reported))),
                   neutral_best_run_converged=bool(min(fit["runs"], key=lambda r:r["loss"])["converged"]),
                   elapsed_seconds=time.perf_counter()-started)
    with (args.out / "summary.json").open("w") as stream:
        json.dump(summary, stream, indent=2, allow_nan=False)

    fig, axes = plt.subplots(2, 3, figsize=(18, 10), constrained_layout=True)
    plot_frontier(results, selection=choice, ax=axes[0, 0])
    plot_frontier(results, type="gain", selection=choice, ax=axes[0, 1])
    plot_search(fit, ax=axes[0, 2], legend=False)
    for ax in (axes[0, 0], axes[0, 2]):
        ax.set_ylabel("RMS aggregation bias (billion USD)")
    groups, sizes = np.unique(fit["group"], return_counts=True)
    axes[1, 0].bar(groups, sizes, color="#2166AC")
    axes[1, 0].set(title=f"Industries per group (K={k})", xlabel="Group", ylabel="Number of industries", xticks=groups)
    truth, coarse = response(model, fit["group"], shock)
    axes[1, 1].bar(groups-0.18, truth, width=0.36, label="Detailed response summed to groups")
    axes[1, 1].bar(groups+0.18, coarse, width=0.36, label="Aggregated-model response")
    axes[1, 1].set(title="Illustrative 1% government-purchase shock", xlabel="Group",
                   ylabel="Output change (billion USD)", xticks=groups)
    axes[1, 1].legend(fontsize=8)
    image = axes[1, 2].imshow(model.aggregate(fit["group"]).Z, cmap="Blues", aspect="auto")
    axes[1, 2].set(title="Aggregated intermediate flows", xlabel="Purchasing group", ylabel="Supplying group",
                   xticks=np.arange(k), xticklabels=groups, yticks=np.arange(k), yticklabels=groups)
    fig.colorbar(image, ax=axes[1, 2], label="Billion USD")
    fig.suptitle(f"Supplied US table: {model.n} industries | {role} K={k}")
    fig.savefig(args.out / "diagnostics.png", dpi=140)
    fig.savefig(args.out / "diagnostics.pdf")
    plt.close(fig)
    print(json.dumps(summary, indent=2), flush=True)
    print(f"Saved CSVs, summary and PNG/PDF plots in {args.out}", flush=True)


if __name__ == "__main__":
    main()
