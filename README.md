# Kalshi × Pinnacle: price recorder (demo)

Can a prediction market price sports as well as the sharpest sportsbook?

This project records Kalshi's price and Pinnacle's odds for the same games before they start, then scores both against the results. This repo is a short demo of the idea. It runs on **synthetic data**.

![Demo dashboard](docs/demo.png)

## The idea

- **Pinnacle is the reference.** It is widely treated as the sharpest sportsbook. Removing its margin turns its odds into a fair win probability ([`fair_price.py`](fair_price.py)).
- **Kalshi is the comparison.** A Kalshi sports contract pays $1 if the team wins, so a 62¢ price means roughly a 62% chance.
- **A recorder saves both prices at fixed points before each game**: a day out, 6 hours, 1 hour, and at the close. It saves the result once the game settles.
- **Scoring.** Each price is scored with log loss and Brier score, the standard measures for probability forecasts, and by how often it was closer to the result.

```mermaid
flowchart LR
    P[Pinnacle odds] --> F[Remove margin<br/>fair %]
    K[Kalshi order book] --> M[Mid price ¢]
    F --> R[Recorder<br/>timed snapshots]
    M --> R
    R --> S[Results]
    S --> D[Scoreboard + dashboard]
```

## Run the demo

```bash
pip install -r requirements.txt
streamlit run app.py
```

`python fair_price.py` prints a few worked examples of removing the margin.

## What's here and what isn't

| In this repo | Kept private |
|---|---|
| Margin removal (`fair_price.py`) | The live recorder |
| Synthetic games and scoring (`demo_data.py`) | How markets are matched across the two venues |
| The dashboard (`app.py`) | Collected data, models and trading code |

## Author

Built by **Yameng Cai** ([@ycai24](https://github.com/ycai24)).

© 2026 Yameng Cai. All rights reserved. The code is shared to read. No license is granted to copy, modify or redistribute it.

*Not affiliated with Kalshi or Pinnacle. Not financial advice. All data shown is synthetic.*
