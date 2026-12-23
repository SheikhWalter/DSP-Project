import math
from collections.abc import Iterable

def ideal_response(fil_type, fc, n):
    # At n = 0, S(f) takes its limit, 2f
    S = lambda fc: 2*fc if n == 0 else math.sin(2*math.pi*fc*n) / (math.pi*n)
    delta = 1 if n == 0 else 0

    if fil_type == "Low pass":
        return S(fc[0])
    if fil_type == "High pass":
        return delta - S(fc[0])
    if fil_type == "Band pass":
        return S(fc[1]) - S(fc[0])
    return delta - (S(fc[1]) - S(fc[0]))  # Only band stop is left bruh

def make_FIR(fil_type, fs, fc, attenuation, tb):
    # Selecting suitable window
    if attenuation <= 21:           # Rectangular
        tw, window = 0.9, lambda n, N: 1.0  

    elif attenuation <= 44:         # Hanning
        tw, window = 3.1, lambda n, N: 0.5 + 0.5 * math.cos(2*math.pi*n/N)

    elif attenuation <= 53:         # Hamming
        tw, window = 3.3, lambda n, N: 0.54 + 0.46 * math.cos(2*math.pi*n/N)

    elif attenuation <= 74:         # Blackman
        tw, window = 5.5, lambda n, N: 0.42 + 0.5 * math.cos(2*math.pi*n/(N-1)) + 0.08 * math.cos(4*math.pi*n/(N-1))

    # Calculation of N
    N = math.ceil(round(tw * fs / tb, 5))  # round handles floating point precision errors if happened
    N = N if N % 2 == 1 else N + 1

    # Shifting Fc by half the transision band to center the slope
    half = tb / 2
    shifts = {"Low pass": [+half], 
              "High pass": [-half],
              "Band pass": [-half, +half], 
              "Band stop": [+half, -half]}
    fc = [(f + s) / fs for f, s in zip(fc, shifts[fil_type])]   # Normalizing frequencies by the fs

    # Filter is symmetric, so calculate only one half and put same value in the opposite index
    M = (N - 1) // 2

    # Multiply ideal response by window
    h_p = [ideal_response(fil_type, fc, n) * window(n, N) for n in range(M + 1)]
    h = h_p[:0:-1] + h_p    # Add the inverse of the list to the beginning (without the zero index)

    # Send back the filter as a signal
    return {n: x for n, x in zip(range(-M, M + 1), h)}


def _correlation_samples(values: Iterable[float], name: str) -> tuple[float, ...]:
    if isinstance(values, (str, bytes)):
        raise TypeError(f"{name} must be an iterable of numeric samples")
    try:
        result = tuple(float(value) for value in values)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must contain only finite numeric samples") from exc
    if not result:
        raise ValueError(f"{name} must not be empty")
    if not all(math.isfinite(value) for value in result):
        raise ValueError(f"{name} must contain only finite numeric samples")
    return result


def normalized_circular_correlation(
    x: Iterable[float], y: Iterable[float]
) -> tuple[list[int], list[float]]:

    # sum(x[n] * y[(n+k) % N]) / (norm(x) * norm(y))
    x_values = _correlation_samples(x, "x")
    y_values = _correlation_samples(y, "y")
    if len(x_values) != len(y_values):
        raise ValueError("x and y must have equal lengths for circular correlation")
    norm_x = math.sqrt(math.fsum(value * value for value in x_values))
    norm_y = math.sqrt(math.fsum(value * value for value in y_values))
    if norm_x == 0 or norm_y == 0:
        raise ValueError("x and y must each have nonzero energy")
    denominator = norm_x * norm_y
    size = len(x_values)
    indices = list(range(size))
    values = [
        math.fsum(x_values[n] * y_values[(n + lag) % size] for n in range(size)) / denominator
        for lag in indices
    ]
    return indices, values


def estimate_time_delay(
    x: Iterable[float], y: Iterable[float], sampling_frequency: float
) -> tuple[int, float]:
    try:
        frequency = float(sampling_frequency)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("sampling_frequency must be a positive finite number") from exc
    if not math.isfinite(frequency) or frequency <= 0:
        raise ValueError("sampling_frequency must be a positive finite number")
    indices, values = normalized_circular_correlation(x, y)
    lag = max(indices, key=values.__getitem__)
    return lag, lag / frequency


def classify_corr(
    test_signal: Iterable[float],
    class1_templates: Iterable[Iterable[float]],
    class2_templates: Iterable[Iterable[float]],
) -> tuple[int | None, dict[int, float], dict[int, list[float]]]:
    test_values = _correlation_samples(test_signal, "test_signal")

    def score_class(templates: Iterable[Iterable[float]], name: str) -> list[float]:
        try:
            template_list = list(templates)
        except TypeError as exc:
            raise ValueError(f"{name} must contain exactly five templates") from exc
        if len(template_list) != 5:
            raise ValueError(f"{name} must contain exactly five templates")
        scores = []
        for index, template in enumerate(template_list, start=1):
            template_values = _correlation_samples(template, f"{name} template {index}")
            if len(template_values) != len(test_values):
                raise ValueError(f"{name} template {index} must match test_signal length")
            _, correlation = normalized_circular_correlation(test_values, template_values)
            scores.append(max(correlation))
        return scores

    scores = {
        1: score_class(class1_templates, "class1_templates"),
        2: score_class(class2_templates, "class2_templates"),
    }
    averages = {class_id: math.fsum(class_scores) / 5 for class_id, class_scores in scores.items()}
    decision = None if averages[1] == averages[2] else (1 if averages[1] > averages[2] else 2)
    return decision, averages, scores
