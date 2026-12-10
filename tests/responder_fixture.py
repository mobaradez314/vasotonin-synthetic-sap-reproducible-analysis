"""Small completed-data fixtures, never invokes imputation or reads trial data."""
import numpy as np
import pandas as pd


def completed_fixture(seed=3183, n=144):
    rng = np.random.default_rng(seed)
    treatment = np.tile([0, 1], n // 2)
    site = rng.permutation(np.arange(n) % 12)
    sbp = rng.normal(145, 11, n)
    dbp = rng.normal(88, 7, n)
    sbp_stratum = (sbp >= 145).astype(int)
    age_stratum = rng.binomial(1, 0.5, n)
    p = 1 / (1 + np.exp(-(-0.3 + 0.65 * treatment - 0.065 * (sbp - 145) + 0.04 * (dbp - 88) + 0.2 * age_stratum)))
    y = rng.binomial(1, p)
    frame = pd.DataFrame(dict(subject_id=[f'fixture-{i}' for i in range(n)],
                              treatment_arm=treatment, sbp_baseline=sbp,
                              dbp_baseline=dbp, randomization_stratum_sbp=sbp_stratum,
                              randomization_stratum_age=age_stratum,
                              sbp_wk12=np.where(y, 135.0, 145.0),
                              dbp_wk12=np.where(y, 85.0, 95.0)))
    for s in range(1, 12):
        frame[f'site_id_S{s:02d}'] = (site == s).astype(float)
    # Joint threshold boundary and discordant BP cases.
    frame.loc[1:4, ['sbp_wk12', 'dbp_wk12']] = [[140, 85], [135, 90], [139, 89], [145, 85]]
    original = frame.copy(deep=True)
    mask = np.arange(n) % 5 == 0
    original.loc[mask, ['sbp_wk12', 'dbp_wk12']] = np.nan
    original.loc[7, 'dbp_wk12'] = np.nan
    datasets = []
    for m in range(3):
        imp = frame.copy(deep=True)
        draws = rng.binomial(1, p[mask])
        imp.loc[mask, 'sbp_wk12'] = np.where(draws, 135.0, 145.0)
        imp.loc[mask, 'dbp_wk12'] = np.where(draws, 85.0, 95.0)
        datasets.append(imp)
    return original, datasets
