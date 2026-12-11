"""Optional Matplotlib diagnostics; importing agg_bias needs only NumPy."""
import numpy as np
from .selection import _frontier_rows


def _axes(ax):
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise ImportError("Plotting requires Matplotlib: pip install 'agg-bias[plot]'") from exc
    return plt.subplots()[1] if ax is None else ax


def plot_frontier(frontier, *, type="bias", selection=None, ax=None):
    """Plot raw RMS bias or marginal percentage gains; return Matplotlib Axes.

    Negative gains are retained. Gains compare adjacent tested K, which may
    differ by more than one; gains after zero bias are omitted. An optional
    selection marks K and, for threshold selection, the specified bias limit.
    """
    if type not in ("bias", "gain"):
        raise ValueError("type must be 'bias' or 'gain'")
    rows = _frontier_rows(frontier)
    price = all(r.get("model_type") == "price" for r in rows)
    ks = np.array([r["k"] for r in rows])
    bias = np.array([r["rms_bias"] for r in rows])
    if selection is not None and selection["k"] is not None and selection["k"] not in ks:
        raise ValueError("selection must refer to a tested K")
    ax = _axes(ax)
    if type == "bias":
        ax.plot(ks, bias, "o-", color="#2166AC")
        ax.set(title="Aggregation bias frontier", ylabel="RMS aggregation bias (input units)")
        if price:
            ax.set(title="Price-model aggregation bias frontier", ylabel="RMS price-response bias (monetary units)")
        if selection is not None and selection.get("max_bias") is not None:
            ax.axhline(selection["max_bias"], color="0.4", linestyle=":")
    else:
        gain = np.full(len(rows), np.nan)
        np.divide(100 * (bias[:-1] - bias[1:]), bias[:-1], out=gain[1:], where=bias[:-1] != 0)
        ax.vlines(ks, 0, gain, color="#2166AC", linewidth=3)
        ax.axhline(0, color="0.6", linewidth=1)
        ax.set(title="Gain from additional sectors", ylabel="Bias reduction from previous tested K (%)")
    ax.set_xlabel("Number of aggregate sectors (K)")
    if selection is not None and selection["k"] is not None:
        ax.axvline(selection["k"], color="#B2182B", linestyle="--",
                   label=f"{selection['method']} K = {selection['k']}")
        ax.legend()
    return ax


def plot_search(fit, *, ax=None, legend=None):
    """Plot each start's RMS bias by pass, including pass-zero initial bias.

    Solid endpoints indicate convergence; crosses indicate the pass limit.
    Convergence is local, not a global optimum guarantee. Returns Axes.
    """
    runs = fit.get("runs", [])
    if not runs:
        raise ValueError("fit has no search runs")
    histories = [np.asarray(run["history"], dtype=float) for run in runs]
    if any(h.ndim != 1 or not h.size or not np.all(np.isfinite(h)) or np.any(h < 0) for h in histories):
        raise ValueError("fit has invalid search histories")
    ax = _axes(ax)
    for j, (run, history) in enumerate(zip(runs, histories), 1):
        y = np.sqrt(history)
        line, = ax.plot(np.arange(len(y)), y, label=f"Start {j}", alpha=0.8)
        ax.plot(len(y) - 1, y[-1], "o" if run["converged"] else "x", color=line.get_color())
    ax.set(title="Search convergence", xlabel="Completed search passes",
           ylabel="RMS aggregation bias (input units)")
    if fit.get("model_type") == "price":
        ax.set(title="Price-model search convergence", ylabel="RMS price-response bias (monetary units)")
    ax.text(0.98, 0.98, "Endpoint: circle = converged; cross = pass limit",
            transform=ax.transAxes, fontsize=8, ha="right", va="top",
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.85))
    show_legend = len(runs) <= 8 if legend is None else legend
    if show_legend:
        ax.legend()
    return ax
