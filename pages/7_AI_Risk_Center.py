import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from enterpriseiq.ui.pages import page_ai_risk

page_ai_risk()
