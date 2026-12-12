import pytest

pytest.importorskip("streamlit")


@pytest.mark.ui
def test_streamlit_pages_import():
    from enterpriseiq.ui import pages

    for name in [
        "page_executive",
        "page_procurement",
        "page_suppliers",
        "page_finance",
        "page_sales",
        "page_inventory",
        "page_process_mining",
        "page_ai_risk",
        "page_governance",
        "page_assistant",
        "page_system",
    ]:
        assert hasattr(pages, name)
