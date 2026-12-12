import pytest

from enterpriseiq.database.connection import query_df


@pytest.mark.integration
def test_po_items_have_materials(prepared_platform):
    missing = query_df(
        """
        SELECT COUNT(*) AS n
        FROM silver.purchase_order_items poi
        LEFT JOIN silver.materials m ON poi.material_id = m.material_id
        WHERE m.material_id IS NULL
        """
    )
    assert int(missing.iloc[0]["n"]) == 0


@pytest.mark.integration
def test_primary_keys_unique(prepared_platform):
    dup = query_df(
        """
        SELECT purchase_order_id
        FROM silver.purchase_orders
        GROUP BY purchase_order_id
        HAVING COUNT(*) > 1
        """
    )
    assert dup.empty
