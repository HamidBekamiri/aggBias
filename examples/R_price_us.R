# From the repository root, after installing aggBias >= 0.3.0:
# Rscript examples/R_price_us.R
library(aggBias)
if (packageVersion("aggBias") < "0.3.0") stop("Install aggBias 0.3.0 first")
arg <- grep("^--file=", commandArgs(FALSE), value=TRUE)
root <- if (length(arg)) dirname(dirname(normalizePath(sub("^--file=", "", arg[1])))) else getwd()
d <- read.csv(file.path(root,"data/US_IO_2025_71.csv"),check.names=FALSE,stringsAsFactors=FALSE)
codes <- d$Sector
stopifnot(identical(names(d)[2:(length(codes)+1)],codes),!anyDuplicated(codes))
Z <- as.matrix(d[,codes])
f <- rowSums(d[,c("Household consumption","Private investment","Exports",
                  "Government purchases","Accounting adj.")])
quantity <- io_model(Z,f)
price <- price_model(Z,f,shock_sd=.01)

# Use the same budget at every K. R and Python RNGs differ, so their groupings
# and elbows need not match. Increase these settings to strengthen the search.
ks <- 2:12
n_random <- 10
max_pass <- 20
parts <- lapply(ks,function(k) {
  result <- aggregation_frontier(price,k,n_random=n_random,max_pass=max_pass,seed=123)
  cat("Price K:",k,"RMS bias:",result$table$rms_bias,"\n")
  flush.console()
  result
})
front <- parts[[1]]
front$table <- do.call(rbind,lapply(parts,function(part)part$table))
front$fits <- lapply(parts,function(part)part$fits[[1]])
front$table$best_so_far <- cummin(front$table$rms_bias)
previous <- head(front$table$rms_bias,-1)
front$table$marginal_gain_pct <- c(NA_real_,ifelse(previous==0,NA_real_,
  100*(previous-tail(front$table$rms_bias,-1))/previous))
choice <- select_aggregation_level(front)
print(front$table)
cat("Price elbow K:",choice$k,"\n",choice$reason,"\n")
fit <- choice$fit
role <- "selected price elbow"
if (is.null(fit)) {
  fit <- tail(front$fits,1)[[1]]
  role <- "largest-tested-K illustration; no price elbow selected"
}
k <- length(unique(fit$group))
qfit <- optimize_aggregation(quantity,k,n_random=n_random,max_pass=max_pass,seed=123)
cross <- data.frame(grouping=c("quantity","price"),K=k,
                    quantity_rms=sapply(list(qfit$group,fit$group),function(g)sqrt(expected_bias(quantity,g))),
                    price_rms=sapply(list(qfit$group,fit$group),function(g)sqrt(expected_bias(price,g))))
print(cross)

# A separate illustrative +1% unit-cost shock to utilities (industry code 22).
shock <- numeric(price$n); shock[match("22",codes)] <- .01
detailed <- price_response(price,shock,fit$group)
coarse <- price_response(price,shock,fit$group,aggregated=TRUE)
agg <- aggregate_io(price,fit$group)
error <- agg$x*(detailed-coarse)
stopifnot(max(abs(error-as.vector(bias_matrix(price,fit$group)%*%shock)))<1e-9,
          abs(sum(price$f*price_response(price,shock))-sum(agg$f*coarse))<1e-9)
cat("Illustrative monetary price-response error (%):",
    100*bias_share(price,fit$group,matrix(shock,nrow=1)),"\n")

out <- file.path(root,"examples/R_price_us_output")
dir.create(out,recursive=TRUE,showWarnings=FALSE)
write.csv(front$table,file.path(out,"price_frontier.csv"),row.names=FALSE)
write.csv(cross,file.path(out,"cross_evaluation.csv"),row.names=FALSE)
write.csv(data.frame(code=codes,industry=d$Description,group=fit$group),
          file.path(out,"price_groups.csv"),row.names=FALSE)
write.csv(data.frame(group=seq_len(k),detailed_pct=100*detailed,coarse_pct=100*coarse,
                     monetary_error=error),file.path(out,"price_responses.csv"),row.names=FALSE)
writeLines(c(paste("Role:",role),paste("Suggested K:",choice$k),
             paste("Compared at K:",k),paste("Selection:",choice$reason),
             paste("Search:",n_random,"starts;",max_pass,"passes; seed 123"),
             "Price shocks: zero mean, covariance 0.01^2 I; unit-cost changes.",
             "Quantity shocks: zero mean, covariance diag(f^2); monetary demand changes.",
             "Cross-evaluation magnitudes across different shock distributions are not accuracy rankings."),
           file.path(out,"summary.txt"))
draw <- function() {
  old <- par(mfrow=c(1,3),mar=c(5,5,4,1)); on.exit(par(old))
  plot(front,selection=choice)
  plot(front,type="gain",selection=choice)
  plot(fit,legend=FALSE)
}
png(file.path(out,"diagnostics.png"),width=1800,height=600,res=130); draw(); dev.off()
pdf(file.path(out,"diagnostics.pdf"),width=14,height=5); draw(); dev.off()
