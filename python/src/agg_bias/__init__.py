"""Input-output aggregation using the manuscript's expected squared bias."""
from .core import IOModel, PriceModel, make_G, optimize, frontier
from .selection import select_aggregation_level
from .plotting import plot_frontier, plot_search
__all__ = ["IOModel", "PriceModel", "make_G", "optimize", "frontier",
           "select_aggregation_level", "plot_frontier", "plot_search"]
__version__ = "0.3.0"
