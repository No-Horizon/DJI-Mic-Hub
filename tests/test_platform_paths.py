from pathlib import Path

from dji_mic_hub.platform_paths import application_log_path


def test_windows_log_location_is_unchanged():
    result = application_log_path(
        platform_name="nt",
        environ={"LOCALAPPDATA": r"C:\Users\Test\AppData\Local"},
        home=Path("C:/Users/Test"),
    )
    assert result == Path(r"C:\Users\Test\AppData\Local/DJI Mic Hub/logs/app.log")


def test_linux_log_location_uses_xdg_state_home():
    result = application_log_path(
        platform_name="posix",
        environ={"XDG_STATE_HOME": "/tmp/test-state"},
        home=Path("/home/test"),
    )
    assert result == Path("/tmp/test-state/dji-mic-hub/logs/app.log")


def test_linux_log_location_uses_home_state_fallback():
    result = application_log_path(
        platform_name="posix", environ={}, home=Path("/home/test")
    )
    assert result == Path("/home/test/.local/state/dji-mic-hub/logs/app.log")
