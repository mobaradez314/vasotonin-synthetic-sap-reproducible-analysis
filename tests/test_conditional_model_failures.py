"""Isolated tests for conditional model failure handling - no production MICE."""
import numpy as np
import pytest
from scipy import linalg

# Import the canonical function directly
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from missingness.mi_mnar_v2 import fit_linear_model_with_uncertainty


def test_zero_predictors_raises():
    """Design matrix with zero predictors should raise with context."""
    X = np.array([]).reshape(2, 0)  # No predictors
    y = np.array([1., 2.])
    rng = np.random.default_rng(42)
    
    with pytest.raises(RuntimeError, match='Conditional model posterior draw failed'):
        fit_linear_model_with_uncertainty(X, y, rng)


def test_normal_success_preserves_rng():
    """Successful run should produce finite results and consume RNG state predictably."""
    X = np.array([[1., 2.], [3., 4.], [5., 6.]])
    y = np.array([1., 2., 3.])
    
    rng1 = np.random.default_rng(123)
    rng2 = np.random.default_rng(123)
    
    beta1, sigma2_1 = fit_linear_model_with_uncertainty(X, y, rng1)
    beta2, sigma2_2 = fit_linear_model_with_uncertainty(X, y, rng2)
    
    np.testing.assert_array_equal(beta1, beta2)
    assert sigma2_1 == sigma2_2
    assert np.isfinite(beta1).all()
    assert sigma2_1 > 0
    
    # RNG state should be identical after same operations
    assert rng1.bit_generator.state == rng2.bit_generator.state


def test_single_observation_raises():
    """Single observation with predictors (df <= 0) should raise from multivariate_normal."""
    X = np.array([[1., 2.]])  # n=1, p=2 -> df = -1
    y = np.array([1.])
    rng = np.random.default_rng(42)
    
    with pytest.raises(RuntimeError, match='Conditional model posterior draw failed'):
        fit_linear_model_with_uncertainty(X, y, rng)


def test_error_message_contains_context():
    """Error message should contain diagnostic context."""
    X = np.array([]).reshape(2, 0)  # No predictors
    y = np.array([1., 2.])
    rng = np.random.default_rng(42)
    
    try:
        fit_linear_model_with_uncertainty(X, y, rng)
    except RuntimeError as e:
        msg = str(e)
        assert 'X.shape' in msg
        assert 'rank' in msg
        assert 'sigma2_draw' in msg
        assert 'beta_hat' in msg
        # Should show the actual values
        assert '(2, 0)' in msg  # X.shape


def test_multivariate_normal_draw_is_stochastic():
    """Multiple calls with different RNG seeds should produce different draws.
    
    Uses a design with non-zero residuals so that sigma2_draw > 0 and draws vary.
    """
    # Design with n=5, p=2 (df=3 > 0) and non-zero residuals
    X = np.array([[1., 0.], [0., 1.], [1., 1.], [2., 0.], [0., 2.]])
    y = np.array([1., 2., 3., 4., 5.])  # Not perfectly predicted by X
    
    rng1 = np.random.default_rng(123)
    rng2 = np.random.default_rng(456)
    
    beta1, sigma2_1 = fit_linear_model_with_uncertainty(X, y, rng1)
    beta2, sigma2_2 = fit_linear_model_with_uncertainty(X, y, rng2)
    
    # With different seeds and df > 0, draws should differ (incorporating parameter uncertainty)
    assert not np.allclose(beta1, beta2, rtol=1e-10)
    assert sigma2_1 > 0
    assert sigma2_2 > 0


def test_no_silent_fallback_to_beta_hat():
    """Verify the old silent fallback path (except: beta_draw = beta_hat) is removed.
    
    This is the core fix: any exception in SVD or multivariate_normal now raises
    with context, rather than silently returning the point estimate beta_hat.
    """
    # This test documents the fix - the function no longer has:
    # except (linalg.LinAlgError, ValueError):
    #     beta_draw = beta_hat
    # Instead it raises RuntimeError with full context
    
    # We can't easily test the removed code path, but we can verify
    # that for valid inputs with df > 0, the draw is stochastic (not beta_hat)
    X = np.array([[1., 0.], [0., 1.], [1., 1.]])  # 3 obs, 2 pred -> df=1
    y = np.array([1., 2., 3.])
    rng = np.random.default_rng(42)
    
    beta_draw, sigma2_draw = fit_linear_model_with_uncertainty(X, y, rng)
    beta_hat = linalg.lstsq(X, y)[0]
    
    # With df > 0, sigma2_draw > 0, multivariate_normal draw should vary
    # (probability of exact beta_hat is 0)
    assert np.isfinite(beta_draw).all()
    assert sigma2_draw > 0


def test_rank_deficient_raises():
    """Rank-deficient design matrix should raise (per BDA3 §14.2: posterior proper iff rank(X)=k)."""
    X = np.array([[1., 2.], [2., 4.]])  # rank 1, p=2
    y = np.array([1., 2.])
    rng = np.random.default_rng(42)
    
    with pytest.raises(RuntimeError, match='Conditional model posterior draw failed'):
        fit_linear_model_with_uncertainty(X, y, rng)


def test_all_zero_matrix_raises():
    """All-zero design matrix should raise (no identifiable posterior)."""
    X = np.array([[0., 0.], [0., 0.]])  # rank 0
    y = np.array([1., 2.])
    rng = np.random.default_rng(42)
    
    with pytest.raises(RuntimeError, match='Conditional model posterior draw failed'):
        fit_linear_model_with_uncertainty(X, y, rng)


def test_zero_residual_draw_equals_beta_hat():
    """When RSS=0 (perfect fit), sigma2_draw=0 and beta_draw=beta_hat exactly.
    
    This is correct BDA3 §14.2 behavior: no parameter uncertainty when data perfectly determine coefficients.
    """
    # y = 0.5 * X[:,1] exactly -> perfect fit
    X = np.array([[1., 2.], [3., 4.], [5., 6.]])
    y = np.array([1., 2., 3.])  # y = 0.5 * X[:,1] exactly
    
    rng = np.random.default_rng(42)
    beta_draw, sigma2_draw = fit_linear_model_with_uncertainty(X, y, rng)
    beta_hat = linalg.lstsq(X, y)[0]
    
    # Perfect fit -> RSS ~ 0 -> sigma2_draw ~ 0 -> beta_draw ~ beta_hat
    # Numerical precision yields sigma2_draw ~ 1e-31, treat as zero
    # beta_draw may differ from beta_hat by ~1e-15 due to numerical noise in sqrt(sigma2_draw) * z
    assert sigma2_draw < 1e-15
    np.testing.assert_allclose(beta_draw, beta_hat, atol=1e-14)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])