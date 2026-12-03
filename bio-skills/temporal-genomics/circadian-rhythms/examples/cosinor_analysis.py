# Reference: statsmodels 0.14+, pandas 2.2+, numpy 1.26+ (numpy 2 is fine) | Verify API if version differs
# Default cosinor path: harmonic regression with statsmodels OLS and a joint zero-amplitude F-test.
# No CosinorPy needed. CosinorPy (numpy<2.0, its own environment) is optional; see SKILL.md.
import os
import tempfile
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

np.random.seed(42)


def fit_cosinor(t, y, period=24.0, n_components=1):
    """Harmonic regression y = M + sum_k (b_k cos(2 pi k t / T) + g_k sin(2 pi k t / T)).

    Rhythmicity is the joint F-test that every cos/sin coefficient is zero. Reported
    amplitude and acrophase are those of the FUNDAMENTAL (k=1): A = sqrt(b^2 + g^2) and
    acrophase phi = atan2(-g, b) in y = M + A cos(2 pi t / T + phi) (the CosinorPy sign
    convention, usually negative), so peak hour = (-phi) * T / (2 pi) mod T.
    """
    t = np.asarray(t, dtype=float)
    cols = {}
    for k in range(1, n_components + 1):
        cols[f'cos{k}'] = np.cos(2 * np.pi * k * t / period)
        cols[f'sin{k}'] = np.sin(2 * np.pi * k * t / period)
    X = sm.add_constant(pd.DataFrame(cols), has_constant='add')
    fit = sm.OLS(np.asarray(y, dtype=float), X).fit()
    hypothesis = ', '.join(f'{c} = 0' for c in cols)          # joint zero-amplitude test
    p = float(fit.f_test(hypothesis).pvalue)
    b, g = fit.params['cos1'], fit.params['sin1']
    return {'mesor': fit.params['const'], 'amplitude': float(np.hypot(b, g)),
            'acrophase': float(np.arctan2(-g, b)), 'p': p, 'r2': fit.rsquared}


def fit_group(df, period=24.0, n_components=1):
    rows = []
    for name, d in df.groupby('test', sort=False):
        r = fit_cosinor(d['x'], d['y'], period, n_components)
        r['test'] = name
        rows.append(r)
    out = pd.DataFrame(rows)
    ok = out['p'].notna()
    out.loc[ok, 'q'] = multipletests(out.loc[ok, 'p'], method='fdr_bh')[1]   # pass fdr_bh explicitly (default is Holm-Sidak)
    return out


# --- Simulate circadian expression data ---
# 48h sampled every 4h = 13 timepoints covering 2 full 24h cycles (>=2 cycles, >=6/cycle design minima).
timepoints = np.arange(0, 48 + 1, 4)
n_genes = 200
n_rhythmic = 50

records = []
for i in range(n_genes):
    mesor = np.random.uniform(5, 12)
    if i < n_rhythmic:
        amplitude = np.random.uniform(1.0, 3.0)          # moderate circadian amplitude
        phase = np.random.uniform(0, 2 * np.pi)          # phases drawn uniformly across the cycle
        values = mesor + amplitude * np.cos(2 * np.pi * timepoints / 24 - phase)
    else:
        values = np.full(len(timepoints), mesor)
    noise = np.random.normal(0, 0.5, len(timepoints))    # SD 0.5: typical normalized log-expression noise
    for t, y in zip(timepoints, values + noise):
        records.append({'test': f'gene_{i}', 'x': t, 'y': y})

df = pd.DataFrame(records)

# --- Genome-wide cosinor with BH q-values ---
# fit_group (defined above) returns one row per feature with a BH-adjusted 'q' column. To change
# the correction SET (for example drop non-expressed features first), filter df before calling it.
results = fit_group(df, period=24, n_components=1)

# rAMP = amplitude / MESOR: comparable across genes because it normalizes out expression level.
# rAMP > 0.1 (>=10% of baseline): conventional biological-relevance floor - sweep it, do not treat as law.
results['rAMP'] = results['amplitude'] / results['mesor']
rhythmic = results[(results['q'] < 0.05) & (results['rAMP'] > 0.1)].copy()

true_pos = (rhythmic['test'].str.extract(r'(\d+)')[0].astype(int) < n_rhythmic).sum()
print(f'Rhythmic (q<0.05 & rAMP>0.1): {len(rhythmic)} / {n_genes}; true positives: {true_pos} / {n_rhythmic}')

# --- Population-mean cosinor (multi-subject) ---
# Three subjects sharing rhythm parameters. Fit one cosinor per subject, then test the mean cos/sin
# coefficients ACROSS subjects, so between-subject variance enters the test (pooling all points into
# one fit would understate it). With only 3 subjects the test has 2 degrees of freedom: use more.
subject_records = []
for subj in range(3):
    mesor = 8.0 + np.random.normal(0, 0.3)
    amplitude = 2.0 + np.random.normal(0, 0.2)
    phase = 1.0 + np.random.normal(0, 0.1)
    values = mesor + amplitude * np.cos(2 * np.pi * timepoints / 24 - phase)
    noise = np.random.normal(0, 0.4, len(timepoints))
    for t, y in zip(timepoints, values + noise):
        subject_records.append({'test': f'subject_{subj}', 'x': t, 'y': y})

subj_fits = fit_group(pd.DataFrame(subject_records), period=24, n_components=1)
beta = subj_fits['amplitude'] * np.cos(subj_fits['acrophase'])        # per-subject cos coefficient
gamma = -subj_fits['amplitude'] * np.sin(subj_fits['acrophase'])      # per-subject sin coefficient
coef = np.column_stack([beta, gamma])
mean, cov = coef.mean(axis=0), np.cov(coef.T) / len(coef)
t2 = float(mean @ np.linalg.solve(cov, mean))                         # Hotelling T^2 against zero amplitude
n, k = coef.shape
from scipy import stats
p_pop = float(stats.f.sf(t2 * (n - k) / (k * (n - 1)), k, n - k))
print('\nPopulation-mean cosinor: group amplitude', round(float(np.hypot(*mean)), 3), 'p', round(p_pop, 4))

# --- Visualization (written to a temp dir and cleaned up so no stray files remain) ---
# acrophase is phi in y = M + A*cos(2*pi*t/T + phi) = atan2(-gamma, beta) (usually negative),
# so the fitted curve uses +acrophase and peak-hour = (-acrophase)*T/(2*pi) mod T.
fig, axes = plt.subplots(1, 2, figsize=(14, 5))
row = results[results['test'] == 'gene_0'].iloc[0]
g0 = df[df['test'] == 'gene_0']
t_fine = np.linspace(0, 48, 200)
fitted = row['mesor'] + row['amplitude'] * np.cos(2 * np.pi * t_fine / 24 + row['acrophase'])
axes[0].scatter(g0['x'], g0['y'], c='steelblue', s=40, zorder=3)
axes[0].plot(t_fine, fitted, 'r-', linewidth=2)
axes[0].set(xlabel='Time (hours)', ylabel='Expression', title=f'gene_0 cosinor fit (q={row["q"]:.1e})')

peak_hours = ((-rhythmic['acrophase']) * 24 / (2 * np.pi)) % 24
axes[1].hist(peak_hours, bins=24, range=(0, 24), color='coral', edgecolor='black')
axes[1].set(xlabel='Peak time (hours)', ylabel='Number of genes', title='Phase distribution of rhythmic genes')

plt.tight_layout()
out_path = os.path.join(tempfile.mkdtemp(), 'cosinor_results.png')
plt.savefig(out_path, dpi=150, bbox_inches='tight')
plt.close(fig)
print(f'\nPlot written to {out_path}')
os.remove(out_path)
os.rmdir(os.path.dirname(out_path))
