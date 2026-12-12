from enterpriseiq.database.connection import query_df

df = query_df(
    """
    SELECT invoice_id, ordered_qty, received_qty, invoiced_qty, status, explanations
    FROM gold.invoice_match_results
    WHERE status = 'Quantity discrepancy'
    LIMIT 8
    """
)
print(df.to_string())
print("--- counts ---")
print(
    query_df(
        """
        SELECT
          SUM(CASE WHEN invoiced_qty > ordered_qty THEN 1 ELSE 0 END) AS over_order,
          SUM(CASE WHEN invoiced_qty > received_qty AND received_qty > 0 THEN 1 ELSE 0 END) AS over_receipt
        FROM gold.invoice_match_results
        WHERE status = 'Quantity discrepancy'
        """
    )
)
