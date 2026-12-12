def gross_margin(revenue: float, gross_profit: float) -> float:
    return 0.0 if revenue == 0 else gross_profit / revenue


def supplier_score(otd: float, fill: float, reliability: float, incidents: int) -> float:
    return 0.40 * otd + 0.25 * fill + 0.20 * reliability + 0.15 * (1 - min(incidents / 10.0, 1))


def test_gross_margin():
    assert gross_margin(200, 50) == 0.25
    assert gross_margin(0, 10) == 0.0


def test_supplier_score_bounds():
    score = supplier_score(0.9, 0.95, 0.88, 1)
    assert 0 <= score <= 1


def test_currency_conversion():
    amount_usd = 100
    usd_to_eur = 0.92
    assert round(amount_usd * usd_to_eur, 2) == 92.0
