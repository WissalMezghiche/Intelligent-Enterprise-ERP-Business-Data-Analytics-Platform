from enterpriseiq.config.settings import is_hosted_runtime


def test_local_runtime_is_not_hosted(monkeypatch):
    monkeypatch.delenv("STREAMLIT_SHARING_MODE", raising=False)
    monkeypatch.setenv("STREAMLIT_RUNTIME_ENV", "")
    monkeypatch.setenv("STREAMLIT_RUNTIME_ENVIRONMENT", "")
    monkeypatch.setenv("USER", "local-user")
    monkeypatch.setattr("os.getcwd", lambda: r"C:\work\enterpriseiq")
    assert is_hosted_runtime() is False


def test_streamlit_cloud_markers_are_hosted(monkeypatch):
    monkeypatch.setenv("USER", "local-user")
    monkeypatch.setattr("os.getcwd", lambda: "/mount/src/enterpriseiq")
    assert is_hosted_runtime() is True
