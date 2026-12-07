"""
Synthetic games for the demo. Nothing here is real market data.

Each game has a hidden true win chance. The "Pinnacle" and "Kalshi" prices are
that chance plus noise, and the result is drawn from the true chance, so the
scoring on the dashboard behaves the way it does on real data.
"""
import numpy as np
import pandas as pd

ET = 'America/New_York'
CITIES = ['Harbor', 'Summit', 'Riverside', 'Granite', 'Lakeside', 'Prairie', 'Coastal', 'Canyon', 'Metro',
          'Valley', 'Ironside', 'Bayview', 'Northgate', 'Redwood', 'Sunport', 'Pinecrest', 'Westfield',
          'Eastbrook', 'Highland', 'Stonebridge']
MASCOTS = ['Hawks', 'Bears', 'Foxes', 'Rams', 'Owls', 'Wolves', 'Sharks', 'Eagles', 'Comets', 'Stags', 'Bulls',
           'Herons', 'Lynx', 'Elks', 'Rays', 'Badgers', 'Falcons', 'Otters', 'Bison', 'Ravens']
TEAMS = [f'{c} {m}' for c, m in zip(CITIES, MASCOTS)] + [f'{c} {m}' for c, m in zip(CITIES, MASCOTS[7:] + MASCOTS[:7])]
SPORTS = ['Basketball', 'Football', 'Hockey']
START_HOURS = [12, 13, 16.08, 19, 19.5, 20, 21, 22]          # Eastern time


def games(n: int = 180, days: int = 14, upcoming: int = 8, seed: int = 7, now=None) -> pd.DataFrame:
    """One row per game: the favourite, its fair price, Kalshi mid and the result."""
    rng = np.random.default_rng(seed)
    now = (now or pd.Timestamp.now(tz=ET)).tz_convert(ET)
    rows, used = [], {}                                                  # day -> teams already playing
    for i in range(n + upcoming):
        day = int(rng.integers(0, days)) if i < n else -1                  # -1 = tomorrow
        start = now.normalize() - pd.Timedelta(days=day) + pd.Timedelta(hours=float(rng.choice(START_HOURS)))
        if i < n and start > now - pd.Timedelta(hours=3):                 # finished games start in the past
            start -= pd.Timedelta(days=1)
        busy = used.setdefault(start.date(), set())
        free = [t for t in TEAMS if t not in busy]
        home, away = rng.choice(free if len(free) >= 2 else TEAMS, 2, replace=False)
        busy |= {home, away}
        p_home = rng.uniform(0.22, 0.85)
        fav, p = (home, p_home) if p_home >= 0.5 else (away, 1 - p_home)
        market = p + rng.normal(0, 0.03)                              # error both prices share
        fair = float(np.clip(market + rng.normal(0, 0.008), 0.5, 0.97))
        k_mid = float(np.clip(np.round((market + rng.normal(0, 0.01)) * 200) / 200, 0.03, 0.97))
        y = float(rng.random() < p) if i < n else np.nan
        rows.append({'game': f'g{i:03d}', 'sport': rng.choice(SPORTS), 'home': home, 'away': away,
                     'commence': start.tz_convert('UTC'), 'favourite': fav,
                     'fair': round(fair, 4), 'k_mid': k_mid, 'y': y})
    g = pd.DataFrame(rows).sort_values('commence', ascending=False, ignore_index=True)
    dk, dp = (g['k_mid'] - g['y']).abs(), (g['fair'] - g['y']).abs()
    g['closer'] = np.select([g['y'].isna(), dk < dp, dp < dk], [None, 'kalshi', 'pinnacle'], 'tie')
    return g


def history(row: pd.Series, seed: int = 0) -> pd.DataFrame:
    """Price path for one game: Kalshi mid every 15 min for a day, Pinnacle at four checkpoints."""
    rng = np.random.default_rng(seed)
    start = row['commence']
    t = pd.date_range(start - pd.Timedelta(hours=24), start - pd.Timedelta(minutes=5), freq='15min')
    left = np.linspace(1, 0, len(t))                                  # 1 a day out -> 0 at the start
    drift = rng.normal(0, 0.004, len(t)).cumsum() * left              # wanders early, settles late
    k = np.clip(np.round((row['k_mid'] + drift) * 200) / 200, 0.02, 0.98)
    out = [pd.DataFrame({'t': t, 'series': 'Kalshi mid', 'value': k * 100})]
    cps = [24 * 60, 6 * 60, 60, 15]                                     # minutes before the start
    fair = [row['fair'] + rng.normal(0, 0.015) * m / (24 * 60) for m in cps]
    out.append(pd.DataFrame({'t': [start - pd.Timedelta(minutes=m) for m in cps],
                             'series': 'Pinnacle fair', 'value': np.array(fair) * 100}))
    return pd.concat(out, ignore_index=True)


def scores(g: pd.DataFrame) -> dict:
    """Log loss and Brier score for each price, plus how often each was closer to the result."""
    s = g.dropna(subset=['y'])
    out = {'games': len(s), 'fav_won': s['y'].mean(), 'fav_priced': s['fair'].mean(),
           'kalshi_closer': (s['closer'] == 'kalshi').sum() / max((s['closer'] != 'tie').sum(), 1),
           'gap_cents': (s['k_mid'] - s['fair']).abs().mean() * 100}
    for name, col in (('kalshi', 'k_mid'), ('pinnacle', 'fair')):
        p = s[col].clip(1e-6, 1 - 1e-6)
        out[f'{name}_logloss'] = float(-(s['y'] * np.log(p) + (1 - s['y']) * np.log(1 - p)).mean())
        out[f'{name}_brier'] = float(((p - s['y']) ** 2).mean())
    return out
