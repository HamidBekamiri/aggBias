\name{plot.agg_bias_frontier}
\alias{plot.agg_bias_frontier}
\alias{plot.agg_bias_fit}
\title{Plot Aggregation Frontiers and Search Convergence}
\description{Draw base graphics diagnostics for choosing sector counts and inspecting local searches.}
\usage{
\method{plot}{agg_bias_frontier}(x, type = c("bias", "gain"), selection = NULL,
  main = NULL, xlab = "Number of aggregate sectors (K)",
  ylab = NULL, ...)
\method{plot}{agg_bias_fit}(x, main = "Search convergence",
  xlab = "Completed search passes",
  ylab = "RMS aggregation bias (input units)",
  legend = length(x$runs) <= 8L, ...)
}
\arguments{
\item{x}{An aggregation_frontier result or an optimize_aggregation fit.}
\item{type}{Plot raw RMS bias or percentage gains between adjacent tested K values.}
\item{selection}{Optional select_aggregation_level result, marking the chosen K and any bias threshold.}
\item{main}{Plot title.}
\item{xlab, ylab}{Axis labels.}
\item{legend}{Show a legend for search starts. Default suppresses it above eight starts.}
\item{...}{Additional arguments to the underlying plot call, excluding arguments already specified by the method.}
}
\details{
Bias is in the input monetary units, not percent. Negative marginal gains remain
visible; they can reflect local search results. Gains compare adjacent tested K,
which need not differ by one. Gains after zero bias are undefined and omitted.
Convergence plots show RMS bias after each pass, including the initial value at
pass zero. Endpoints are solid circles for converged runs and crosses for runs
that exhausted the pass limit. Convergence means no accepted improving move,
not global optimality. Plotting does not change graphics layout or write files.
}
\value{The input object, invisibly.}
\examples{
m <- io_model(matrix(c(10,2,3,12), 2), c(20,25))
front <- aggregation_frontier(m, 1:2, n_random = 2)
plot(front)
plot(front, type = "gain")
plot(front$fits[[1]])
}
