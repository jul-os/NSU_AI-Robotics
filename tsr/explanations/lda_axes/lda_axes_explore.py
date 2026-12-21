"""Exploratory plots for LDA discriminant axes (separate from the lab notebook).

Loads the same NYC taxi sample, fits LDA with all available components,
and renders:
  1. scatterplots for all pairs of discriminant axes;
  2. LDA-predicted regions for every axis pair.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.preprocessing import StandardScaler

BASE = Path('/run/media/julia/data/code/NSU_AI-Robotics/tsr')
CSV_DIR = BASE / 'data' / 'nyc_yellow_taxi' / 'csv'

FEATURES = [
    'vendor_id', 'passenger_count', 'trip_distance', 'pickup_longitude',
    'pickup_latitude', 'dropoff_longitude', 'dropoff_latitude', 'rate_code',
    'fare_amount', 'total_amount', 'trip_duration_min', 'pickup_hour',
    'pickup_weekday',
]
CLASS_COL = 'payment_type'
CLASS_NAMES = {1: 'Credit card', 2: 'Cash', 3: 'No charge', 4: 'Dispute'}
SAMPLE_PER_FILE = 25_000
CHUNK_SIZE = 100_000
SAMPLE_PER_CLASS = 300
RANDOM_STATE = 42


def load_sample():
    rng = np.random.default_rng(RANDOM_STATE)
    frames = []
    for path in sorted(CSV_DIR.glob('*.csv')):
        candidates = []
        for chunk in pd.read_csv(path, chunksize=CHUNK_SIZE, low_memory=False):
            chunk.columns = [c.strip().lower() for c in chunk.columns]
            chunk = chunk.rename(columns={
                'vendorid': 'vendor_id', 'ratecodeid': 'rate_code',
                'tpep_pickup_datetime': 'pickup_datetime',
                'tpep_dropoff_datetime': 'dropoff_datetime',
            })
            candidates.append(chunk.sample(
                min(5_000, len(chunk)), random_state=int(rng.integers(2**32))
            ))
        candidates = pd.concat(candidates, ignore_index=True)
        frames.append(candidates.sample(
            min(SAMPLE_PER_FILE, len(candidates)),
            random_state=int(rng.integers(2**32)),
        ))
    raw = pd.concat(frames, ignore_index=True)
    raw.columns = [c.strip().lower() for c in raw.columns]
    raw['pickup_datetime'] = pd.to_datetime(raw['pickup_datetime'], errors='coerce')
    raw['dropoff_datetime'] = pd.to_datetime(raw['dropoff_datetime'], errors='coerce')
    raw['trip_duration_min'] = (
        raw['dropoff_datetime'] - raw['pickup_datetime']
    ).dt.total_seconds() / 60
    raw['pickup_hour'] = raw['pickup_datetime'].dt.hour
    raw['pickup_weekday'] = raw['pickup_datetime'].dt.dayofweek
    for col in FEATURES + [CLASS_COL]:
        raw[col] = pd.to_numeric(raw[col], errors='coerce')

    df = raw.dropna(subset=[CLASS_COL, 'trip_distance', 'trip_duration_min']).copy()
    df = df[(df['trip_distance'] >= 0) & (df['trip_duration_min'] > 0)
            & (df['trip_duration_min'] <= 240)]
    df = df[df['pickup_longitude'].between(-75, -73)
            & df['dropoff_longitude'].between(-75, -73)
            & df['pickup_latitude'].between(40, 42)
            & df['dropoff_latitude'].between(40, 42)]
    return df.reset_index(drop=True)


def stratified_sample(df):
    parts = []
    for cls in sorted(df[CLASS_COL].unique()):
        block = df.loc[df[CLASS_COL] == cls]
        parts.append(block.sample(n=min(SAMPLE_PER_CLASS, len(block)),
                                  random_state=RANDOM_STATE))
    out = pd.concat(parts, ignore_index=True)
    return out


def plot_pairs(Z, y, n_components):
    """All pairwise scatterplots of the discriminant axes."""
    pairs = [(i, j) for i in range(n_components) for j in range(i + 1, n_components)]
    ncols = 3
    nrows = int(np.ceil(len(pairs) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(18, 5.2 * nrows), squeeze=False)
    cmap = plt.get_cmap('tab10')
    for ax, (i, j) in zip(axes.ravel(), pairs):
        for cls in sorted(np.unique(y)):
            mask = y == cls
            ax.scatter(Z[mask, i], Z[mask, j], s=14, alpha=0.55,
                       color=cmap(cls), edgecolors='none', label=str(cls))
        ax.set_xlabel(f'LD{i + 1}')
        ax.set_ylabel(f'LD{j + 1}')
        ax.set_title(f'LD{i + 1} vs LD{j + 1}')
        ax.grid(alpha=0.2)
    for extra in axes.ravel()[len(pairs):]:
        extra.set_visible(False)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, [f'{l} — {CLASS_NAMES[int(l)]}' for l in labels],
               title='Класс', loc='upper center', ncol=4,
               bbox_to_anchor=(0.5, 0.985), fontsize=9, frameon=True)
    fig.suptitle('LDA: попарные проекции дискриминантных осей',
                 fontsize=15, y=1.01)
    fig.tight_layout(rect=(0, 0, 1, 0.955))
    out = '/tmp/opencode/lda_pairwise.png'
    fig.savefig(out, dpi=110, bbox_inches='tight')
    plt.close(fig)
    return out


def plot_decision_regions(Z, y, n_components):
    """Decision regions of the fitted LDA for every pair of axes."""
    lda = LinearDiscriminantAnalysis()
    lda.fit(Z[:, :n_components], y)
    pairs = [(i, j) for i in range(n_components) for j in range(i + 1, n_components)]
    ncols = 3
    nrows = int(np.ceil(len(pairs) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(18, 5.2 * nrows), squeeze=False)
    cmap = plt.get_cmap('tab10')
    for ax, (i, j) in zip(axes.ravel(), pairs):
        x_min, x_max = Z[:, i].min() - 1, Z[:, i].max() + 1
        y_min, y_max = Z[:, j].min() - 1, Z[:, j].max() + 1
        xx, yy = np.meshgrid(np.linspace(x_min, x_max, 180),
                             np.linspace(y_min, y_max, 180))
        probe = np.zeros((xx.ravel().shape[0], n_components))
        probe[:, i] = xx.ravel()
        probe[:, j] = yy.ravel()
        pred = lda.predict(probe).reshape(xx.shape)
        ax.contourf(xx, yy, pred, levels=np.arange(-0.5, len(np.unique(y)), 1),
                    colors=[cmap(int(c)) for c in sorted(np.unique(y))], alpha=0.28)
        for cls in sorted(np.unique(y)):
            mask = y == cls
            ax.scatter(Z[mask, i], Z[mask, j], s=14, alpha=0.7,
                       color=cmap(int(cls)), edgecolors='none', label=str(cls))
        ax.set_xlabel(f'LD{i + 1}')
        ax.set_ylabel(f'LD{j + 1}')
        ax.set_title(f'Разделяющие области: LD{i + 1} vs LD{j + 1}')
        ax.grid(alpha=0.2)
    for extra in axes.ravel()[len(pairs):]:
        extra.set_visible(False)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, [f'{l} — {CLASS_NAMES[int(l)]}' for l in labels],
               title='Класс', loc='upper center', ncol=4,
               bbox_to_anchor=(0.5, 0.985), fontsize=9, frameon=True)
    fig.suptitle('LDA: области, в которых классификатор выбирает каждый класс',
                 fontsize=15, y=1.01)
    fig.tight_layout(rect=(0, 0, 1, 0.955))
    out = '/tmp/opencode/lda_regions.png'
    fig.savefig(out, dpi=110, bbox_inches='tight')
    plt.close(fig)
    return out


def main():
    df = load_sample()
    sub = stratified_sample(df)
    X = sub[FEATURES].to_numpy(dtype=float)
    y = sub[CLASS_COL].to_numpy(dtype=int)
    X_scaled = StandardScaler().fit_transform(X)

    n_classes = len(np.unique(y))
    max_components = min(len(FEATURES), n_classes - 1)
    print(f'objects={len(sub)} classes={n_classes} '
          f'n_features={len(FEATURES)} max_ld_components={max_components}')

    lda_full = LinearDiscriminantAnalysis(n_components=max_components)
    Z = lda_full.fit_transform(X_scaled, y)
    print('explained_variance_ratio:', np.round(lda_full.explained_variance_ratio_, 4))
    print('scalings shape:', np.asarray(lda_full.scalings_).shape)
    print('prediction accuracy on the SAME sample:',
          round(float(np.mean(lda_full.predict(X_scaled) == y)), 4))

    print('pairwise plot ->', plot_pairs(Z, y, max_components))
    print('regions plot ->', plot_decision_regions(Z, y, max_components))


if __name__ == '__main__':
    main()
