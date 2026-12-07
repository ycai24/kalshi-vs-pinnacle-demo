"""
Turn a sportsbook's odds into fair (no-margin) win probabilities.

A book's odds imply probabilities that add up to more than 100%. The excess is
its margin. Scaling the implied probabilities back to 100% gives the book's
fair estimate, which is what Kalshi's price is compared against.

    >>> fair_two_way(1.80, 2.10)
    (0.5385, 0.4615)
"""


def american_to_decimal(odds: int) -> float:
    """-150 -> 1.667, +130 -> 2.30"""
    return 1 + (odds / 100 if odds > 0 else 100 / -odds)


def implied(decimal_odds: float) -> float:
    return 1 / decimal_odds


def fair_two_way(odds_a: float, odds_b: float, digits: int = 4) -> tuple:
    """Fair win probabilities for both sides of a two-way market (decimal odds)."""
    a, b = implied(odds_a), implied(odds_b)
    total = a + b                       # e.g. 1.03 = a 3% margin
    return round(a / total, digits), round(b / total, digits)


def margin(odds_a: float, odds_b: float) -> float:
    return implied(odds_a) + implied(odds_b) - 1


if __name__ == '__main__':
    for a, b in ((1.80, 2.10), (1.45, 2.95), (american_to_decimal(-150), american_to_decimal(130))):
        print(f'odds {a:.2f} / {b:.2f}  margin {margin(a, b):.1%}  fair {fair_two_way(a, b)}')
