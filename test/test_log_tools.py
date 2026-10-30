from dsp_mcp_service import log_tools


def test_recent_logs_reads_only_the_requested_tail_without_changing_file(tmp_path, monkeypatch):
    log_file = tmp_path / "dsp_service.log"
    original = "".join(f"line {index}\n" for index in range(250))
    log_file.write_text(original, encoding="utf-8")
    monkeypatch.setattr(log_tools, "LOG_DIR", tmp_path)
    monkeypatch.setattr(log_tools, "DEFAULT_LOG_FILE", log_file)

    result = log_tools.get_recent_logs(3)

    assert result == {"status": "success", "logs": ["line 247", "line 248", "line 249"],
                      "count": 3}
    assert log_file.read_text(encoding="utf-8") == original
