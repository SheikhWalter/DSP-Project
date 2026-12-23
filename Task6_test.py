from pathlib import Path
import importlib.util
import re
import sys
import unittest

from Tasks_codes import *

PROJECT_ROOT = Path(__file__).resolve().parent
FIR_ROOT = PROJECT_ROOT / "FIR test cases"
TASKS = PROJECT_ROOT / "Correlation Task Files"
sys.path.insert(0, str(PROJECT_ROOT))

from Tasks_codes.Task6 import (
    classify_corr,
    estimate_time_delay,
    normalized_circular_correlation,
)

PASS_COLOR = "\x1b[38;2;20;250;20m"
FAIL_COLOR = "\x1b[38;2;250;20;20m"
RESET_COLOR = "\x1b[0m"

def read_signal_from_file(file_path):
    signal_dict = {}
    with open(file_path, "r") as file:
        input_lines = [l.strip() for l in file.read().splitlines()]
    for line in input_lines[3:]:
        if not line:
            continue
        n, x = line.split()[:2]
        signal_dict[int(n)] = float(x)
    return signal_dict


def read_specs(path):
    d = dict(line.replace(" ", "").split("=")
             for line in path.read_text().splitlines() if "=" in line)
    raw_type = d["FilterType"].lower().replace("_", " ").replace("-", " ")
    normalized_type = " ".join(raw_type.split())
    normalized_type = {
        "lowpass": "low pass",
        "highpass": "high pass",
        "bandpass": "band pass",
        "bandstop": "band stop",
    }.get(normalized_type, normalized_type)
    ftype = {
        "low pass": "Low pass",
        "high pass": "High pass",
        "band pass": "Band pass",
        "band stop": "Band stop",
    }[normalized_type]
    cutoffs = [float(d[k]) for k in ("FC", "F1", "F2") if k in d]
    return (ftype, float(d["FS"]), cutoffs,
            float(d["StopBandAttenuation"]), float(d["TransitionBand"]))


def check(name, actual, expected, tolerance):
    if sorted(actual) != sorted(expected):
        print(f"FAIL  {name}: got {len(actual)} samples, expected {len(expected)} "
              "(or the indices differ)")
        return False
    worst = max(expected, key=lambda n: abs(actual[n] - expected[n]))
    error = abs(actual[worst] - expected[worst])
    ok = error <= tolerance
    print(f"{f'{PASS_COLOR}PASS{RESET_COLOR}' if ok else f'{FAIL_COLOR}FAIL{RESET_COLOR}'}  {name}: max error {error:.2e} at n = {worst}")
    return ok


results = []
for i in range(1, 9):
    folder = FIR_ROOT / f"Testcase {i}"
    h = t6.make_FIR(*read_specs(folder / "Filter Specifications.txt"))

    skip = {"Filter Specifications.txt", "readme.txt", "ecg400.txt"}
    expected_file = next(p for p in folder.glob("*.txt") if p.name not in skip)
    expected = read_signal_from_file(expected_file)

    signal_file = folder / "ecg400.txt"
    if not signal_file.exists():          # coefficient test
        results.append(check(f"Testcase {i} coefficients", h, expected, 1e-5))
    else:                                 # filtering test
        x = read_signal_from_file(signal_file)
        results.append(check(f"Testcase {i} filtered",
                                t4.convolve_signals(x, h), expected, 0.01))

print(f"\n{sum(results)}/{len(results)} checks passed")


def require_task_file(relative_path: str) -> Path:
    path = TASKS / relative_path
    if not path.is_file():
        raise FileNotFoundError(
            f"Correlation reference file is missing: {path}. "
            f"Place the supplied correlation test data under {TASKS}."
        )
    return path


def parse_number(text: str) -> float:
    """Parse a decimal or simple fraction from supplied reference text."""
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


class CorrelationPracticalTests(unittest.TestCase):
    def test_point1_comparator_and_expected_values(self) -> None:
        x = read_indexed_signal(require_task_file("Point1 Correlation/Corr_input signal1.txt"))
        y = read_indexed_signal(require_task_file("Point1 Correlation/Corr_input signal2.txt"))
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
        x = read_indexed_signal(require_task_file("Point2 Time analysis/TD_input signal1.txt"))
        y = read_indexed_signal(require_task_file("Point2 Time analysis/TD_input signal2.txt"))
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

