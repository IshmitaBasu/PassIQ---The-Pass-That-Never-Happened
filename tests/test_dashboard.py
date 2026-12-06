from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


@pytest.mark.integration
def test_decision_room_loads_real_precomputed_data():
    app = AppTest.from_file(Path(__file__).parents[1] / "app" / "Home.py")

    app.run(timeout=60)

    assert not app.exception
    assert app.title[0].value == "PassIQ Decision Room"


@pytest.mark.integration
def test_hosted_bundle_opens_flagship_and_exposes_all_downloads(monkeypatch):
    root = Path(__file__).parents[1]
    monkeypatch.setenv("PASSIQ_PROJECT_ROOT", str(root / "deployment" / "artifacts"))
    app = AppTest.from_file(root / "app" / "Home.py")
    app.query_params = {
        "event": "cc31d4b4-80a2-4914-9dc4-bc618f6efc66",
        "utility": "high_threat",
    }

    app.run(timeout=60)

    assert not app.exception
    assert app.selectbox[0].value == 3857261
    assert app.selectbox[1].value == "cc31d4b4-80a2-4914-9dc4-bc618f6efc66"
    assert any("association is spatially confident" in message.value for message in app.success)
    assert not any("association is not confident" in message.value for message in app.warning)
    assert [button.label for button in app.get("download_button")] == [
        "Download decision PNG",
        "Download decision SVG",
        "Download MP4",
        "Download GIF preview",
    ]
    assert len(app.get("video")) == 1
