import importlib
import os


def test_blank_env_values_fall_back_to_defaults(monkeypatch):
    monkeypatch.setenv('AUDIT_TEMP_DIR', '')
    monkeypatch.setenv('GREENVERSE_DB_PATH', '')
    monkeypatch.setenv('GPS_MATCH_THRESHOLD_METERS', '')
    monkeypatch.setenv('ENABLE_PROTOTYPE_CARBON_HEURISTIC', '')

    import services.audit_core as audit_core
    import services.config as config
    from services import store

    importlib.reload(audit_core)
    importlib.reload(config)

    assert audit_core.TEMP_DIR
    assert os.path.exists(audit_core.TEMP_DIR)
    assert config.GREENVERSE_DB_PATH
    assert config.GPS_MATCH_THRESHOLD_METERS == 500
    assert audit_core.ENABLE_PROTOTYPE_CARBON_HEURISTIC is False

    with store.database() as conn:
        assert conn.execute('SELECT 1').fetchone()[0] == 1
