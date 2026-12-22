"""Correlation utilities for the supplied DSP correlation practical."""

from collections.abc import Iterable
import math


def _samples(values: Iterable[float], name: str) -> tuple[float, ...]:
    """Convert a nonempty iterable of finite real samples to a tuple."""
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


def normalized_circular_correlation(x: Iterable[float], y: Iterable[float]) -> tuple[list[int], list[float]]:
    """Return normalized circular Rxy[k] in order k=0..N-1.

    Uses sum(x[n] * y[(n+k) % N]) / (norm(x) * norm(y)); inputs must
    have equal nonzero length and nonzero energy. Scores remain signed.
    """
    x_values = _samples(x, "x")
    y_values = _samples(y, "y")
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
    """Estimate circular lag and seconds from the maximum signed correlation.

    A positive peak index means y is delayed relative to x under this
    practical's circular-lag convention. Circular correlation is modulo N,
    so it cannot uniquely establish physical delay direction for arbitrary N.
    """
    try:
        frequency = float(sampling_frequency)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("sampling_frequency must be a positive finite number") from exc
    if not math.isfinite(frequency) or frequency <= 0:
        raise ValueError("sampling_frequency must be a positive finite number")
    indices, values = normalized_circular_correlation(x, y)
    lag = max(indices, key=values.__getitem__)
    return lag, lag / frequency


def classify_eog(
    test_signal: Iterable[float],
    class1_templates: Iterable[Iterable[float]],
    class2_templates: Iterable[Iterable[float]],
) -> tuple[int | None, dict[int, float], dict[int, list[float]]]:
    """Classify by mean per-template maximum signed circular correlation.

    Each class must provide five equal-length templates matching the test
    signal length. Return class 1 (down), class 2 (up), or None on an exact
    tie, together with class means and the five individual maxima per class.
    """
    test_values = _samples(test_signal, "test_signal")

    def score_class(templates: Iterable[Iterable[float]], name: str) -> list[float]:
        try:
            template_list = list(templates)
        except TypeError as exc:
            raise ValueError(f"{name} must contain exactly five templates") from exc
        if len(template_list) != 5:
            raise ValueError(f"{name} must contain exactly five templates")
        scores: list[float] = []
        for index, template in enumerate(template_list, start=1):
            template_values = _samples(template, f"{name} template {index}")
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
    if averages[1] == averages[2]:
        decision = None
    else:
        decision = 1 if averages[1] > averages[2] else 2
    return decision, averages, scores
