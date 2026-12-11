library(aggBias)
fixture <- function(ks, bias) list(table=data.frame(k=ks, rms_bias=bias))
curve <- fixture(2:6, c(10,6,3,2.7,2.5))
choice <- select_aggregation_level(curve)
stopifnot(choice$k == 4, choice$strength > 0.05, !choice$nonmonotone)
# Selection is independent of monetary scale and respects unequal K spacing.
stopifnot(select_aggregation_level(fixture(2:6, curve$table$rms_bias * 1e-15))$k == 4,
          select_aggregation_level(fixture(c(2,3,8,10), c(10,5,3,2)))$k == 3,
          is.na(select_aggregation_level(fixture(1:4, c(4,3,2,1)))$k),
          is.na(select_aggregation_level(fixture(1:4, rep(2,4)))$k),
          is.na(select_aggregation_level(fixture(1:3, rep(0,3)))$k),
          is.na(select_aggregation_level(fixture(1:2, c(2,1)))$k),
          is.na(select_aggregation_level(fixture(1:3, c(1,2,3)))$k))
stopifnot(select_aggregation_level(curve, "threshold", max_bias=3)$k == 4,
          is.na(select_aggregation_level(curve, "threshold", max_bias=1)$k),
          inherits(try(select_aggregation_level(curve, "threshold"), silent=TRUE), "try-error"),
          inherits(try(select_aggregation_level(fixture(c(2,2), c(3,1))), silent=TRUE), "try-error"))
noisy <- fixture(2:6, c(10,3,4,2,1))
noisy$table$best_so_far <- cummin(noisy$table$rms_bias)
stopifnot(select_aggregation_level(noisy)$nonmonotone,
          identical(select_aggregation_level(noisy)$table$rms_bias, noisy$table$rms_bias))
Z <- matrix(c(10,2,1,0,3,12,2,1,1,3,8,2,0,1,2,6),4,byrow=TRUE)
m <- io_model(Z,c(20,25,15,10))
# Closed-block labels must not alter reachable moves or the selected solution.
a <- optimize_aggregation(m,3,starts=list(c(2,1,3,3)),n_random=0,closed=list(1))
b <- optimize_aggregation(m,3,starts=list(c(1,2,3,3)),n_random=0,closed=list(1))
stopifnot(abs(a$loss-b$loss) < 1e-12, a$loss < 1.4)
front <- aggregation_frontier(m,1:4,n_random=3)
chosen <- select_aggregation_level(front, "threshold", max_bias=2)
stopifnot(identical(chosen$fit, front$fits[[match(chosen$k, front$table$k)]]))
# Exercise registered S3 methods, all-undefined gains, and PDF device cleanup.
output <- tempfile(fileext=".pdf")
grDevices::pdf(output)
stopifnot(identical(plot(front, selection=chosen), front))
plot(front, type="gain", selection=chosen)
plot(front$fits[[2]])
plot(aggregation_frontier(m,4,n_random=1),type="gain")
plot(aggregation_frontier(m,1:4,mu=numeric(4),covariance=matrix(0,4,4),n_random=1),type="gain")
grDevices::dev.off()
stopifnot(file.info(output)$size > 0)
unlink(output)
