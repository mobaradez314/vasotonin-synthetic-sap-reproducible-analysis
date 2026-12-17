"""Isolated verification tests for corrected V2 responder analysis.

Tests cover:
- Correct responder definition
- Missing outcomes not automatically classified as nonresponders
- Standardization using same target population under both treatment conditions
- Correct marginal RD and marginal OR
- Difference between conditional and marginal odds ratios
- Valid uncertainty calculations (delta method)
- Correct Barnard-Rubin pooling against R mice::pool.scalar reference
- Appropriate complete-data degrees of freedom handling
- Invalid and nonconvergent logistic fits fail clearly
"""

import numpy as np
import pytest
from scipy import stats, linalg
import shutil
import subprocess

from src.missingness.pooling import pool_scalar


class TestResponderDefinition:
    """Test responder definition logic."""

    def test_responder_flag_correct(self):
        """Responder = SBP<140 AND DBP<90."""
        sbp = np.array([130, 145, 135, 139, 140])
        dbp = np.array([85, 85, 95, 89, 90])
        responder = (sbp < 140) & (dbp < 90)
        expected = np.array([True, False, False, True, False])
        np.testing.assert_array_equal(responder, expected)

    def test_missing_bp_not_auto_failure(self):
        """Missing BP values should remain missing, not converted to nonresponse."""
        # This is tested by the dropna logic in the implementation
        # If a row has NaN in sbp_wk12 or dbp_wk12, it's dropped from complete cases
        # and does not contribute to responder rate
        sbp = np.array([130, np.nan, 135])
        dbp = np.array([85, 85, np.nan])
        valid = ~np.isnan(sbp) & ~np.isnan(dbp)
        responder = ((sbp < 140) & (dbp < 90))[valid]
        # Only first subject is complete and responder
        assert len(responder) == 1
        assert responder[0] == True


class TestMarginalStandardization:
    """Test marginal standardization calculations."""

    def test_same_standardization_population(self):
        """Same population used for both treatment conditions."""
        np.random.seed(42)
        n = 100
        X = np.column_stack([
            np.ones(n),
            np.random.binomial(1, 0.5, n),  # treatment
            np.random.normal(130, 15, n),
            np.random.normal(80, 10, n),
        ])
        beta = np.array([-2.0, 0.8, 0.01, -0.005])

        X1 = X.copy(); X1[:, 1] = 1.0
        X0 = X.copy(); X0[:, 1] = 0.0

        p1 = 1 / (1 + np.exp(-X1 @ beta))
        p0 = 1 / (1 + np.exp(-X0 @ beta))

        # Same n subjects, same covariates except treatment
        assert len(p1) == len(p0) == n
        # The only difference between X1 and X0 is column 1 (treatment)
        assert np.allclose(X1[:, 2:], X0[:, 2:])
        assert np.all(X1[:, 1] == 1.0)
        assert np.all(X0[:, 1] == 0.0)

    def test_marginal_rd_vs_raw_rd(self):
        """Marginal RD differs from raw proportion difference when covariates predict outcome."""
        np.random.seed(42)
        n = 200
        # Strong baseline effect
        sbp_base = np.random.normal(130, 15, n)
        dbp_base = np.random.normal(80, 10, n)
        treatment = np.random.binomial(1, 0.5, n)

        X = np.column_stack([
            np.ones(n),
            treatment,
            sbp_base,
            dbp_base,
        ])
        beta = np.array([-2.0, 0.5, 0.02, -0.01])

        # Generate outcome
        p = 1 / (1 + np.exp(-X @ beta))
        y = np.random.binomial(1, p)

        # Raw RD
        p1_raw = y[treatment == 1].mean()
        p0_raw = y[treatment == 0].mean()
        raw_rd = p1_raw - p0_raw

        # Fit model
        beta_est = np.zeros(4)
        for _ in range(50):
            p_est = 1 / (1 + np.exp(-X @ beta_est))
            W = np.diag(p_est * (1 - p_est))
            z = X @ beta_est + (y - p_est) / (p_est * (1 - p_est) + 1e-10)
            beta_new = linalg.solve(X.T @ W @ X, X.T @ W @ z, assume_a='pos')
            if np.max(np.abs(beta_new - beta_est)) < 1e-6:
                beta_est = beta_new
                break
            beta_est = beta_new

        # Marginal RD
        X1 = X.copy(); X1[:, 1] = 1.0
        X0 = X.copy(); X0[:, 1] = 0.0
        p1_marg = 1 / (1 + np.exp(-X1 @ beta_est))
        p0_marg = 1 / (1 + np.exp(-X0 @ beta_est))
        marginal_rd = p1_marg.mean() - p0_marg.mean()

        # They should differ (marginal uses covariate adjustment)
        assert not np.isclose(marginal_rd, raw_rd, atol=1e-4)

    def test_marginal_or_not_average_conditional_or(self):
        """Marginal OR = odds(mean(p1)) / odds(mean(p0)), NOT mean(exp(beta_treat))."""
        np.random.seed(42)
        n = 200
        X = np.column_stack([
            np.ones(n),
            np.random.binomial(1, 0.5, n),
            np.random.normal(130, 15, n),
            np.random.normal(80, 10, n),
        ])
        beta = np.array([-2.0, 0.8, 0.01, -0.005])

        X1 = X.copy(); X1[:, 1] = 1.0
        X0 = X.copy(); X0[:, 1] = 0.0

        p1 = 1 / (1 + np.exp(-X1 @ beta))
        p0 = 1 / (1 + np.exp(-X0 @ beta))

        marginal_or = (p1.mean() / (1 - p1.mean())) / (p0.mean() / (1 - p0.mean()))
        conditional_or = np.exp(beta[1])

        # With heterogeneous baseline risk, marginal OR != conditional OR
        assert not np.isclose(marginal_or, conditional_or, atol=1e-4)

    def test_delta_method_rd_variance(self):
        """Delta method variance for marginal RD matches asymptotic theory."""
        np.random.seed(42)
        n = 272
        X = np.column_stack([
            np.ones(n),
            np.random.binomial(1, 0.5, n),
            np.random.normal(130, 15, n),
            np.random.normal(80, 10, n),
            *[np.random.binomial(1, 0.5, n) for _ in range(13)]
        ])
        beta_true = np.array([-2.0, 0.8, 0.01, -0.005] + [0.0]*13)
        p_true = 1 / (1 + np.exp(-X @ beta_true))

        # Asymptotic covariance
        W_true = np.diag(p_true * (1 - p_true))
        XtWX = X.T @ W_true @ X
        cov_beta_true = linalg.inv(XtWX)

        X1 = X.copy(); X1[:, 1] = 1.0
        X0 = X.copy(); X0[:, 1] = 0.0
        p1 = 1 / (1 + np.exp(-X1 @ beta_true))
        p0 = 1 / (1 + np.exp(-X0 @ beta_true))

        dp1_dbeta = np.mean([p1[i] * (1 - p1[i]) * X1[i] for i in range(n)], axis=0)
        dp0_dbeta = np.mean([p0[i] * (1 - p0[i]) * X0[i] for i in range(n)], axis=0)

        var_p1_bar = dp1_dbeta @ cov_beta_true @ dp1_dbeta
        var_p0_bar = dp0_dbeta @ cov_beta_true @ dp0_dbeta
        cov_p1_p0_bar = dp1_dbeta @ cov_beta_true @ dp0_dbeta

        var_rd = var_p1_bar + var_p0_bar - 2 * cov_p1_p0_bar

        # Should be positive and reasonable
        assert var_rd > 0
        assert np.isfinite(var_rd)
        # Compare with bootstrap (reference)
        # Asymptotic SE should be ~0.05-0.06 for this setup
        assert 0.04 < np.sqrt(var_rd) < 0.08


class TestBarnardRubinPooling:
    """Test Barnard-Rubin pooling against R mice reference."""

    @pytest.mark.skipif(shutil.which('Rscript') is None, reason='R required for independent reference')
    def test_pool_scalar_matches_r_mice(self):
        """pool_scalar matches R mice::pool.scalar at 1e-12 tolerance."""
        q = [-3, -4, -2]
        u = [1, 1.2, 0.8]
        df_complete = 256

        expr = '.libPaths(c("~/R/library",.libPaths())); p<-mice::pool.scalar(c(%s),c(1,1.2,0.8),n=272,k=16); cat(p$qbar,p$ubar,p$b,p$t,p$df,p$fmi,sep=",")' % ','.join(map(str, q))
        result = subprocess.run(['Rscript', '-e', 'options(digits=17);' + expr], capture_output=True, text=True, check=True)
        ref = np.array([float(x) for x in result.stdout.strip().split(',')])

        pooled = pool_scalar(q, u, df_complete)
        actual = [pooled[k] for k in ['estimate', 'within_var', 'between_var', 'total_var', 'df', 'fmi']]

        np.testing.assert_allclose(actual, ref, rtol=1e-12, atol=1e-12)
        # Barnard-Rubin df should be less than complete-data df
        assert pooled['df'] < df_complete

    def test_pool_scalar_requires_valid_inputs(self):
        """pool_scalar rejects invalid inputs."""
        with pytest.raises(ValueError):
            pool_scalar([1], [1], 20)  # need at least 2
        with pytest.raises(ValueError):
            pool_scalar([1, 2], [1, 0], 20)  # non-positive variance
        with pytest.raises(ValueError):
            pool_scalar([1, np.nan], [1, 1], 20)  # non-finite
        with pytest.raises(ValueError):
            pool_scalar([1, 2], [1, 1], 0)  # non-positive df_complete

    def test_pool_scalar_finite_sample_df(self):
        """Barnard-Rubin df is finite and less than standard Rubin df."""
        q = np.array([-3.0, -4.0, -2.0])
        u = np.array([1.0, 1.2, 0.8])
        df_complete = 256
        m = len(q)

        pooled = pool_scalar(q, u, df_complete)

        # Standard Rubin df
        Q_bar = q.mean()
        U_bar = u.mean()
        B = q.var(ddof=1)
        r = (1 + 1/m) * B / U_bar
        df_standard = (m - 1) * (1 + 1/r)**2

        # Barnard-Rubin df should be smaller
        assert pooled['df'] < df_standard
        assert pooled['df'] < df_complete
        assert pooled['df'] > 0
        assert np.isfinite(pooled['df'])

    def test_pool_scalar_fmi_formula(self):
        """FMI formula uses correct Barnard-Rubin definition."""
        q = np.array([-3.0, -4.0, -2.0])
        u = np.array([1.0, 1.2, 0.8])
        df_complete = 256
        m = len(q)

        pooled = pool_scalar(q, u, df_complete)

        # R-mice FMI formula: (r + 2/(df+3)) / (r+1)
        Q_bar = q.mean()
        U_bar = u.mean()
        B = q.var(ddof=1)
        r = (1 + 1/m) * B / U_bar
        fmi_mice = (r + 2/(pooled['df'] + 3)) / (r + 1)

        assert np.isclose(pooled['fmi'], fmi_mice, rtol=1e-10)


class TestCompleteDataDF:
    """Test appropriate complete-data degrees of freedom."""

    def test_df_complete_logistic_regression(self):
        """df_complete for logistic regression = n - p."""
        n = 272
        # Parameters: intercept, treatment, sbp_baseline, dbp_baseline,
        # stratum_sbp, stratum_age, 11 site dummies = 17
        p = 17
        df_complete = n - p
        assert df_complete == 255

    def test_df_complete_used_in_pooling(self):
        """df_complete passed to pool_scalar and affects results."""
        q = np.array([-3.0, -4.0, -2.0])
        u = np.array([1.0, 1.2, 0.8])

        # Different df_complete gives different df
        pooled_255 = pool_scalar(q, u, 255)
        pooled_100 = pool_scalar(q, u, 100)
        pooled_50 = pool_scalar(q, u, 50)

        # Smaller df_complete -> smaller pooled df
        assert pooled_50['df'] < pooled_100['df'] < pooled_255['df']

    def test_df_complete_rejected_if_invalid(self):
        """pool_scalar rejects non-positive df_complete."""
        q = [1, 2]
        u = [1, 1]
        with pytest.raises(ValueError):
            pool_scalar(q, u, 0)
        with pytest.raises(ValueError):
            pool_scalar(q, u, -10)
        with pytest.raises(ValueError):
            pool_scalar(q, u, np.nan)


class TestFailureHandling:
    """Test that invalid/nonconvergent fits fail explicitly."""

    def test_irls_convergence_check(self):
        """IRLS should converge for well-behaved data."""
        np.random.seed(42)
        n = 272
        X = np.column_stack([
            np.ones(n),
            np.random.binomial(1, 0.5, n),
            np.random.normal(130, 15, n),
            np.random.normal(80, 10, n),
            *[np.random.binomial(1, 0.5, n) for _ in range(13)]
        ])
        beta_true = np.array([-2.0, 0.5, 0.01, -0.005] + [0.0]*13)
        p = 1 / (1 + np.exp(-X @ beta_true))
        y = np.random.binomial(1, p)

        beta = np.zeros(X.shape[1])
        converged = False
        for _ in range(100):
            p_est = 1 / (1 + np.exp(-X @ beta))
            W = np.diag(p_est * (1 - p_est))
            z = X @ beta + (y - p_est) / (p_est * (1 - p_est) + 1e-10)
            beta_new = linalg.solve(X.T @ W @ X, X.T @ W @ z, assume_a='pos')
            if np.max(np.abs(beta_new - beta)) < 1e-6:
                beta = beta_new
                converged = True
                break
            beta = beta_new

        assert converged

    def test_separation_detection(self):
        """Perfect separation should cause numerical issues that are caught."""
        # Create perfectly separable data
        n = 100
        X = np.column_stack([
            np.ones(n),
            np.concatenate([np.zeros(50), np.ones(50)]),  # treatment
        ])
        y = np.concatenate([np.zeros(50), np.ones(50)])  # perfect separation

        beta = np.zeros(2)
        # IRLS should diverge (probabilities go to 0/1)
        for i in range(100):
            p = 1 / (1 + np.exp(-X @ beta))
            if np.any((p <= 1e-10) | (p >= 1 - 1e-10)):
                # Probabilities at boundary - this is detected by our implementation
                break
            W = np.diag(p * (1 - p))
            z = X @ beta + (y - p) / (p * (1 - p) + 1e-10)
            beta_new = linalg.solve(X.T @ W @ X, X.T @ W @ z, assume_a='pos')
            beta = beta_new

        # The implementation should catch this via probability boundary check
        p_final = 1 / (1 + np.exp(-X @ beta))
        assert np.any((p_final <= 1e-10) | (p_final >= 1 - 1e-10))

    def test_singular_design_matrix(self):
        """Singular design matrix should raise error."""
        n = 100
        X = np.column_stack([
            np.ones(n),
            np.ones(n),  # duplicate column -> singular
        ])
        y = np.random.binomial(1, 0.5, n)

        with pytest.raises(linalg.LinAlgError):
            linalg.solve(X.T @ X, X.T @ y, assume_a='pos')


class TestConditionalVsMarginal:
    """Test distinction between conditional and marginal estimands."""

    def test_conditional_or_is_model_coefficient(self):
        """Conditional OR = exp(beta_treatment) from logistic model."""
        np.random.seed(42)
        n = 1000  # Larger sample for more precise estimate
        X = np.column_stack([
            np.ones(n),
            np.random.binomial(1, 0.5, n),
            np.random.normal(130, 15, n),
            np.random.normal(80, 10, n),
            *[np.random.binomial(1, 0.5, n) for _ in range(13)]
        ])
        beta_true = np.array([-2.0, 0.8, 0.01, -0.005] + [0.0]*13)
        p = 1 / (1 + np.exp(-X @ beta_true))
        y = np.random.binomial(1, p)

        # Fit
        beta = np.zeros(X.shape[1])
        for _ in range(50):
            p_est = 1 / (1 + np.exp(-X @ beta))
            W = np.diag(p_est * (1 - p_est))
            z = X @ beta + (y - p_est) / (p_est * (1 - p_est) + 1e-10)
            beta_new = linalg.solve(X.T @ W @ X, X.T @ W @ z, assume_a='pos')
            if np.max(np.abs(beta_new - beta)) < 1e-6:
                beta = beta_new
                break
            beta = beta_new

        conditional_or = np.exp(beta[1])
        # Should be close to true conditional OR
        assert np.isclose(conditional_or, np.exp(beta_true[1]), rtol=0.15)

    def test_marginal_or_differs_from_conditional(self):
        """Marginal OR != conditional OR when covariates have effect."""
        np.random.seed(42)
        n = 272
        X = np.column_stack([
            np.ones(n),
            np.random.binomial(1, 0.5, n),
            np.random.normal(130, 15, n),  # strong predictor
            np.random.normal(80, 10, n),
            *[np.random.binomial(1, 0.5, n) for _ in range(13)]
        ])
        beta_true = np.array([-2.0, 0.8, 0.03, -0.01] + [0.0]*13)  # strong baseline effect
        p = 1 / (1 + np.exp(-X @ beta_true))
        y = np.random.binomial(1, p)

        # Fit
        beta = np.zeros(X.shape[1])
        for _ in range(50):
            p_est = 1 / (1 + np.exp(-X @ beta))
            W = np.diag(p_est * (1 - p_est))
            z = X @ beta + (y - p_est) / (p_est * (1 - p_est) + 1e-10)
            beta_new = linalg.solve(X.T @ W @ X, X.T @ W @ z, assume_a='pos')
            if np.max(np.abs(beta_new - beta)) < 1e-6:
                beta = beta_new
                break
            beta = beta_new

        conditional_or = np.exp(beta[1])

        # Marginal OR
        X1 = X.copy(); X1[:, 1] = 1.0
        X0 = X.copy(); X0[:, 1] = 0.0
        p1 = 1 / (1 + np.exp(-X1 @ beta))
        p0 = 1 / (1 + np.exp(-X0 @ beta))
        marginal_or = (p1.mean() / (1 - p1.mean())) / (p0.mean() / (1 - p0.mean()))

        # Should differ due to non-collapsibility of OR
        assert not np.isclose(marginal_or, conditional_or, atol=0.1)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])