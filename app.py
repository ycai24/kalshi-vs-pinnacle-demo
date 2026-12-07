"""
Demo dashboard: Kalshi's price vs Pinnacle's fair price, scored against results.
Runs on synthetic data (demo_data.py).  streamlit run app.py
"""
import html
import math

import altair as alt
import pandas as pd
import streamlit as st

import demo_data

ET = demo_data.ET
KALSHI, PINNACLE, GOOD, BAD, NEXT = '#00a888', '#d28e05', '#0aac23', '#dc3c3d', '#338ced'
INK, INK2, GRID, AXIS, SURFACE = '#e6e9ef', '#9c9c9c', '#1f2630', '#2c3440', '#0d1117'
MONO = 'JetBrains Mono, ui-monospace, SFMono-Regular, Consolas, monospace'

CSS = """<style>
.rb{font-family:'JetBrains Mono',ui-monospace,SFMono-Regular,Consolas,monospace;color:#e6e9ef;
    font-variant-numeric:tabular-nums}
.rb-title{font-size:1.4rem;font-weight:700;letter-spacing:.05em}.rb-title span{color:#9c9c9c;font-weight:500}
.rb-lbl{font-size:.66rem;letter-spacing:.13em;text-transform:uppercase;color:#9c9c9c}
.rb-bar{display:flex;flex-wrap:wrap;gap:1px;background:#1f2630;border:1px solid #1f2630;border-radius:10px;
        overflow:hidden;margin-top:10px}
.rb-cell{background:#0d1117;padding:10px 14px;flex:1 1 150px}
.rb-big{font-size:1.4rem;font-weight:700;line-height:1.3}
.rb-sm{font-size:.72rem;color:#9c9c9c}
.rb-legend{display:flex;gap:18px;font-size:.72rem;color:#9c9c9c;margin:4px 0}
.rb-sw{display:inline-block;width:18px;border-top:2px solid;vertical-align:middle;margin-right:6px}
.rb-grid{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px;margin-top:8px}
.rb-g{border-radius:8px;padding:6px 7px;border:1px solid;min-width:0}
.rb-g.w{background:rgba(10,172,35,.13);border-color:rgba(10,172,35,.5)}
.rb-g.l{background:rgba(220,60,61,.13);border-color:rgba(220,60,61,.5)}
.rb-g .t{display:flex;justify-content:space-between;font-size:.6rem;color:#9c9c9c}
.rb-g .p{display:flex;justify-content:space-between;align-items:baseline;font-size:1.05rem;font-weight:700}
.rb-g .p span{font-size:.62rem;font-weight:500;color:#c3c7cf}
.rb-g .n{font-size:.6rem;color:#c3c7cf;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rb-up{color:#5fd27a}.rb-dn{color:#f08a8b}
</style>"""


def et(ts, fmt='%a %H:%M') -> str:
    return pd.Timestamp(ts).tz_convert(ET).strftime(fmt).upper()


def style(chart):
    return (chart.configure(background='transparent', font=MONO).configure_view(stroke=None)
            .configure_axis(domainColor=AXIS, tickColor=AXIS, gridColor=GRID, labelColor=INK2,
                            labelFont=MONO, labelFontSize=10))


def price_chart(h: pd.DataFrame, start) -> alt.Chart:
    h = h.assign(t=h['t'].dt.tz_convert(ET).dt.tz_localize(None))
    lo, hi = h['value'].min() - 3, h['value'].max() + 3
    x = alt.X('t:T', title=None, axis=alt.Axis(format='%H:%M', labelAngle=0, grid=False, tickCount=6))
    y = alt.Y('value:Q', title=None, scale=alt.Scale(domain=[lo, hi], nice=False),
              axis=alt.Axis(orient='right', tickCount=5, labelExpr="datum.label + '¢'"))
    k, p = h[h['series'] == 'Kalshi mid'], h[h['series'] == 'Pinnacle fair']
    grad = alt.Gradient(gradient='linear', x1=1, x2=1, y1=1, y2=0,
                        stops=[alt.GradientStop(color=SURFACE, offset=0), alt.GradientStop(color=KALSHI, offset=1)])
    s = pd.DataFrame({'t': [pd.Timestamp(start).tz_convert(ET).tz_localize(None)], 'txt': ['START']})
    wide = h.pivot_table(index='t', columns='series', values='value').sort_index().ffill().reset_index()
    near = alt.selection_point(nearest=True, on='pointerover', fields=['t'], empty=False)
    layers = [
        alt.Chart(k).mark_area(interpolate='step-after', opacity=0.28, color=grad).encode(x=x, y=y, y2=alt.datum(lo)),
        alt.Chart(k).mark_line(interpolate='step-after', strokeWidth=2, color=KALSHI).encode(x=x, y=y),
        alt.Chart(p).mark_line(interpolate='step-after', strokeWidth=2, strokeDash=[6, 4], color=PINNACLE)
        .encode(x=x, y=y),
        alt.Chart(p).mark_point(filled=True, size=64, color=PINNACLE, opacity=1).encode(x=x, y=y),
        alt.Chart(s).mark_rule(color='#6b7280', strokeDash=[2, 3]).encode(x='t:T'),
        alt.Chart(s).mark_text(align='right', dx=-5, dy=8, fontSize=10, color=INK2)
        .encode(x='t:T', y=alt.value(0), text='txt:N'),
        alt.Chart(wide).mark_point(opacity=0, size=500).encode(x=x).add_params(near),
        alt.Chart(wide).mark_rule(color=INK2).encode(
            x=x, tooltip=[alt.Tooltip('t:T', title='Time (ET)', format='%H:%M'),
                          alt.Tooltip('Kalshi mid:Q', format='.1f'), alt.Tooltip('Pinnacle fair:Q', format='.1f')]
        ).transform_filter(near),
    ]
    return style(alt.layer(*layers).properties(height=300))


def ring_chart(g: pd.DataFrame, days: int = 14, size: int = 360) -> alt.Chart:
    """Every game around a clock face: angle = start time (ET), outward = day, outer ring = tomorrow."""
    today = pd.Timestamp.now(tz=ET).normalize()
    loc = g['commence'].dt.tz_convert(ET)
    ang = 2 * math.pi * (loc.dt.hour + loc.dt.minute / 60) / 24
    r = 3 + (days - 1) - (today - loc.dt.normalize()).dt.days.clip(-1, days - 1)
    d = g.assign(x=r * ang.map(math.sin), y_=r * ang.map(math.cos), when=loc.dt.strftime('%a %b %d %H:%M'),
                 status=g['y'].map({1.0: 'Favourite won', 0.0: 'Upset'}).fillna('Upcoming'))
    rmax = 3 + days
    rings = pd.DataFrame([{'ring': i, 'a': a, 'x': i * math.sin(math.radians(a)), 'y_': i * math.cos(math.radians(a))}
                          for i in range(3, rmax + 1) for a in range(0, 361, 6)])
    labels = pd.DataFrame([{'txt': f'{h:02d}:00', 'x': (rmax + 2) * math.sin(2 * math.pi * h / 24),
                            'y_': (rmax + 2) * math.cos(2 * math.pi * h / 24)} for h in (0, 6, 12, 18)])
    sx = alt.X('x:Q', axis=None, scale=alt.Scale(domain=[-rmax - 3, rmax + 3]))
    sy = alt.Y('y_:Q', axis=None, scale=alt.Scale(domain=[-rmax - 3, rmax + 3]))
    order = ['Favourite won', 'Upset', 'Upcoming']
    return style(alt.layer(
        alt.Chart(rings).mark_line(color=GRID).encode(x=sx, y=sy, detail='ring:N', order='a:Q'),
        alt.Chart(labels).mark_text(color=INK2, fontSize=10).encode(x=sx, y=sy, text='txt:N'),
        alt.Chart(d).mark_point(filled=True, size=70, opacity=1).encode(
            x=sx, y=sy,
            color=alt.Color('status:N', scale=alt.Scale(domain=order, range=[GOOD, BAD, NEXT]),
                            legend=alt.Legend(orient='top', title=None, labelColor=INK2, labelFont=MONO)),
            shape=alt.Shape('status:N', scale=alt.Scale(domain=order, range=['triangle-up', 'triangle-down', 'diamond'])),
            tooltip=[alt.Tooltip('favourite:N', title='Favourite'), alt.Tooltip('when:N', title='Start (ET)'),
                     alt.Tooltip('status:N', title='Result')]),
    ).properties(width=size, height=size))


def cell(label, big, small) -> str:
    return (f'<div class="rb-cell"><div class="rb-lbl">{label}</div><div class="rb-big">{big}</div>'
            f'<div class="rb-sm">{small}</div></div>')


def results_grid(g: pd.DataFrame, n: int = 21) -> str:
    tiles = []
    for _, r in g.dropna(subset=['y']).head(n).iterrows():
        won = r['y'] == 1
        tiles.append(f'<div class="rb-g {"w" if won else "l"}"><div class="t"><span>{et(r["commence"])}</span>'
                     f'<span>{"▲" if won else "▼"}</span></div>'
                     f'<div class="p">{r["k_mid"] * 100:.0f}¢<span>P {r["fair"] * 100:.0f}</span></div>'
                     f'<div class="n">{html.escape(r["favourite"])}</div></div>')
    return CSS + '<div class="rb"><div class="rb-grid">' + ''.join(tiles) + '</div></div>'


st.set_page_config(page_title='Kalshi vs Pinnacle · demo', layout='wide')
g = demo_data.games()
s = demo_data.scores(g)

st.html(CSS + '<div class="rb"><div class="rb-title">KALSHI × PINNACLE <span>// PRICE RECORDER DEMO</span></div>'
        '<div class="rb-lbl">Synthetic data · read-only · by Yameng Cai (@ycai24)</div>'
        '<div class="rb-bar">'
        + cell('Games scored', s['games'], f"{len(g) - s['games']} upcoming")
        + cell('Kalshi closer', f"{s['kalshi_closer']:.1%}", 'to the result · coin flip = 50%')
        + cell('Favourites won', f"{s['fav_won']:.1%}", f"Pinnacle priced them {s['fav_priced']:.1%}")
        + cell('Log loss · lower is better', f"{s['kalshi_logloss']:.3f} / {s['pinnacle_logloss']:.3f}",
               'Kalshi / Pinnacle')
        + cell('Avg price gap', f"{s['gap_cents']:.1f}¢", 'Kalshi mid vs Pinnacle fair')
        + '</div></div>')

left, right = st.columns([3, 2], gap='medium')
with left, st.container(border=True):
    st.html(CSS + '<div class="rb"><div class="rb-lbl">● Price before the start (Eastern time)</div>'
            f'<div class="rb-legend"><span><span class="rb-sw" style="border-color:{KALSHI}"></span>Kalshi mid</span>'
            f'<span><span class="rb-sw" style="border-color:{PINNACLE};border-top-style:dashed"></span>'
            'Pinnacle fair (margin removed)</span></div></div>')
    done = g.dropna(subset=['y'])
    pick = st.selectbox('Game', done.index[:40], label_visibility='collapsed',
                        format_func=lambda i: f"{et(done.at[i, 'commence'], '%a %b %d %H:%M')} · "
                                              f"{done.at[i, 'away']} @ {done.at[i, 'home']} · {done.at[i, 'favourite']}")
    row = done.loc[pick]
    st.altair_chart(price_chart(demo_data.history(row, seed=int(pick)), row['commence']),
                    width='stretch', theme=None)
with right, st.container(border=True):
    st.html(CSS + '<div class="rb"><div class="rb-lbl">● Every game · around = start time · outward = day</div></div>')
    st.altair_chart(ring_chart(g), width='content', theme=None)

st.html(CSS + '<div class="rb"><div class="rb-lbl">● Latest results · favourite at the last look · '
        '<span class="rb-up">▲ won</span> · <span class="rb-dn">▼ upset</span> · big = Kalshi ¢ · P = Pinnacle</div></div>')
st.html(results_grid(g))
st.caption('All numbers on this page come from synthetic games. The live recorder, collected data and '
           'models are kept private.')
