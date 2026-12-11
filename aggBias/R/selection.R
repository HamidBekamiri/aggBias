# Use raw results: a cumulative minimum can belong to a different K.
.frontier_table <- function(frontier) {
  d <- frontier$table
  if (!is.data.frame(d) || !all(c("k", "rms_bias") %in% names(d)) ||
      !nrow(d) || !.finite(d$k) || any(d$k < 1 | d$k != floor(d$k)) ||
      anyDuplicated(d$k) || !.finite(d$rms_bias) || any(d$rms_bias < 0))
    stop("frontier must contain a table with unique positive integer k and finite nonnegative rms_bias")
  d[order(d$k), , drop=FALSE]
}

select_aggregation_level <- function(frontier, method=c("elbow", "threshold"),
                                     max_bias=NULL, min_strength=0.05) {
  method <- match.arg(method)
  d <- .frontier_table(frontier)
  if (!.finite(min_strength) || length(min_strength) != 1L ||
      min_strength < 0 || min_strength > 1) stop("min_strength must be between 0 and 1")
  d$elbow_score <- NA_real_
  index <- NA_integer_
  reason <- "No clear elbow in the supplied K range"
  if (method == "threshold") {
    if (!.finite(max_bias) || length(max_bias) != 1L || max_bias < 0)
      stop("threshold selection requires a finite nonnegative max_bias")
    eligible <- which(d$rms_bias <= max_bias)
    if (length(eligible)) index <- eligible[1]
    reason <- if (is.na(index)) "No tested K meets max_bias" else "Smallest tested K meeting max_bias"
  } else if (nrow(d) >= 3L) {
    last <- nrow(d)
    drop <- d$rms_bias[1] - d$rms_bias[last]
    if (drop > 1e-12 * max(d$rms_bias)) {
      position <- (d$k - d$k[1]) / (d$k[last] - d$k[1])
      normalized <- (d$rms_bias - d$rms_bias[last]) / drop
      d$elbow_score <- 1 - position - normalized
      interior <- seq.int(2L, last - 1L)
      candidate <- interior[which.max(d$elbow_score[interior])]
      if (d$elbow_score[candidate] > max(min_strength, 1e-12)) {
        index <- candidate
        reason <- "Largest normalized gap below the endpoint chord"
      }
    }
  } else reason <- "Elbow selection requires at least three tested K values"
  k <- if (is.na(index)) NA_integer_ else d$k[index]
  fit <- if (is.na(index) || is.null(frontier$fits)) NULL else
    frontier$fits[[match(k, frontier$table$k)]]
  list(k=k, method=method, reason=reason,
       strength=if (is.na(index) || method != "elbow") NA_real_ else d$elbow_score[index],
       max_bias=if (method == "threshold") max_bias else NULL,
       nonmonotone=any(diff(d$rms_bias) > 1e-12 * max(d$rms_bias)),
       table=d, fit=fit)
}

plot.agg_bias_frontier <- function(x, type=c("bias", "gain"), selection=NULL,
                                   main=NULL, xlab="Number of aggregate sectors (K)",
                                   ylab=NULL, ...) {
  type <- match.arg(type)
  d <- .frontier_table(x)
  if (!is.null(selection) && (!is.list(selection) || length(selection$k) != 1L ||
      (!is.na(selection$k) && !selection$k %in% d$k))) stop("selection must refer to a tested K")
  if (type == "bias") {
    price <- identical(x$model_type, "price")
    if (is.null(main)) main <- if (price) "Price-model aggregation bias frontier" else "Aggregation bias frontier"
    if (is.null(ylab)) ylab <- if (price) "RMS price-response bias (monetary units)" else "RMS aggregation bias (input units)"
    graphics::plot(d$k, d$rms_bias, type="b", pch=19, col="#2166AC",
                   main=main, xlab=xlab, ylab=ylab, ...)
    if (!is.null(selection$max_bias)) graphics::abline(h=selection$max_bias, lty=3, col="grey40")
  } else {
    if (is.null(main)) main <- "Gain from additional sectors"
    if (is.null(ylab)) ylab <- "Bias reduction from previous tested K (%)"
    previous <- utils::head(d$rms_bias, -1L)
    gain <- c(NA_real_, ifelse(previous == 0, NA_real_,
                              100 * (previous - utils::tail(d$rms_bias, -1L)) / previous))
    limits <- range(c(0, gain[is.finite(gain)]))
    if (diff(limits) == 0) limits <- limits + c(-1, 1)
    graphics::plot(d$k, gain, type="h", lwd=3, col="#2166AC", ylim=limits,
                   main=main, xlab=xlab, ylab=ylab, ...)
    graphics::abline(h=0, col="grey60")
  }
  if (!is.null(selection) && !is.na(selection$k)) {
    graphics::abline(v=selection$k, col="#B2182B", lty=2)
    graphics::legend("topright", legend=paste(selection$method, "K =", selection$k),
                     col="#B2182B", lty=2, bty="n")
  }
  invisible(x)
}

plot.agg_bias_fit <- function(x, main="Search convergence", xlab="Completed search passes",
                              ylab=NULL,
                              legend=length(x$runs) <= 8L, ...) {
  histories <- lapply(x$runs, function(run) sqrt(run$history))
  if (is.null(ylab)) ylab <- if (identical(x$model_type, "price"))
    "RMS price-response bias (monetary units)" else "RMS aggregation bias (input units)"
  if (!length(histories) || any(lengths(histories) == 0L) ||
      !all(vapply(histories, .finite, logical(1)))) stop("fit has invalid search histories")
  colors <- grDevices::rainbow(length(histories), start=0.55, end=0.95)
  graphics::plot(range(c(0, lengths(histories) - 1L)), range(unlist(histories)), type="n",
                 main=main, xlab=xlab, ylab=ylab, ...)
  for (j in seq_along(histories)) {
    passes <- seq_along(histories[[j]]) - 1L
    graphics::lines(passes, histories[[j]], col=colors[j], lwd=2)
    graphics::points(utils::tail(passes, 1), utils::tail(histories[[j]], 1), col=colors[j],
                     pch=if (isTRUE(x$runs[[j]]$converged)) 19 else 4)
  }
  if (legend) graphics::legend("topright", legend=paste("Start", seq_along(histories)),
                               col=colors, lty=1, bty="n", cex=0.8)
  graphics::mtext("Endpoint: solid circle = converged; cross = pass limit", side=3, cex=0.7)
  invisible(x)
}
