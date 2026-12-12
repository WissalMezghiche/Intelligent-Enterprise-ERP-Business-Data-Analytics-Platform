from enterpriseiq.semantic.kpis import KPI_REGISTRY, kpi_definition


def test_kpi_registry_contains_core_metrics():
    for kpi_id in ["total_revenue", "procurement_spend", "gross_margin", "inventory_value", "data_quality_score"]:
        meta = kpi_definition(kpi_id)
        assert meta["definition"]
        assert meta["formula"]


def test_unknown_kpi_raises():
    import pytest

    with pytest.raises(KeyError):
        kpi_definition("does_not_exist")


def test_inventory_kpi_definition_mentions_movements():
    assert "movement" in KPI_REGISTRY["inventory_value"]["definition"].lower()
