\name{select_aggregation_level}
\alias{select_aggregation_level}
\title{Select the Number of Aggregate Sectors}
\description{Suggests a sector count from a searched bias frontier using an elbow or an explicit bias limit.}
\usage{
select_aggregation_level(frontier, method = c("elbow", "threshold"),
  max_bias = NULL, min_strength = 0.05)
}
\arguments{
\item{frontier}{An aggregation_frontier result.}
\item{method}{Elbow heuristic or smallest tested K meeting a bias threshold.}
\item{max_bias}{Maximum acceptable RMS bias in input monetary units; required for threshold selection.}
\item{min_strength}{Minimum normalized elbow gap, between zero and one. Default 0.05 means five percent of the endpoint bias reduction.}
}
\details{
The elbow is the interior point with the largest vertical gap below the line
joining the first and last frontier points, after scaling K to zero through one
and bias by its endpoint reduction. Actual K spacing is respected. Ties choose
the smallest K. Selection uses raw bias, never the cumulative minimum.
At least three points, a positive endpoint bias reduction, and a gap strictly
larger than min_strength are required. Otherwise k is NA and fit is NULL.
Threshold selection can also return NA when no tested K meets the limit.
The result depends on the tested K range, shock moments and local search effort;
it is a heuristic balance of complexity and bias, not a global optimum guarantee.
Use the same search settings for every K. A nonmonotone frontier merits closer
inspection and potentially more search. No monotonicity correction is applied.
}
\value{A list with k, method, reason, strength (normalized elbow gap), max_bias,
nonmonotone, table (including elbow_score), and the selected fit.}
\examples{
Z <- matrix(c(10,2,1,3,12,2,1,3,8), 3, byrow = TRUE)
m <- io_model(Z, c(20,25,15))
front <- aggregation_frontier(m, 1:3, n_random = 2)
choice <- select_aggregation_level(front)
choice$k
select_aggregation_level(front, "threshold", max_bias = 0.5)$k
}
