\name{price_model}
\alias{price_model}
\alias{price_response}
\title{Leontief Price Model and Unit-Cost Shock Responses}
\description{Build a price model using the same intermediate-flow table as the quantity model and calculate detailed or aggregate price responses.}
\usage{
price_model(Z, f, shock_sd = 0.01)
price_response(model, shocks, group = NULL, aggregated = FALSE,
  monetary = FALSE)
}
\arguments{
\item{Z}{Square monetary intermediate-flow matrix; rows supply to columns.}
\item{f}{Baseline final demand, used to reconstruct positive output.}
\item{shock_sd}{Default independent unit-cost shock standard deviation; finite and nonnegative. Default 0.01.}
\item{model}{A price_model result.}
\item{shocks}{A unit-cost shock vector or numeric matrix with scenarios in rows. A value of 0.01 means a cost increase of one percent of baseline output price.}
\item{group}{Industry group labels; NULL requests detailed industry responses.}
\item{aggregated}{With group, use the aggregated model instead of averaging the detailed model's prices. TRUE requires group.}
\item{monetary}{Multiply each price change by its industry or sector baseline output.}
}
\details{
Baseline industry prices are one. With technical coefficients A and Leontief
inverse L, the exact price response is delta_p = transpose(L) delta_v.
Unit-cost shocks are changes per unit of output, not monetary shock totals.
Domestic intermediate coefficients are fixed and imported-input prices are held
fixed. The model does not change quantities or solve a general equilibrium.

Let G be the membership matrix, Dx the diagonal detailed output matrix, DX the
diagonal aggregate output matrix, and Lstar the aggregated table's inverse.
W = inverse(DX) transpose(G) Dx averages industry cost/price changes using output
weights. Detailed sector prices are W transpose(L) delta_v; coarse prices are
transpose(Lstar) W delta_v.

The generic bias_matrix returns the monetary error map
M = transpose(G) Dx transpose(L) - DX transpose(Lstar) W, using detailed minus
coarse response. expected_bias uses squared monetary error, with default zero
mean and covariance shock_sd squared times the identity. Supplied mu/covariance
must describe unit-cost shocks. Omitting covariance retains the price default
even when mu is supplied. For a known shock, explicitly supply zero covariance.
bias_share is L1 monetary price-response error divided by L1 detailed monetary
price response, returning NA for zero responses. It is a fraction, not percent.

Use optimize_aggregation, aggregation_frontier, select_aggregation_level and
plot with this model to minimize price-response bias and select K. The preferred
grouping and K can differ from the quantity model. Monetary RMS values across
different shock distributions do not provide a common accuracy ranking.
}
\value{price_model returns an agg_bias_price model, inheriting agg_bias_io.
price_response returns a vector for vector input or a matrix with scenarios in
rows. Default responses are fractional price changes; multiply by 100 for
percent. With monetary=TRUE, responses are in input monetary units.}
\examples{
Z <- matrix(c(10,2,1,3,12,2,1,3,8), 3, byrow = TRUE)
p <- price_model(Z, c(20,25,15))
price_response(p, c(.01, 0, 0))
fit <- optimize_aggregation(p, 2, n_random = 2)
price_response(p, c(.01, 0, 0), fit$group, aggregated = TRUE)
front <- aggregation_frontier(p, 1:3, n_random = 2)
choice <- select_aggregation_level(front)
plot(front, selection = choice)
}
