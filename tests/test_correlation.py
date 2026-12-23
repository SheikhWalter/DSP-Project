"""Tests for the supplied correlation practical data and input validation."""

from pathlib import Path
import importlib.util
import re
import unittest
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from Tasks_codes.Task6 import (
    classify_corr,
    estimate_time_delay,
    normalized_circular_correlation,
)


ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "Correlation Task Files"


def require_task_file(relative_path: str) -> Path:
    path = TASKS / relative_path
    if not path.is_file():
        raise FileNotFoundError(
            f"Correlation reference file is missing: {path}. "
            f"Place the supplied correlation test data under {TASKS}."
        )
    return path


def parse_number(text: str) -> float:
    """Parse a decimal or simple fraction from the supplied reference text."""
    parts = text.strip().split("/")
    if len(parts) == 1:
        return float(parts[0])
    if len(parts) == 2:
        return float(parts[0]) / float(parts[1])
    raise ValueError(f"Invalid numeric reference value: {text!r}")


def read_time_delay_reference(path: Path) -> tuple[float, float, int | None]:
    text = path.read_text(encoding="utf-8")
    fs_match = re.search(r"\bFs\s*=\s*([\d.eE+-]+)", text, re.IGNORECASE)
    delay_match = re.search(
        r"ex(?:c)?pected\s+output\s*=\s*([\d.eE+/-]+)", text, re.IGNORECASE
    )
    if not fs_match or not delay_match:
        raise ValueError(f"Could not parse sampling frequency and expected delay from {path}")
    lag_match = re.search(r"(?:expected\s+)?lag\s*=\s*([+-]?\d+)", text, re.IGNORECASE)
    return parse_number(fs_match.group(1)), parse_number(delay_match.group(1)), (
        int(lag_match.group(1)) if lag_match else None
    )


def read_numbers(path: Path) -> list[float]:
    return [float(line.strip()) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def read_indexed_signal(path: Path) -> list[float]:
    rows = [line.split() for line in path.read_text(encoding="utf-8").splitlines()[3:] if line.strip()]
    return [float(row[1]) for row in rows]


def read_point1_signal(path: Path) -> list[float]:
    return read_indexed_signal(path)


class CorrelationPracticalTests(unittest.TestCase):
    def test_point1_comparator_and_expected_values(self) -> None:
        x = read_point1_signal(require_task_file("Point1 Correlation/Corr_input signal1.txt"))
        y = read_point1_signal(require_task_file("Point1 Correlation/Corr_input signal2.txt"))
        indices, actual = normalized_circular_correlation(x, y)
        output_file = require_task_file("Point1 Correlation/CorrOutput.txt")
        rows = [line.split() for line in output_file.read_text().splitlines()[3:] if line.strip()]
        expected_indices = [int(row[0]) for row in rows]
        expected = [float(row[1]) for row in rows]
        self.assertEqual(len(indices), len(expected_indices))
        self.assertEqual(len(actual), len(expected))
        self.assertEqual(indices, expected_indices)
        for got, want in zip(actual, expected):
            self.assertAlmostEqual(got, want, delta=0.01)

        comparator_file = require_task_file("Point1 Correlation/CompareSignal.py")
        spec = importlib.util.spec_from_file_location("point1_comparator", comparator_file)
        comparator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(comparator)
        comparator.Compare_Signals(str(output_file), indices, actual)

    def test_point2_signed_circular_lag(self) -> None:
        folder = TASKS / "Point2 Time analysis"
        x = read_point1_signal(require_task_file("Point2 Time analysis/TD_input signal1.txt"))
        y = read_point1_signal(require_task_file("Point2 Time analysis/TD_input signal2.txt"))
        fs, expected_delay, expected_lag = read_time_delay_reference(
            require_task_file("Point2 Time analysis/Fs and expected output.txt")
        )
        lag, delay = estimate_time_delay(x, y, fs)
        self.assertAlmostEqual(delay, expected_delay, delta=1e-9)
        if expected_lag is not None:
            self.assertEqual(lag, expected_lag)

    def test_point3_both_supplied_test_signals(self) -> None:
        class1 = [read_numbers(require_task_file(f"point3 Files/Class 1/down{i}.txt")) for i in range(1, 6)]
        class2 = [read_numbers(require_task_file(f"point3 Files/Class 2/up{i}.txt")) for i in range(1, 6)]
        for name in ("Test1.txt", "Test2.txt"):
            result = classify_corr(
                read_numbers(require_task_file(f"point3 Files/Test Signals/{name}")), class1, class2
            )
            print(f"{name}: decision={result[0]}, averages={result[1]}, scores={result[2]}")
            average1, average2 = result[1][1], result[1][2]
            expected_decision = 1 if average1 > average2 else 2 if average2 > average1 else None
            self.assertEqual(result[0], expected_decision)

    def test_validation(self) -> None:
        with self.assertRaisesRegex(ValueError, "must not be empty"):
            normalized_circular_correlation([], [])
        with self.assertRaisesRegex(ValueError, "equal lengths"):
            normalized_circular_correlation([1, 2], [1])
        with self.assertRaisesRegex(ValueError, "nonzero energy"):
            normalized_circular_correlation([0, 0], [1, 2])
        with self.assertRaisesRegex(ValueError, "positive finite"):
            estimate_time_delay([1], [1], 0)
        with self.assertRaisesRegex(ValueError, "exactly five"):
            classify_corr([1], [], [[1]] * 5)

    def test_classify_corr_exact_tie_returns_none(self) -> None:
        templates = [[1, 2, 3]] * 5
        decision, averages, _ = classify_corr([1, 2, 3], templates, templates)
        self.assertIsNone(decision)
        self.assertEqual(averages[1], averages[2])


if __name__ == "__main__":
    unittest.main()
