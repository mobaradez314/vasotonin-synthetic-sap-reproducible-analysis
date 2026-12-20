"""Firth penalized logistic regression for handling separation in sparse events."""
import numpy as np
from scipy import linalg, optimize

def firth_logistic(X, y, max_iter=100, tol=1e-8):
    """
    Firth penalized logistic regression using modified IRLS.
    
    Adds Jeffreys prior penalty (0.5 * log|I(beta)|) to log-likelihood.
    Handles complete and quasi-complete separation.
    
    Returns: beta, cov, p_predicted
    """
    n, p = X.shape
    beta = np.zeros(p)
    
    for iteration in range(max_iter):
        eta = X @ beta
        p_pred = 1 / (1 + np.exp(-eta))
        W = p_pred * (1 - p_pred)
        
        # Hat matrix diagonal for Firth adjustment
        # h_i = x_i^T (X^T W X)^(-1) x_i * w_i
        # H = W^(1/2) X (X^T W X)^(-1) X^T W^(1/2)
        # Diagonal: h = row_sums( (W^(1/2) X) @ inv(X^T W X) @ (W^(1/2) X)^T )
        W_sqrt = np.sqrt(W)
        X_weighted = (W_sqrt[:, None] * X)
        try:
            inv_XTWX = linalg.inv(X_weighted.T @ X_weighted)
            # Correct diagonal calculation
            h = np.sum(X_weighted * (X_weighted @ inv_XTWX), axis=1)
        except linalg.LinAlgError:
            # Fallback: no Firth adjustment
            h = np.zeros(n)
        
        # Firth-adjusted working response
        # Adjusted score: X^T (y - p + 0.5 * h * (1 - 2p))
        adj = 0.5 * h * (1 - 2 * p_pred)
        z = eta + (y - p_pred + adj) / (W + 1e-10)
        
        # Weighted least squares
        XTWX = X.T @ (W[:, None] * X)
        XTWz = X.T @ (W * z)
        
        try:
            beta_new = linalg.solve(XTWX, XTWz, assume_a='pos')
        except linalg.LinAlgError:
            beta_new = linalg.pinv(XTWX) @ XTWz
        
        if np.max(np.abs(beta_new - beta)) < tol:
            beta = beta_new
            break
        beta = beta_new
    
    # Final probabilities and variance
    eta = X @ beta
    p_pred = 1 / (1 + np.exp(-eta))
    W = p_pred * (1 - p_pred)
    
    # Variance: (X^T W X)^(-1)
    try:
        cov = linalg.inv(X.T @ (W[:, None] * X))
    except linalg.LinAlgError:
        cov = linalg.pinv(X.T @ (W[:, None] * X))
    
    return beta, cov, p_pred

def check_separation(X, y):
    """Check for complete/quasi-complete separation using linear programming."""
    from scipy import optimize
    n, rank = X.shape
    signed = (2 * y - 1)[:, None] * X
    separation = optimize.linprog(
        -signed.sum(axis=0), 
        A_ub=-signed, 
        b_ub=np.zeros(n), 
        bounds=[(-1, 1)] * rank, 
        method='highs'
    )
    if not separation.success:
        return True, 'diagnostic_failed'
    has_sep = -separation.fun > 1e-7
    return has_sep, -separation.fun
