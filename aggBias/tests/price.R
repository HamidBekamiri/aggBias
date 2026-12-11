library(aggBias)
Z <- matrix(c(10,2,1,0,3,12,2,1,1,3,8,2,0,1,2,6),4,byrow=TRUE)
f <- c(20,25,15,10); p <- price_model(Z,f); g <- c(1,1,2,2)
G <- make_G(g); X <- as.vector(t(G)%*%p$x)
W <- diag(1/X)%*%t(G)%*%diag(p$x)
Za <- t(G)%*%Z%*%G; Aa <- sweep(Za,2,X,"/")
mu <- c(.01,.02,-.01,0); S <- diag(c(.0002,.0001,.0003,.0001))
detailed <- as.vector(solve(diag(4)-t(p$A),mu))
coarse <- as.vector(solve(diag(2)-t(Aa),W%*%mu))
stopifnot(max(abs(price_response(p,mu)-detailed))<1e-14,
          max(abs(price_response(p,mu,g)-as.vector(W%*%detailed)))<1e-14,
          max(abs(price_response(p,mu,g,aggregated=TRUE)-coarse))<1e-14,
          max(abs(as.vector(bias_matrix(p,g)%*%mu)-X*(as.vector(W%*%detailed)-coarse)))<1e-13,
          abs(expected_bias(p,g,mu,S)-0.0037079229653450094)<1e-14,
          abs(sum(f*detailed)-sum(aggregate_io(p,g)$f*coarse))<1e-13,
          abs(sum(f*detailed)-sum(p$x*mu))<1e-13,
          max(abs(rowSums(W)-1))<1e-14)
deviations <- sqrt(4)*diag(sqrt(diag(S)))
shocks <- sweep(rbind(deviations,-deviations),2,mu,"+")
errors <- price_response(p,shocks,g,monetary=TRUE)-price_response(p,shocks,g,aggregated=TRUE,monetary=TRUE)
stopifnot(abs(mean(rowSums(errors^2))-expected_bias(p,g,mu,S))<1e-14,
          abs(mean(rowSums(sweep(errors^2,2,c(2,3),"*")))-expected_bias(p,g,mu,S,weights=c(2,1,3,1)))<1e-14,
          max(abs(bias_share(p,g,shocks)-rowSums(abs(errors))/rowSums(abs(price_response(p,shocks,g,monetary=TRUE)))))<1e-13)
H <- solve(diag(4)-sweep(Z,1,p$x,"/"))
Ha <- solve(diag(2)-sweep(Za,1,X,"/"))
stopifnot(max(abs(sweep(bias_matrix(p,g),2,p$x,"/")-(t(G)%*%t(H)-t(Ha)%*%t(G))))<1e-13,
          max(abs(bias_matrix(p,1:4)))<1e-13,
          is.na(bias_share(p,g,matrix(0,1,4))),
          inherits(aggregate_io(p,g),"agg_bias_price"),
          abs(expected_bias(p,g)-expected_bias(p,g,covariance=diag(.0001,4)))<1e-14,
          abs(expected_bias(price_model(Z,f,.02),g)-4*expected_bias(p,g))<1e-14,
          abs(expected_bias(price_model(Z*100,f*100),g)-10000*expected_bias(p,g))<1e-10)
grid <- as.matrix(expand.grid(rep(list(1:2),3)))
starts <- lapply(which(rowSums(grid==2)>0),function(i)c(1,grid[i,]))
qfit <- optimize_aggregation(io_model(Z,f),2,starts=starts,n_random=0)
pfit <- optimize_aggregation(p,2,starts=starts,n_random=0)
stopifnot(abs(pfit$loss-min(vapply(starts,function(a)expected_bias(p,a),numeric(1))))<1e-13,
          !identical(outer(qfit$group,qfit$group,"=="),outer(pfit$group,pfit$group,"==")))
fit <- optimize_aggregation(p,2,closed=list(1),must_link=list(c(2,3)),cannot_link=list(c(1,4)))
stopifnot(fit$group[2]==fit$group[3],sum(fit$group==fit$group[1])==1)
for(run in fit$runs) stopifnot(all(diff(run$history)<=0))
front <- aggregation_frontier(p,1:4,n_random=10)
stopifnot(select_aggregation_level(front,"threshold",max_bias=.04)$k==2,
          front$model_type=="price")
stopifnot(inherits(try(price_model(Z,f,-1),silent=TRUE),"try-error"),
          inherits(try(price_response(p,numeric(3)),silent=TRUE),"try-error"),
          inherits(try(price_response(p,numeric(4),aggregated=TRUE),silent=TRUE),"try-error"))
output <- tempfile(fileext=".pdf"); grDevices::pdf(output)
plot(front,selection=select_aggregation_level(front)); plot(pfit)
grDevices::dev.off(); unlink(output)
