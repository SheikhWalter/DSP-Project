from pathlib import Path
from Tasks_codes import *

ROOT = Path(__file__).parent / "FIR test cases"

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
    ftype = d["FilterType"].lower()          # lowpass, highpass, bandpass, bandstop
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
    folder = ROOT / f"Testcase {i}"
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

