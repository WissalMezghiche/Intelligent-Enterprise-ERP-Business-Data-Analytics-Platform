"""Reference values for synthetic RheinWorks ERP generation."""

LOCATIONS = [
    {
        "location_id": "LOC-MA",
        "location_name": "Mannheim",
        "city": "Mannheim",
        "country_code": "DE",
        "region": "Rhine-Neckar",
        "business_unit": "DACH Operations",
        "timezone": "Europe/Berlin",
    },
    {
        "location_id": "LOC-WD",
        "location_name": "Walldorf",
        "city": "Walldorf",
        "country_code": "DE",
        "region": "Rhine-Neckar",
        "business_unit": "DACH Operations",
        "timezone": "Europe/Berlin",
    },
    {
        "location_id": "LOC-ST",
        "location_name": "Stuttgart",
        "city": "Stuttgart",
        "country_code": "DE",
        "region": "Baden-Wuerttemberg",
        "business_unit": "DACH Operations",
        "timezone": "Europe/Berlin",
    },
    {
        "location_id": "LOC-KA",
        "location_name": "Karlsruhe",
        "city": "Karlsruhe",
        "country_code": "DE",
        "region": "Baden-Wuerttemberg",
        "business_unit": "DACH Operations",
        "timezone": "Europe/Berlin",
    },
    {
        "location_id": "LOC-RT",
        "location_name": "Rotterdam",
        "city": "Rotterdam",
        "country_code": "NL",
        "region": "Benelux",
        "business_unit": "Western Europe",
        "timezone": "Europe/Amsterdam",
    },
    {
        "location_id": "LOC-LY",
        "location_name": "Lyon",
        "city": "Lyon",
        "country_code": "FR",
        "region": "Auvergne-Rhone-Alpes",
        "business_unit": "Western Europe",
        "timezone": "Europe/Paris",
    },
]

DEPARTMENT_NAMES = [
    "Procurement",
    "Finance",
    "Sales",
    "Warehouse",
    "Production",
    "Quality",
    "Controlling",
    "IT",
    "Logistics",
    "Customer Service",
    "Master Data",
    "Internal Audit",
    "Plant Maintenance",
    "Supply Planning",
    "Executive Office",
]

MATERIAL_CATEGORIES = [
    ("CAT-RM", "Raw Materials", "Direct"),
    ("CAT-CP", "Components", "Direct"),
    ("CAT-FG", "Finished Goods", "Direct"),
    ("CAT-PK", "Packaging", "Indirect"),
    ("CAT-MR", "MRO Supplies", "Indirect"),
    ("CAT-CH", "Chemicals", "Direct"),
    ("CAT-EL", "Electronics", "Direct"),
    ("CAT-SF", "Safety Equipment", "Indirect"),
]

PROCUREMENT_CATEGORIES = [
    "Direct Materials",
    "Indirect Materials",
    "Capital Equipment",
    "Logistics Services",
    "Facility Services",
    "IT Services",
]

PAYMENT_TERMS = [
    ("NT30", 30),
    ("NT45", 45),
    ("NT60", 60),
    ("2/10N30", 30),
    ("NT14", 14),
]

CURRENCIES = ["EUR", "USD", "GBP"]

SUPPLIER_COUNTRIES = ["DE", "NL", "FR", "BE", "AT", "IT", "PL", "CZ", "ES", "CH"]
CUSTOMER_COUNTRIES = ["DE", "NL", "FR", "BE", "AT", "IT", "PL", "ES", "SE", "DK"]

P2P_ACTIVITIES = [
    "Purchase Requisition Created",
    "Purchase Requisition Approved",
    "Purchase Order Created",
    "Supplier Confirmed",
    "Goods Receipt Posted",
    "Supplier Invoice Received",
    "Three-Way Match Completed",
    "Invoice Approved",
    "Supplier Payment Posted",
]

O2C_ACTIVITIES = [
    "Sales Order Created",
    "Sales Order Confirmed",
    "Inventory Availability Checked",
    "Goods Shipped",
    "Customer Invoice Posted",
    "Customer Payment Received",
]

GL_ACCOUNTS = [
    ("100000", "Cash", "Asset", "BS"),
    ("110000", "Accounts Receivable", "Asset", "BS"),
    ("120000", "Inventory", "Asset", "BS"),
    ("200000", "Accounts Payable", "Liability", "BS"),
    ("300000", "Share Capital", "Equity", "BS"),
    ("400000", "Revenue", "Revenue", "PL"),
    ("500000", "Cost of Goods Sold", "Expense", "PL"),
    ("600000", "Operating Expense", "Expense", "PL"),
    ("610000", "Procurement Expense", "Expense", "PL"),
    ("620000", "Logistics Expense", "Expense", "PL"),
]
