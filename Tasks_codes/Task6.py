import math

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
