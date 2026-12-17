"""Independent R mice reference comparison and negative controls."""
import shutil
import subprocess
import numpy as np
import pytest
from src.missingness.pooling import pool_scalar


@pytest.mark.parametrize('q', [[-3, -4, -2], [-3, -3, -3], [-3, -3.000001, -2.999999]])
def test_matches_r_mice(q):
    if shutil.which('Rscript') is None:
        pytest.skip('R required for independent reference')
    expr = '.libPaths(c("~/R/library",.libPaths())); p<-mice::pool.scalar(c(%s),c(1,1.2,0.8),n=272,k=16); cat(p$qbar,p$ubar,p$b,p$t,p$df,p$fmi,sep=",")' % ','.join(map(str, q))
    result = subprocess.run(['Rscript', '-e', 'options(digits=17);' + expr], capture_output=True, text=True, check=True)
    ref = np.array([float(x) for x in result.stdout.strip().split(',')])
    pooled = pool_scalar(q, [1, 1.2, .8], 256)
    actual = [pooled[k] for k in ['estimate', 'within_var', 'between_var', 'total_var', 'df', 'fmi']]
    np.testing.assert_allclose(actual, ref, rtol=1e-12, atol=1e-12)
    assert pooled['df'] < 256


@pytest.mark.parametrize('q,u,df', [([1],[1],20), ([1,2],[1,0],20), ([1,np.nan],[1,1],20), ([1,2],[1,1],0)])
def test_invalid_pooling_rejected(q,u,df):
    with pytest.raises(ValueError):
        pool_scalar(q,u,df)
