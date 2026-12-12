import pandas as pd

from enterpriseiq.quality.engine import compute_quality_score


def test_quality_score_perfect():
    df = pd.DataFrame(
        [
            {"dimension": "completeness", "records_evaluated": 10, "failed_records": 0},
            {"dimension": "uniqueness", "records_evaluated": 10, "failed_records": 0},
            {"dimension": "validity", "records_evaluated": 10, "failed_records": 0},
            {"dimension": "consistency", "records_evaluated": 10, "failed_records": 0},
            {"dimension": "referential_integrity", "records_evaluated": 10, "failed_records": 0},
            {"dimension": "timeliness", "records_evaluated": 10, "failed_records": 0},
        ]
    )
    assert compute_quality_score(df) == 1.0


def test_quality_score_with_failures():
    df = pd.DataFrame(
        [
            {"dimension": "completeness", "records_evaluated": 10, "failed_records": 5},
            {"dimension": "uniqueness", "records_evaluated": 10, "failed_records": 0},
            {"dimension": "validity", "records_evaluated": 10, "failed_records": 0},
            {"dimension": "consistency", "records_evaluated": 10, "failed_records": 0},
            {"dimension": "referential_integrity", "records_evaluated": 10, "failed_records": 0},
            {"dimension": "timeliness", "records_evaluated": 10, "failed_records": 0},
        ]
    )
    score = compute_quality_score(df)
    assert 0.8 < score < 1.0
