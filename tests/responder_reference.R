# Independent reference: R GLM fit, native covariance, numerical gradients,
# native mice pooling. Never imports or invokes the Python implementation.
args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args) == 2)
options(digits=17, warn=2)
stopifnot(requireNamespace('mice'), requireNamespace('numDeriv'), requireNamespace('jsonlite'))
files <- sort(list.files(args[1], pattern='^completed-[0-9]+.csv$', full.names=TRUE))
stopifnot(length(files) >= 2)
details <- lapply(files, function(file) {
  d <- read.csv(file, check.names=FALSE)
  d$y <- as.integer(d$sbp_wk12 < 140 & d$dbp_wk12 < 90)
  covariates <- c('treatment_arm','sbp_baseline','dbp_baseline',
                  'randomization_stratum_sbp','randomization_stratum_age',
                  sort(grep('^site_id_',names(d),value=TRUE)))
  fit <- glm(reformulate(covariates, response='y'), data=d, family=binomial(),
             control=glm.control(epsilon=1e-12,maxit=100), singular.ok=FALSE,
             na.action=na.fail)
  stopifnot(fit$converged, all(is.finite(coef(fit))), !fit$boundary)
  d1 <- d; d1$treatment_arm <- 1
  d0 <- d; d0$treatment_arm <- 0
  x1 <- model.matrix(delete.response(terms(fit)),d1)
  x0 <- model.matrix(delete.response(terms(fit)),d0)
  transform <- function(b) {
    mu1 <- mean(plogis(x1 %*% b)); mu0 <- mean(plogis(x0 %*% b))
    c(mu1-mu0, qlogis(mu1)-qlogis(mu0), mu1, mu0)
  }
  est <- transform(coef(fit))
  J <- numDeriv::jacobian(transform,coef(fit))
  V <- J %*% vcov(fit) %*% t(J)
  list(marginal_rd=est[1],marginal_log_or=est[2],marginal_p1_bar=est[3],marginal_p0_bar=est[4],
       marginal_rd_var=V[1,1],marginal_log_or_var=V[2,2],marginal_or=exp(est[2]),
       conditional_log_or=unname(coef(fit)['treatment_arm']),
       conditional_se_log_or=sqrt(vcov(fit)['treatment_arm','treatment_arm']),
       n_complete=nrow(d),rank=fit$rank,df_complete=fit$df.residual,
       responder_rate_placebo=mean(d$y[d$treatment_arm==0]),
       responder_rate_vasotonin=mean(d$y[d$treatment_arm==1]))
})
pool <- function(qname,uname) {
  q <- vapply(details,function(x)x[[qname]],numeric(1))
  u <- vapply(details,function(x)x[[uname]],numeric(1))
  n <- details[[1]]$n_complete; k <- details[[1]]$rank
  p <- mice::pool.scalar(q,u,n=n,k=k)
  se <- sqrt(p$t); ci <- p$qbar+c(-1,1)*qt(.975,p$df)*se
  list(estimate=p$qbar,se=se,ci_95=ci,df=p$df,fmi=p$fmi,
       p_value=2*pt(-abs(p$qbar/se),p$df),within_var=p$ubar,between_var=p$b,total_var=p$t)
}
rd <- pool('marginal_rd','marginal_rd_var')
lor <- pool('marginal_log_or','marginal_log_or_var')
result <- list(per_imputation=details,risk_difference=rd,pooled_log_or=lor,
               odds_ratio=list(estimate=exp(lor$estimate),ci_95=exp(lor$ci_95)),
               environment=list(R=R.version.string,mice=as.character(packageVersion('mice')),
                                numDeriv=as.character(packageVersion('numDeriv')),
                                jsonlite=as.character(packageVersion('jsonlite'))))
jsonlite::write_json(result,args[2],auto_unbox=TRUE,digits=NA,pretty=TRUE)
cat('Independent GLM + numerical delta + mice complete comparison reference written\n')
