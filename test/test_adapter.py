
from dsp_mcp_service.adapter import (
    get_simulated_temperature,
    get_displacement_data,
    get_recent_logs,
)


def test_temperature_success():
    result = get_simulated_temperature(True)

    assert result["status"] == "success"
    assert result["value"] is not None
    assert result["unit"] == "°C"
    assert result["simulated"] is True


def test_temperature_disconnected():
    result = get_simulated_temperature(False)

    assert result["status"] == "error"
    assert result["value"] is None
    assert result["error"] == "DSP 设备未连接"
    assert result["simulated"] is True


def test_displacement_data():
    result = get_displacement_data()

    assert result["status"] == "success"
    assert result["unit"] == "um"
    assert len(result["values"]) > 0
    assert result["simulated"] is True


def test_recent_logs():
    logs = get_recent_logs()

    assert isinstance(logs, list)
    assert len(logs) > 0
