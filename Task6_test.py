import os
from Tasks_codes import Task6
import Test_Cases_6.signalcompare as sc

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

# DFT
dft_input_sig = read_signal_from_file(r"D:\Programming\DSP\Project\Test_Cases_6\DFT\input_Signal_DFT.txt")
print("Input Signal for DFT:", dft_input_sig)

dft_output_amps = [20.9050074380220, 11.3137084989848, 8.65913760233915, 8, 8.65913760233915, 11.3137084989848, 20.9050074380220]
dft_output_phases = [1.96349540849362, 2.35619449019235, 2.74889357189107, -3.14159265358979, -2.74889357189107, -2.35619449019235, -1.96349540849362]

dft_amps, dft_phases = Task6.dft(dft_input_sig)

print("DFT Amplitudes:", dft_amps)
print("DFT Phases:", dft_phases)

if sc.SignalComapreAmplitude(dft_amps[1:], dft_output_amps):
    print("DFT amplitude comparison passed.")
else:
    print("DFT amplitude comparison failed.")

if sc.SignalComaprePhaseShift(dft_phases[1:], dft_output_phases):
    print("DFT phase comparison passed.")
else:
    print("DFT phase comparison failed.")

# IDFT
output_signal = Task6.idft(dft_amps, dft_phases)
print("IDFT Output Signal:", output_signal)