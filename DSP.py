import sys
import datetime
import dearpygui.dearpygui as dpg
import numpy as np
import time
import math
from PIL import Image
from tkinter import filedialog, Tk
from Tasks_codes import *
from pathlib import Path

dpg.create_context()

# Spinning Cat :)

def load_frames(gif):
    frames = []
    try:
        while True:
            frames.append(gif.copy().convert("RGBA").resize((150,150)))
            gif.seek(gif.tell() + 1)
    except EOFError:
        pass

    return frames

gifcat = load_frames(Image.open("silly/spinning-cat.gif"))
gifrainbow = load_frames(Image.open("silly/rainbow-yeye.gif"))

frames = []
for i in range(math.lcm(len(gifcat), len(gifrainbow))):
    cat = gifcat[i % len(gifcat)]
    rainbow = gifrainbow[(i//3) % len(gifrainbow)]
    result = Image.alpha_composite(rainbow, cat)
    width, height = result.size
    data = (np.asarray(result, dtype=np.float32) / 255.0).ravel()
    frames.append((width, height, data))

current_frame = 0
frame_count = len(frames)
width, height, first_data = frames[0]

rose = Image.open("silly/rose.png").convert("RGBA").resize((20,20))

with dpg.texture_registry(tag="tex_reg"):
    dpg.add_dynamic_texture(width, height, first_data, tag="spinning_cat")
    dpg.add_static_texture(20, 20, (np.asarray(rose, dtype=np.float32) / 255.0).ravel(), tag="rose")

# Font

with dpg.font_registry():
    dpg.add_font("silly/seguiemj.ttf", 13, tag="main_font")
    dpg.add_font("silly/FiraCodeNerdFontMono-Regular.ttf", 18, tag="console_font")

dpg.bind_font("main_font")

# Logging output

def log(msg, level="info"):
    t = datetime.datetime.now().strftime("%H:%M:%S")
    dpg.add_text(
        f"[{t}] {msg}", 
        parent="console",
        color=LEVEL_COLORS.get(level, LEVEL_COLORS["info"]), 
        wrap=0
    )
    dpg.bind_item_font(dpg.last_item(), "console_font")

    lines = dpg.get_item_children("console", 1)
    for old in lines[:-MAX_LINES]:
        dpg.delete_item(old)

    dpg.set_y_scroll("output_console", -1.0) 
class ConsoleStream:
    def __init__(self, original, level):
        self.original, self.level = original, level
    def write(self, text):
        self.original.write(text)
        if text.strip() and dpg.does_item_exist("console"):
            log(text.rstrip(), self.level)
    def flush(self):
        self.original.flush()

sys.stdout = ConsoleStream(sys.stdout, "info")
sys.stderr = ConsoleStream(sys.stderr, "error")

# LaTex

# def latex_texture(expr, tag, fontsize=16, dpi=150):
#     buf = io.BytesIO()
#     math_to_image(f"${expr}$", buf, prop=None, dpi=dpi, format="png")
#     buf.seek(0)
#     alpha = Image.open(buf).convert("RGBA").getchannel("A")
#     img = Image.new("RGBA", img.size, (255, 255, 255, 0)).putalpha(alpha)
#     w, h = img.size
#     data = (np.asarray(img, dtype=np.float32) / 255.0).ravel()

#     if dpg.does_item_exist(tag):
#         dpg.delete_item(tag)
#     dpg.add_static_texture(w, h, data, tag=tag, parent="tex_reg")
#     return w, h

# Plot Theme

with dpg.theme() as global_plot:
    with dpg.theme_component(dpg.mvStemSeries):
        dpg.add_theme_style(dpg.mvPlotStyleVar_Marker, dpg.mvPlotMarker_Circle, category=dpg.mvThemeCat_Plots)
        dpg.add_theme_style(dpg.mvPlotStyleVar_MarkerSize, 4, category=dpg.mvThemeCat_Plots)

    with dpg.theme_component(dpg.mvPlot):
        dpg.add_theme_color(dpg.mvPlotCol_PlotBg, (10, 20, 20), category=dpg.mvThemeCat_Plots)
        dpg.add_theme_color(dpg.mvPlotCol_AxisGrid, (200, 200, 200, 100), category=dpg.mvThemeCat_Plots)  

dpg.bind_theme(global_plot)

# Buttons Themes

with dpg.theme(tag="show_button_theme"):
    with dpg.theme_component(dpg.mvButton):
        dpg.add_theme_color(dpg.mvThemeCol_Button, (20, 150, 20, 255))
        dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (20, 140, 20, 255))
        dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (0, 120, 0, 255))
        dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 12, category=dpg.mvThemeCat_Core)

with dpg.theme(tag="clear_button_theme"):
    with dpg.theme_component(dpg.mvButton):
        dpg.add_theme_color(dpg.mvThemeCol_Button, (220, 40, 40, 255))
        dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (190, 20, 20, 255))
        dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (170, 0, 0, 255))
        dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 12, category=dpg.mvThemeCat_Core)

# Console Theme

with dpg.theme(tag="console_theme"):
    with dpg.theme_component(dpg.mvChildWindow):
        dpg.add_theme_color(dpg.mvThemeCol_ChildBg, (0, 0, 0, 225))
        dpg.add_theme_color(dpg.mvThemeCol_Border, (0, 255, 0, 255))


dpg.create_viewport(title='DSP Project', width=1300, height=900)

# Helper functions

def select_task(_, app_data):
    for task in TASKS:
        dpg.configure_item(task, show=(task == app_data))

def unique_name(base):
    name, i = base, 2
    while name in SIGNALS:
        name = f"{base}_{i}"
        i += 1
    return name

def set_signal(window, name, multi=False):
    if not multi:
        dpg.delete_item(window, children_only=True)
    drop_on_window(window, name)

def signal_picker(tag, height=40, multi=False, width=-1):
    def on_select(sender, name):
        set_signal(tag, name, multi)
        dpg.set_value(sender, "")     # so the same signal can be picked again

    dpg.add_combo(items=list(SIGNALS), width=width, tag=f"{tag}-combo", callback=on_select)
    dpg.add_child_window(
        height=height,
        width=width,
        tag=tag,
        payload_type="signal",
        drop_callback=lambda s, a: set_signal(s, a, multi)
    )
    SIGNAL_PICKERS.append(tag)

def refresh_signal_widgets():
    for tag in SIGNAL_PICKERS:
        dpg.configure_item(f"{tag}-combo", items=list(SIGNALS))
        for item in dpg.get_item_children(tag, 1):
            if dpg.get_value(item) not in SIGNALS:
                dpg.delete_item(item)

def clear_signals():
    # Delete plot series from y_axis
    dpg.delete_item("y_axis", children_only=True)

def delete_signal(sender, _, name):
    for id, item in get_id_labels("signals_list"):
        if item == name:
            dpg.delete_item(id)
    SIGNALS.pop(name)
    dpg.configure_item(dpg.get_item_parent(sender), show=False)
    refresh_signal_widgets()

def read_signal(sender, app_data):
    selected = app_data.get("selections")
    if isinstance(selected, dict):
        raw_paths = list(selected.values())
    elif isinstance(selected, (list, tuple)):
        raw_paths = list(selected)
    else:
        raw_paths = [app_data.get("file_path_name")]

    current_path = app_data.get("current_path", "")
    paths = []
    seen = set()
    for raw_path in raw_paths:
        if not raw_path:
            continue
        path = Path(raw_path)
        if not path.is_absolute() and current_path:
            path = Path(current_path) / path
        key = str(path.resolve())
        if key not in seen:
            seen.add(key)
            paths.append(path)

    if not paths:
        log("No signal files were selected.", "warn")
        return

    for path in paths:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
            new_sig = {}
            for line_number, line in enumerate(lines[3:], start=4):
                if not line.strip():
                    continue
                parts = line.split()
                if len(parts) < 2:
                    raise ValueError(f"line {line_number} must contain an index and sample")
                index, sample = int(parts[0]), float(parts[1])
                if not math.isfinite(sample):
                    raise ValueError(f"line {line_number} has a non-finite sample")
                if index in new_sig:
                    raise ValueError(f"duplicate sample index {index} on line {line_number}")
                new_sig[index] = sample
            if not new_sig:
                raise ValueError("file contains no signal samples after its three header lines")

            name = unique_name(path.stem)
            register_signal(Signal(0, new_sig), name)
        except (OSError, UnicodeError, ValueError) as exc:
            log(f"Could not read signal '{path.name}': {exc}", "error")

    refresh_signal_widgets()

def register_signal(signal: Signal, name: str, log_added=True):
    if name in SIGNALS.keys():
        return
    SIGNALS[name] = signal
    new_sig = dpg.add_selectable(label=name, parent="signals_list")
    with dpg.popup(dpg.last_item(), min_size=[0, 0]):
        dpg.add_button(label="Remove signal", callback=delete_signal, user_data=name)
        dpg.add_button(label="Export signal", callback=export_signal, user_data=name)
    with dpg.drag_payload(parent=new_sig, drag_data=name, payload_type="signal"):
        dpg.add_text(name)

    if log_added:
        log(f"Added {name} successfully", "ok")

def export_signal(sender, _, name):
    signal = ["0", "0", f"{len(SIGNALS[name].sig)}"] + [f"{int(n)} {x}" for n,x in SIGNALS[name].sig.items()]
    output = "\n".join(signal)
    with open(f"{name}.txt", "w", encoding="utf-8") as file:
        file.write(output)
    dpg.configure_item(dpg.get_item_parent(sender), show=False)

def display_signals():
    global SIGNALS
    if len(SIGNALS) == 0:
        return
    for name in SIGNALS.keys():
        drop_on_plot(sender=None, app_data=name)

def get_values(container):
    return [dpg.get_value(i) for i in dpg.get_item_children(container, 1)]

def get_id_labels(container):
    return [(i, dpg.get_item_label(i)) for i in dpg.get_item_children(container, 1)]

def drop_on_window(sender, app_data):
    if app_data in get_values(sender):
        return
    text = dpg.add_text(app_data, parent=sender)
    with dpg.popup(dpg.last_item(), min_size=[0, 0]) as popup:
        dpg.add_button(label="Remove signal", callback=lambda: (dpg.delete_item(text), dpg.configure_item(popup, show=False)))

def drop_on_plot(sender, app_data):
    if dpg.does_item_exist(app_data):
        return
    sig = SIGNALS[app_data].sig
    xs, ys = list(sig.keys()), list(sig.values())
    if SIGNALS[app_data].type:
        dpg.add_line_series(xs, ys, label=app_data, parent="y_axis", tag=app_data)
    else:
        dpg.add_stem_series(xs, ys, label=app_data, parent="y_axis", tag=app_data)
    dpg.add_button(label=f"Delete {app_data}", parent=dpg.last_item(), callback=lambda: dpg.delete_item(app_data))

def on_resize():
    dpg.configure_item("Main task", height=int(dpg.get_viewport_client_height() * 0.6))
    dpg.configure_item("plot_panel", height=int(dpg.get_viewport_client_height() * 0.6))

#TODO Task 1:

def add_signals():
    names = get_values("added-sigs")
    sum_signal = Signal(0, t1.add_signals(tuple(SIGNALS[n].sig for n in names)))
    register_signal(sum_signal, "+".join(names))

def subtract_signals():
    names = get_values("subtracted-sigs")
    sub_signal = Signal(0, t1.subtract_signals(tuple(SIGNALS[n].sig for n in names)))
    register_signal(sub_signal, "-".join(names))

def amplify_signal():
    name = get_values("amplified-sig")
    if not name: return
    name = name[0]
    value = dpg.get_value("amp_val")
    amp_sig = Signal(0, t1.amplify_signal(SIGNALS[name].sig, value))
    register_signal(amp_sig, f"{name}×{value}")

def shift_signal():
    name = get_values("shifted-sig")
    if not name: return
    name = name[0]
    k = dpg.get_value("shift_val")
    shift_sig = Signal(0, t1.shift_signal(SIGNALS[name].sig, k))
    register_signal(shift_sig, f"{name}\\({k})")

def reverse_signal():
    name = get_values("reversed-sig")
    if not name: return
    name = name[0]
    rev_sig = Signal(0, t1.reverse_signal(SIGNALS[name].sig))
    register_signal(rev_sig, f"~{name}")

#TODO Task 2:

def generate_sino_signal():
    func_name = dpg.get_value("sig_func")
    if func_name == "sin":
        func = math.sin
    elif func_name == "cos":
        func = math.cos

    sig_desc = {
        "func": func,
        "A": dpg.get_value("A"),
        "theta": dpg.get_value("theta"),
        "f": dpg.get_value("f"),
        "fs": dpg.get_value("fs"),
        "s_range": range(dpg.get_value("s_range")[0], dpg.get_value("s_range")[1])
    }
    gen_sig = Signal(1, sig_desc)

    sig_type = dpg.get_value("sig_type")
    if sig_type == "Discrete":
        gen_sig.type = 0
    
    register_signal(gen_sig, f"{sig_desc['A']}*{func_name}({2*sig_desc["f"]/sig_desc["fs"]:.2f}πn + {sig_desc["theta"]})[{sig_type[0]}]")

#TODO Task 3

def quantize_signal_gui():
    names = get_values("quantized-sig")
    if not names:
        log("Please drag and drop a signal to quantize.", "error")
        return

    name = names[0]
    mode = dpg.get_value("quant_mode")  # "Bits" or "Levels"
    val = dpg.get_value("quant_val")

    if val <= 0:
        log("Value for Bits/Levels must be greater than 0.", "error")
        return

    sig_dict = SIGNALS[name].sig

    # Run quantization
    if mode == "Bits":
        q_sig, err_sig, enc_sig, lvl_idx, delta = t3.quantize_signal(
            sig_dict, bits=int(val)
        )
    else:
        q_sig, err_sig, enc_sig, lvl_idx, delta = t3.quantize_signal(
            sig_dict, levels=int(val)
        )

    # 1. Register Quantized and Error signals
    quantized_signal_obj = Signal(0, q_sig)
    error_signal_obj = Signal(0, err_sig)

    quantized_name = f"{name}_Quantized"
    error_name = f"{name}_Error"

    register_signal(quantized_signal_obj, quantized_name)
    register_signal(error_signal_obj, error_name)

    # 2. Display quantized signal on plot
    drop_on_plot(sender=None, app_data=quantized_name)

    # 3. Populate Results Table
    if dpg.does_item_exist("quant_table"):
        dpg.delete_item("quant_table", children_only=True)
    
    # Re-add columns
    dpg.add_table_column(label="n", parent="quant_table")
    dpg.add_table_column(label="Orig", parent="quant_table")
    dpg.add_table_column(label="Quant", parent="quant_table")
    # dpg.add_table_column(label="Lvl", parent="quant_table")
    dpg.add_table_column(label="Code", parent="quant_table")
    # dpg.add_table_column(label="Err", parent="quant_table")

    for n in sig_dict.keys():
        with dpg.table_row(parent="quant_table"):
            n_label = f"{int(n)}" if n == float(int(n)) else f"{n:.2f}"
            dpg.add_text(n_label)
            dpg.add_text(f"{sig_dict[n]:.3f}")
            dpg.add_text(f"{q_sig[n]:.3f}")
            # dpg.add_text(f"{lvl_idx[n]}")
            dpg.add_text(f"{enc_sig[n]}")
            # dpg.add_text(f"{err_sig[n]:.3f}")

    # Output summary only to log
    log(f"--- Quantization Output: {name} ---", "info")
    log(f"Step size (Delta): {delta:.4f}", "info")

def clear_quant_table():
    if dpg.does_item_exist("quant_table"):
        dpg.delete_item("quant_table", children_only=True)

# TODO Task 4

def average_signal():
    name = get_values("averaged-sig")
    if not name: return
    name = name[0]
    size = dpg.get_value("avg_size")
    if size > len(SIGNALS[name].sig):
        log("Filter size can't be larger than the signal itself", "error")
        return

    averaged_sig = Signal(0, t4.average_signal(SIGNALS[name].sig, size))
    register_signal(averaged_sig, f"{name}_avg_{size}")

def sharpen_signal():
    name = get_values("sharpened-sig")
    if not name: return
    name = name[0]
    der = dpg.get_value("der_type")

    sharpened_sig = Signal(0, t4.sharpen_signal(SIGNALS[name].sig, der))
    register_signal(sharpened_sig, f"{name}_{"1st" if der == "First" else "2nd"}_sharp")

def convolve_signals():
    name1 = get_values("conv-sig-1")
    if not name1: return
    name1 = name1[0]
    name2 = get_values("conv-sig-2")
    if not name2: return
    name2 = name2[0]

    convolved_sig = Signal(0, t4.convolve_signals(SIGNALS[name1].sig, SIGNALS[name2].sig))
    register_signal(convolved_sig, f"{name1}∗{name2}")

# TODO Task 5

def clear_dft_table():
    for row in dpg.get_item_children("dft_table", 1) or []:
        dpg.delete_item(row)


def compute_dft_gui():
    children = dpg.get_item_children("dft-sig", 1)
    if not children:
        log("Please drop a signal for DFT.", "error")
        return

    name = dpg.get_value(children[0])
    sig_dict = SIGNALS[name].sig
    if not sig_dict:
        log(f"Signal '{name}' is empty.", "error")
        return

    fs = dpg.get_value("dft_fs")
    amplitudes, phases = t5.dft(sig_dict)
    N = len(amplitudes)

    amp_sig = Signal(0, {k: amplitudes[k] for k in range(N)})
    phase_sig = Signal(0, {k: phases[k] for k in range(N)})

    amp_name = f"{name}_DFT_Amp"
    phase_name = f"{name}_DFT_Phase"
    register_signal(amp_sig, amp_name)
    register_signal(phase_sig, phase_name)

    clear_dft_table()
    df = fs / N if fs > 0 else 1.0
    for k in range(N):
        with dpg.table_row(parent="dft_table"):
            dpg.add_text(str(k))
            dpg.add_text(f"{k * df:.4f}")
            dpg.add_text(f"{amplitudes[k]:.6f}")
            dpg.add_text(f"{phases[k]:.6f}")

    drop_on_plot(None, amp_name)
    log(f"Computed DFT for '{name}' (N={N}, dF={df:.4f} Hz).", "ok")


def compute_idft_gui():
    amp_children = dpg.get_item_children("idft-amp-sig", 1)
    phase_children = dpg.get_item_children("idft-phase-sig", 1)
    if not amp_children or not phase_children:
        log("Please drop both Amplitude and Phase signals for IDFT.", "error")
        return

    amp_name = dpg.get_value(amp_children[0])
    phase_name = dpg.get_value(phase_children[0])

    amps = list(SIGNALS[amp_name].sig.values())
    phases = list(SIGNALS[phase_name].sig.values())

    if len(amps) != len(phases):
        log(f"Length mismatch: '{amp_name}' ({len(amps)}) vs '{phase_name}' ({len(phases)}).", "error")
        return

    reconstructed = t5.idft(amps, phases)
    out_name = f"{amp_name.removesuffix('_DFT_Amp')}_IDFT"
    register_signal(Signal(0, reconstructed), out_name)
    drop_on_plot(None, out_name)
    log(f"Computed IDFT -> '{out_name}' (N={len(reconstructed)}).", "ok")

# TODO Task 6
CLASSIFICATION_TEST_SIGNAL = None

def filter_signals():
    name = get_values("filtered-sig")
    if not name: return
    name = name[0]

    fil_type = dpg.get_value("fil_type")
    fs = dpg.get_value("fir-fs")
    fc = [dpg.get_value("fir-f1")]
    if fil_type in ("Band pass", "Band stop"):
        fc.append(dpg.get_value("fir-f2"))
    attenuation = dpg.get_value("fir-attenuation")
    tb = dpg.get_value("fir-tb")

    x = SIGNALS[name].sig
    h = t6.make_FIR(fil_type, fs, fc, attenuation, tb)

    method = dpg.get_value("fil_method")
    # Direct method (time domain):
    if method == "Direct":
        filtered = t4.convolve_signals(x, h)
    # Fast method (frequency domain):
    elif method == "Fast":
        x_start, h_start = min(x), min(h)
        size = (max(x) - x_start) + (max(h) - h_start) + 1

        # Re-index from 0 and zero pad both signals to the output length
        x_pad = {i: x.get(x_start + i, 0) for i in range(size)}
        h_pad = {i: h.get(h_start + i, 0) for i in range(size)}

        x_amp, x_phase = t5.dft(x_pad)
        h_amp, h_phase = t5.dft(h_pad)

        # Multiplying complex numbers: multiply amplitudes, add phases
        y = t5.idft([x_a * h_a for x_a, h_a in zip(x_amp, h_amp)],
                    [x_p + h_p for x_p, h_p in zip(x_phase, h_phase)])

        # Restore the original indices
        start = x_start + h_start
        filtered = {start + n: value for n, value in y.items()}

    filtered_sig = Signal(0, filtered)

    short = {"Low pass": "LPF", "High pass": "HPF", "Band pass": "BPF", "Band stop": "BSF"}
    register_signal(filtered_sig, f"{name}_{short[fil_type]}_{method}")


def correlation_signal_values(picker_tag):
    names = get_values(picker_tag)
    if not names:
        raise ValueError("Choose a signal first. Load signals with the Read Signal button.")
    return names[0], list(SIGNALS[names[0]].sig.values())


def publish_correlation_output(base_name, indices, values):
    """Register and plot a correlation result as a reusable signal."""
    name = unique_name(base_name)
    output = Signal(0, {int(index): float(value) for index, value in zip(indices, values)})
    register_signal(output, name, log_added=False)
    refresh_signal_widgets()
    drop_on_plot(None, name)
    return name


def correlate_gui():
    try:
        x_name, x = correlation_signal_values("corr-sig-1")
        y_name, y = correlation_signal_values("corr-sig-2")
        indices, values = t6.normalized_circular_correlation(x, y)
        publish_correlation_output(f"corr_{x_name}_{y_name}", indices, values)
    except (OSError, ValueError, KeyError) as exc:
        log(f"Correlation could not be calculated: {exc}", "error")


def time_delay_gui():
    try:
        x_name, x = correlation_signal_values("delay-sig-1")
        y_name, y = correlation_signal_values("delay-sig-2")
        fs = dpg.get_value("corr-fs")
        t6.estimate_time_delay(x, y, fs)
        indices, values = t6.normalized_circular_correlation(x, y)
        publish_correlation_output(f"delay_corr_{x_name}_{y_name}", indices, values)
    except (OSError, ValueError, KeyError) as exc:
        log(f"Time delay could not be estimated: {exc}", "error")


def load_correlation_test_signal(sender, app_data):
    global CLASSIFICATION_TEST_SIGNAL
    path = Path(app_data["file_path_name"])
    try:
        lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        rows = [line.split() for line in lines]
        if all(len(row) == 1 for row in rows):
            values = [float(row[0]) for row in rows]
        else:
            values = [float(row[1]) for row in rows[3:] if len(row) >= 2]
        if not values:
            raise ValueError("the file contains no numeric samples")
        CLASSIFICATION_TEST_SIGNAL = (path.name, values)
        log(f"Loaded classification test signal from {path.name}", "ok")
    except (OSError, UnicodeError, ValueError) as exc:
        log(f"Could not load correlation signal: {exc}", "error")


def classify_test_signal_gui():
    try:
        if CLASSIFICATION_TEST_SIGNAL is None:
            raise ValueError("Load a test signal from file first.")
        test_name, test_signal = CLASSIFICATION_TEST_SIGNAL
        template_root = Path(__file__).resolve().parent / "Correlation Task Files" / "point3 Files"

        def load_templates(folder, prefix):
            templates = []
            for index in range(1, 6):
                path = template_root / folder / f"{prefix}{index}.txt"
                samples = [float(line.strip()) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
                templates.append(samples)
            return templates

        class1 = load_templates("Class 1", "down")
        class2 = load_templates("Class 2", "up")
        decision, averages, _ = t6.classify_corr(test_signal, class1, class2)
        if decision is None:
            result = "The class averages are tied; no class was selected."
        else:
            movement = "Downward" if decision == 1 else "Upward"
            result = f"Predicted Class {decision} ({movement})."
        log(f"Template classification for {test_name}: {result}", "info")
        log(f"Class 1 (Downward) average correlation: {averages[1]:.8f}", "info")
        log(f"Class 2 (Upward) average correlation: {averages[2]:.8f}", "info")
    except (OSError, UnicodeError, ValueError, KeyError) as exc:
        log(f"Template classification could not be completed: {exc}", "error")

# Main GUI
with dpg.file_dialog(directory_selector=False, show=False, modal=True,
                     callback=read_signal, tag="signal_file_dialog",
                     width=700, height=400, file_count=10):
    dpg.add_file_extension(".txt", color=(0, 255, 0, 255))
    dpg.add_file_extension(".*")

with dpg.file_dialog(directory_selector=False, show=False, modal=True,
                     callback=load_correlation_test_signal, tag="correlation_file_dialog",
                     width=700, height=400):
    dpg.add_file_extension(".txt", color=(0, 255, 0, 255))

with dpg.window(tag="Primary Window"):
    with dpg.group(horizontal=True):
        with dpg.child_window(tag="Task selector", width=170):
            with dpg.collapsing_header(label="Spinning cat", default_open=True):
                dpg.add_image("spinning_cat")
                with dpg.tooltip(dpg.last_item()):
                    with dpg.group(horizontal=True):
                        dpg.add_text("\"ou ii a i o u iii a i\"")
                        dpg.add_image("rose")

            dpg.add_separator()
            dpg.add_spacer(height=2)
            dpg.add_button(label="Read Signals", callback=lambda: dpg.show_item("signal_file_dialog"))  
            dpg.add_spacer(height=2)
            dpg.add_button(label="Show all signals", width=-1, height=22, callback=display_signals, tag="show_button")
            dpg.bind_item_theme("show_button", "show_button_theme")
            dpg.add_spacer(height=2)
            dpg.add_button(label="Clear all signals", width=-1, height=22, callback=clear_signals, tag="clear_button")
            dpg.bind_item_theme("clear_button", "clear_button_theme")
            dpg.add_separator()
            dpg.add_spacer(height=2)

            with dpg.collapsing_header(label="Tasks", leaf=True):
                dpg.add_radio_button(
                    items=TASKS,
                    callback=select_task
                )

            with dpg.child_window(height=-1):
                dpg.add_group(tag="signals_list")

        with dpg.group():
            with dpg.group(horizontal=True, height=700):
                with dpg.child_window(tag="Main task", width=950):

                    # Task 1
                    
                    with dpg.group(tag="Task 1"):
                        with dpg.table(
                            header_row=False, 
                            borders_innerH=True, 
                            borders_innerV=True,
                        ):
                            dpg.add_table_column()
                            dpg.add_table_column()

                            with dpg.table_row():
                                with dpg.table_cell():
                                    dpg.add_text("Signals to add:")
                                    signal_picker("added-sigs", height=100, multi=True)
                                    dpg.add_button(
                                        label="Add", 
                                        callback=add_signals
                                    )
                                
                                with dpg.table_cell():
                                    with dpg.group(horizontal=True):
                                        dpg.add_text("Signals to subtract:")
                                    signal_picker("subtracted-sigs", height=100, multi=True)
                                    dpg.add_button(
                                        label="Subtract", 
                                        callback=subtract_signals
                                    )

                            with dpg.table_row():
                                with dpg.table_cell():
                                    dpg.add_text("Signal to amplify:")
                                    signal_picker("amplified-sig")
                                    dpg.add_text("Amplification value:")
                                    dpg.add_input_float(tag="amp_val", default_value=1.0, step=0.5, format="%.1f")
                                    dpg.add_button(
                                        label="Amplify", 
                                        callback=amplify_signal
                                    )

                                with dpg.table_cell():
                                    with dpg.group(horizontal=True):
                                        dpg.add_text("Signal to delay/advance:")
                                    signal_picker("shifted-sig")
                                    dpg.add_text("Shift value (K):")
                                    dpg.add_input_float(tag="shift_val", default_value=0.0, step=0.5, format="%.1f")
                                    dpg.add_button(
                                        label="Shift", 
                                        callback=shift_signal
                                    )

                            with dpg.table_row():
                                with dpg.table_cell():
                                    with dpg.group(horizontal=True):
                                        dpg.add_text("Signal to reverse:")
                                    signal_picker("reversed-sig")
                                    dpg.add_button(
                                        label="Reverse", 
                                        callback=reverse_signal
                                    )

                    # Task 2

                    with dpg.group(tag="Task 2", show=False):
                        dpg.add_text("Choose a function:")
                        dpg.add_combo(label="Signal function", width=110, items=["sin", "cos"], default_value="sin", tag="sig_func")
                        dpg.add_separator()
                        dpg.add_text("Function parameters:")
                        with dpg.child_window(width=-1, height=185):
                            dpg.add_input_float(tag="A", label="Amplitude (A)", default_value=1.0, step=0.5, format="%.1f", width=110)
                            dpg.add_input_float(tag="theta", label="Phase shift (Theta)", default_value=0.0, step=0.1, format="%.1f", width=110)
                            dpg.add_input_float(tag="f", label="Frequency (F)", default_value=1.0, step=0.5, format="%.1f", width=110)
                            dpg.add_input_float(tag="fs", label="Sampling frequency (Fs)", default_value=8.0, step=0.5, format="%.1f", width=110)
                            dpg.add_separator()
                            dpg.add_spacer(height=2)
                            dpg.add_input_intx(tag="s_range", label="Sampling range", default_value=[0, 50], size=2, width=110)
                            dpg.add_radio_button(
                                items=["Continuous", "Discrete"],
                                default_value="Continuous",
                                tag="sig_type"
                            )
                        dpg.add_button(label="Generate signal", width=-1, height=45, callback=generate_sino_signal)

                    # Task 3

                    with dpg.group(tag="Task 3", show=False):
                        dpg.add_text("Quantization Parameters:")
                        with dpg.child_window(width=-1, height=180):
                            dpg.add_text("Drag signal to quantize:")
                            signal_picker("quantized-sig")
                            dpg.add_spacer(height=5)
                            dpg.add_text("Quantize input mode:")

                            on_quant = lambda: dpg.set_item_label("quant_val", f"Number of {dpg.get_value("quant_mode")}")
                            dpg.add_radio_button(
                                items=["Bits", "Levels"],
                                default_value="Levels",
                                horizontal=True,
                                tag="quant_mode",
                                callback=on_quant
                            )
                            dpg.add_input_int(tag="quant_val", label="Number of Levels", default_value=4, min_value=1, width=110)
                        
                        dpg.add_button(label="Quantize Signal", width=-1, height=35, callback=quantize_signal_gui)
                        
                        dpg.add_spacer(height=5)
                        with dpg.group(horizontal=True):
                            dpg.add_text("Encoded Signal:")
                            dpg.add_spacer(width=300)
                            dpg.add_button(label="Clear Table", callback=clear_quant_table, tag="clear_quant_btn", width=-1)
                            dpg.bind_item_theme("clear_quant_btn", "clear_button_theme")
                        
                        with dpg.child_window(height=-1, border=True):
                            with dpg.table(tag="quant_table", header_row=True, borders_innerH=True, borders_innerV=True, borders_outerH=True, borders_outerV=True, resizable=True, scrollY=True):
                                dpg.add_table_column(label="n")
                                dpg.add_table_column(label="Orig")
                                dpg.add_table_column(label="Quant")
                                dpg.add_table_column(label="Lvl")
                                dpg.add_table_column(label="Code")
                                dpg.add_table_column(label="Err")
                    
                    # Task 4

                    with dpg.group(tag="Task 4", show=False):
                        # Averaging

                        dpg.add_separator(label="Moving average:")
                        dpg.add_text("Input signal:")
                        signal_picker("averaged-sig")
                        dpg.add_text("Filter size:")
                        with dpg.group(horizontal=True):
                            dpg.add_input_int(tag="avg_size", default_value=3, step=2, min_value=3, width=120)
                            dpg.add_spacer(width=50)
                            dpg.add_button(
                                label="Compute", 
                                callback=average_signal
                            )
                        dpg.add_separator()
                        dpg.add_spacer(height=2)

                        # Sharpening

                        dpg.add_separator(label="Sharpen signals:")
                        dpg.add_text("Input signal:")
                        signal_picker("sharpened-sig")
                        dpg.add_text("Derivative type:")
                        with dpg.group(horizontal=True):
                            dpg.add_radio_button(
                                items=["First", "Second"],
                                default_value="First",
                                tag="der_type",
                                horizontal=True
                            )
                            dpg.add_spacer(width=44)
                            dpg.add_button(
                                label="Compute", 
                                callback=sharpen_signal
                            )
                        dpg.add_separator()
                        dpg.add_spacer(height=2)

                        # Convolution

                        dpg.add_separator(label="Convolve signals:")
                        dpg.add_text("Input signal 1:")
                        signal_picker("conv-sig-1")
                        dpg.add_text("Input signal 2:")
                        signal_picker("conv-sig-2")
                        dpg.add_button(
                            label="Convolve", 
                            callback=convolve_signals
                        )

                    # Task 5
                    with dpg.group(tag="Task 5", show=False):
                        with dpg.table(header_row=False, borders_innerH=True, borders_innerV=True):
                            dpg.add_table_column()
                            dpg.add_table_column()

                            # Row 1: DFT
                            with dpg.table_row():
                                with dpg.table_cell():
                                    dpg.add_text("Discrete Fourier Transform (DFT)")
                                    signal_picker("dft-sig")
                                    dpg.add_spacer(height=4)
                                    dpg.add_input_float(
                                        label="Fs (Hz)",
                                        tag="dft_fs",
                                        default_value=1.0,
                                        min_value=0.0001,
                                        min_clamped=True,
                                        width=110,
                                    )
                                    dpg.add_spacer(height=4)
                                    with dpg.group(horizontal=True):
                                        dpg.add_button(label="Compute DFT", callback=compute_dft_gui)
                                        dpg.add_button(label="Clear Table", callback=clear_dft_table)

                                # Row 1, Col 2: IDFT
                                with dpg.table_cell():
                                    dpg.add_text("Inverse DFT (IDFT)")
                                    dpg.add_text("Amplitudes:")
                                    signal_picker("idft-amp-sig")
                                    dpg.add_text("Phases (rad):")
                                    signal_picker("idft-phase-sig")
                                    dpg.add_spacer(height=4)
                                    dpg.add_button(label="Compute IDFT", callback=compute_idft_gui)

                        dpg.add_spacer(height=8)
                        with dpg.child_window(height=220):
                            with dpg.table(
                                tag="dft_table",
                                header_row=True,
                                borders_innerH=True,
                                borders_outerH=True,
                                borders_innerV=True,
                                borders_outerV=True,
                                row_background=True,
                            ):
                                dpg.add_table_column(label="k")
                                dpg.add_table_column(label="Freq (Hz)")
                                dpg.add_table_column(label="Amplitude")
                                dpg.add_table_column(label="Phase (rad)")

                    # Task 6
                    with dpg.group(tag="Task 6", show=False, horizontal=True):
                        with dpg.child_window(label="Correlation", width=475):
                            dpg.add_text("Correlation:")
                            dpg.add_separator(label="Direct Correlation")
                            with dpg.group(horizontal=True):
                                with dpg.group(width=215):
                                    dpg.add_text("Signal Input 1:")
                                    signal_picker("corr-sig-1", width=205)
                                with dpg.group(width=215):
                                    dpg.add_text("Signal Input 2:")
                                    signal_picker("corr-sig-2", width=205)
                            dpg.add_button(label="Calculate correlation", callback=correlate_gui, width=-1)

                            dpg.add_separator(label="Time Delay")
                            with dpg.group(horizontal=True):
                                with dpg.group(width=215):
                                    dpg.add_text("Signal Input 1:")
                                    signal_picker("delay-sig-1", width=205)
                                with dpg.group(width=215):
                                    dpg.add_text("Signal Input 2:")
                                    signal_picker("delay-sig-2", width=205)
                            dpg.add_input_float(
                                label="Sampling frequency (Hz)", tag="corr-fs", default_value=100.0,
                                min_value=0.000001, min_clamped=True, width=180,
                            )
                            dpg.add_button(label="Estimate time delay", callback=time_delay_gui, width=-1)

                            dpg.add_separator(label="Classification")
                            dpg.add_button(
                                label="Load test signal from file",
                                callback=lambda: dpg.show_item("correlation_file_dialog"), width=-1,
                            )
                            dpg.add_button(label="Classify test signal", callback=classify_test_signal_gui, width=-1)

                        
                        with dpg.child_window(label="FIR"):
                            dpg.add_text("FIR:")
                            dpg.add_separator()

                            dpg.add_text("Input signal:")
                            signal_picker("filtered-sig")

                            on_type_change = lambda s, a: (
                                dpg.configure_item("fir-f1", label="F1 (Hz)" if a in ("Band pass", "Band stop") else "Fc (Hz)"),
                                dpg.configure_item("fir-f2", show=a in ("Band pass", "Band stop"))
                            )

                            dpg.add_text("Filter specifications:")
                            with dpg.child_window(width=-1, height=145):
                                with dpg.group(horizontal=True):
                                    dpg.add_combo(
                                        label="Filter type", 
                                        width=110, 
                                        items=["Low pass", "High pass", "Band pass", "Band stop"], 
                                        default_value="Low pass", 
                                        tag="fil_type",
                                        callback=on_type_change
                                    )
                                    dpg.add_input_float(
                                        label="Sampling Frequency (Hz)", 
                                        width=70, step=0, format="%.1f", 
                                        min_value=0.1, min_clamped=True,
                                        default_value=8,
                                        tag="fir-fs"
                                    )

                                dpg.add_separator()
                                dpg.add_text("Cutoff value(s):")
                                dpg.add_input_float(
                                    label="Fc (Hz)", 
                                    width=70, step=0, format="%.1f", 
                                    min_value=0.1, min_clamped=True,
                                    default_value=16,
                                    tag="fir-f1"
                                )
                                dpg.add_input_float(
                                    label="F2 (Hz)", 
                                    width=70, step=0, format="%.1f", 
                                    min_value=0.1, min_clamped=True,
                                    default_value=32,
                                    tag="fir-f2", show=False
                                )

                                dpg.add_separator()
                                with dpg.group(horizontal=True):
                                    dpg.add_input_int(
                                        label="Stop attenuation", 
                                        width=55, step=0, 
                                        min_value=1, min_clamped=True, 
                                        max_value=74, max_clamped=True,
                                        default_value=21,
                                        tag="fir-attenuation"
                                    )
                                    dpg.add_input_float(
                                        label="Transition band", 
                                        width=70, step=0, format="%.1f", 
                                        min_value=0.1, min_clamped=True,
                                        default_value=10,
                                        tag="fir-tb"
                                    )
                                dpg.add_radio_button(
                                    items=["Direct", "Fast"],
                                    default_value="Direct",
                                    tag="fil_method",
                                    horizontal=True
                                )
                            dpg.add_button(
                                label="Apply filter", 
                                callback=filter_signals
                            )
                            

                with dpg.child_window(tag="plot_panel"):
                    with dpg.plot(
                        label="Signal plot", 
                        width=-1, height=-1,
                        equal_aspects=True,
                        drop_callback=drop_on_plot, 
                        payload_type="signal",
                        tag="main_plot",
                    ):
                        dpg.add_plot_legend()
                        dpg.add_plot_axis(dpg.mvXAxis, label="n", tag="x_axis")
                        dpg.add_plot_axis(dpg.mvYAxis, label="x", tag="y_axis")
                        dpg.set_axis_limits("x_axis", -5, 5)

            with dpg.group(tag="I/O display", horizontal=True):
                with dpg.child_window():
                    dpg.add_text("Output console:")
                    dpg.bind_item_font(dpg.last_item(), "console_font")
                    with dpg.child_window(tag="output_console"):
                        dpg.bind_item_theme("output_console", "console_theme")
                        dpg.add_group(tag="console")

dpg.set_frame_callback(2, lambda: dpg.set_axis_limits_auto("x_axis"))

dpg.set_viewport_resize_callback(on_resize)

last = time.time()
FRAME_DELAY = 0.04

dpg.setup_dearpygui()
dpg.show_viewport()
dpg.maximize_viewport()
dpg.set_primary_window("Primary Window", True)
on_resize()

# wrap GUI to run tests cases
if __name__ == "__main__":
    while dpg.is_dearpygui_running():
        now = time.time()
        if now - last >= FRAME_DELAY:
            current_frame = (current_frame + 1) % frame_count
            dpg.set_value("spinning_cat", frames[current_frame][2])
            last = now
        dpg.render_dearpygui_frame()
    dpg.destroy_context()
