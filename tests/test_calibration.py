"""TestCalibration — ECE threshold -> null/force_human (DESIGN: Tests.TestCalibration)."""
from sgl.calibration import (
    ECE_THRESHOLD,
    calibrate_confidence,
    expected_calibration_error,
)
from tests.fixtures import (
    miscalibrated_history,
    tiny_history,
    well_calibrated_history,
)


def test_well_calibrated_returns_value():
    hist = well_calibrated_history()
    assert expected_calibration_error(hist) < ECE_THRESHOLD
    result = calibrate_confidence(0.9, hist)
    assert result.value is not None
    assert result.method == "isotonic-v1"
    assert 0.0 <= result.value <= 1.0


def test_miscalibrated_returns_null_force_human():
    hist = miscalibrated_history()
    assert expected_calibration_error(hist) >= ECE_THRESHOLD
    result = calibrate_confidence(0.9, hist)
    assert result.value is None
    assert result.fallback == "force_human"


def test_insufficient_samples_returns_null():
    result = calibrate_confidence(0.9, tiny_history())
    assert result.value is None
    assert result.fallback == "force_human"


def test_calibration_is_monotonic():
    hist = well_calibrated_history()
    low = calibrate_confidence(0.2, hist).value
    high = calibrate_confidence(0.9, hist).value
    assert low is not None and high is not None
    assert high >= low      # monotonically increasing
