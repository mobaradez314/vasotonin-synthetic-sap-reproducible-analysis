"""Scalar Rubin pooling with finite-sample Barnard--Rubin inference."""
import numpy as np
from scipy import stats


def pool_scalar(estimates, variances, df_complete):
    """Pool independent completed-data estimates; df_complete is residual df.

    Uses the finite-sample formula implemented by R mice::pool.scalar.
    Reject incomplete/nonfinite inputs rather than silently dropping fits.
    """
    q = np.asarray(estimates, dtype=float)
    u = np.asarray(variances, dtype=float)
    if q.ndim != 1 or q.size < 2 or u.shape != q.shape:
        raise ValueError('At least two paired scalar estimates and variances required')
    if not np.isfinite(q).all() or not np.isfinite(u).all() or (u <= 0).any():
        raise ValueError('Estimates must be finite and variances finite and positive')
    if not np.isfinite(df_complete) or df_complete <= 0:
        raise ValueError('Finite positive complete-data residual df required')
    m = q.size
    estimate = float(q.mean())
    within = float(u.mean())
    between = float(q.var(ddof=1))
    total = within + (1 + 1 / m) * between
    fraction = (1 + 1 / m) * between / total
    tmp = (1 - fraction) * (1 + df_complete) * df_complete
    df = (m - 1) * tmp / ((df_complete + 3) * (m - 1) + fraction ** 2 * tmp)
    r = (1 + 1 / m) * between / within
    fmi = (r + 2 / (df + 3)) / (r + 1)
    se = float(np.sqrt(total))
    critical = stats.t.ppf(0.975, df)
    return dict(estimate=estimate, within_var=within, between_var=between,
                total_var=total, se=se, df=float(df), fmi=float(fmi),
                ci_95=[float(estimate - critical * se), float(estimate + critical * se)],
                p_value=float(2 * stats.t.sf(abs(estimate / se), df)))
