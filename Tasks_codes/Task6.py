import cmath    # A library for complex numbers

def dft(signal):
    N = len(signal)
    
    amplitudes, phases = [], []
    for k in range(N):
        ft = sum(signal[n] * cmath.e ** (-2j * cmath.pi * k * n / N) for n in signal.keys())
        amplitudes.append(abs(ft))        # Compute the magnitude of the Fourier Transform (sqrt(real^2 + imag^2))
        phases.append(cmath.phase(ft))    # Compute the phase of the Fourier Transform (arctan(imag, real))

    return amplitudes, phases

def idft(amplitudes, phases):
    N = len(amplitudes)

    X = [cmath.rect(amplitudes[f], phases[f]) for f in range(N)]    # Convert polar coordinates (amplitude, phase) to rectangular form (real, imag)
    signal = {}
    for n in range(N):
        ft = sum(X[k] * cmath.exp(2j * cmath.pi * k * n / N) for k in range(N))
        signal[n] = round(ft.real / N, 10)

    return signal