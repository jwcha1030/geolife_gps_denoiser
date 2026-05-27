import logging

from kalman_geolife import service_logger


def test_log_info_appends_to_web_logs():
    web: list[str] = []
    service_logger.log_info("hello", web)
    assert web == ["hello"]


def test_log_info_without_web_logs_does_not_raise():
    service_logger.log_info("no capture", None)


def test_log_warning_appends_to_web_logs():
    web: list[str] = []
    service_logger.log_warning("careful", web)
    assert web == ["careful"]


def test_log_info_is_captured_by_logging(caplog):
    with caplog.at_level(logging.INFO, logger="kalman_geolife"):
        service_logger.log_info("captured-message")
    assert "captured-message" in caplog.text
