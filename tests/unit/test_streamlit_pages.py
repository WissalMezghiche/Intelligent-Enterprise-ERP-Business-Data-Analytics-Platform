import pytest

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest


@pytest.mark.ui
@pytest.mark.parametrize(
    "path",
    [
        "app.py",
        "pages/1_Procurement.py",
        "pages/2_Suppliers.py",
        "pages/3_Finance.py",
        "pages/4_Sales.py",
        "pages/5_Inventory.py",
        "pages/6_Process_Mining.py",
        "pages/7_AI_Risk_Center.py",
        "pages/8_Data_Governance.py",
        "pages/9_Business_Assistant.py",
        "pages/10_System_Information.py",
    ],
)
def test_streamlit_page_loads(prepared_platform, path):
    app = AppTest.from_file(path, default_timeout=60)
    app.run()
    assert not app.exception
