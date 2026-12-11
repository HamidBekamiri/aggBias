# Install aggBias >= 0.2.0 first; run from the repository root:
# Rscript examples/choose_sector_count.R
# Synthetic illustration; it is not an estimate for the US or Danish data.
library(aggBias)
if (packageVersion("aggBias") < "0.2.0") stop("Install aggBias 0.2.0 or later first")

sector <- rep(1:3, each=3)
structure <- matrix(c(9,1,2, 2,12,1, 1,3,7),3,byrow=TRUE)
Z <- structure[sector,sector]
Z <- Z + outer(1:9,1:9,function(i,j) ((i * j) %% 5) / 10)
model <- io_model(Z,20 + 1:9)

front <- aggregation_frontier(model,1:9,n_random=20,max_pass=20,seed=1)
choice <- select_aggregation_level(front)
print(front$table)
cat("Suggested K:",choice$k,"\nReason:",choice$reason,"\n")
cat("Nonmonotone frontier:",choice$nonmonotone,"\n")

out <- "examples/frontier_demo"
dir.create(out,showWarnings=FALSE,recursive=TRUE)
write.csv(front$table,file.path(out,"frontier.csv"),row.names=FALSE)
if (!is.null(choice$fit)) {
  write.csv(data.frame(industry=1:9,group=choice$fit$group),
            file.path(out,"selected_groups.csv"),row.names=FALSE)
}

draw <- function() {
  old <- par(mfrow=c(1,3),mar=c(5,5,4,1))
  on.exit(par(old))
  plot(front,selection=choice)
  plot(front,type="gain",selection=choice)
  if (!is.null(choice$fit)) plot(choice$fit,legend=FALSE) else {
    plot.new()
    text(0.5,0.5,"No clear elbow in this range")
  }
}
png(file.path(out,"frontier_diagnostics.png"),width=1800,height=600,res=130)
draw()
dev.off()
pdf(file.path(out,"frontier_diagnostics.pdf"),width=14,height=5)
draw()
dev.off()
