"""
reports/plots.py
================
WHAT THIS FILE DOES
  Draws the Matplotlib graphs onto a Matplotlib Figure. There is NO Qt code here, so the same
  functions serve the GUI (Graphs tab) and the PDF report (figure saved as an image).
"""

IDEAL = "#2e86c1"
ACTUAL = "#c0392b"


def draw_result_graphs(figure, result):
    """Four plots: pressure, velocity, Reynolds number and piezometer heads along the Venturi."""
    figure.clear()
    profile, taps = result["profile"], result["taps"]
    x_mm = [x * 1000 for x in profile["x_m"]]
    tap_x = [t["x_m"] * 1000 for t in taps]
    (ax1, ax2), (ax3, ax4) = figure.subplots(2, 2)

    ax1.plot(x_mm, [p / 1000 for p in profile["pressure_ideal_gauge_pa"]], "--", color=IDEAL, label="Ideal Bernoulli")
    ax1.plot(x_mm, [p / 1000 for p in profile["pressure_gauge_pa"]], color=ACTUAL, label="With losses")
    ax1.scatter(tap_x, [t["pressure_gauge_pa"] / 1000 for t in taps], color="black", s=16, zorder=3, label="Taps")
    ax1.set_title("Pressure along the Venturi"); ax1.set_ylabel("Gauge pressure [kPa]"); ax1.legend(fontsize=7)

    ax2.plot(x_mm, profile["velocity_m_s"], color="#117a65")
    ax2.scatter(tap_x, [t["velocity_m_s"] for t in taps], color="black", s=16, zorder=3)
    ax2.set_title("Velocity along the Venturi (V = Q/A)"); ax2.set_ylabel("Velocity [m/s]")

    ax3.plot(x_mm, profile["reynolds"], color="#8e44ad")
    ax3.scatter(tap_x, [t["reynolds"] for t in taps], color="black", s=16, zorder=3)
    ax3.axhline(2300, color="grey", linestyle=":", linewidth=0.8); ax3.axhline(4000, color="grey", linestyle=":", linewidth=0.8)
    ax3.set_title("Reynolds number (dotted: 2300 and 4000)"); ax3.set_ylabel("Re [-]")

    names = [t["name"] for t in taps]
    positions = list(range(len(taps)))
    width = 0.38
    ax4.bar([p - width / 2 for p in positions], [t["head_ideal_m"] * 1000 for t in taps], width, color=IDEAL, label="Ideal")
    ax4.bar([p + width / 2 for p in positions], [t["head_m"] * 1000 for t in taps], width, color=ACTUAL, label="With losses")
    ax4.set_xticks(positions); ax4.set_xticklabels(names)
    ax4.set_title("Pressure head at the taps"); ax4.set_ylabel("Head [mm of fluid]"); ax4.legend(fontsize=7)

    for ax in (ax1, ax2, ax3):
        ax.set_xlabel("Axial distance [mm]", fontsize=8)
    for ax in (ax1, ax2, ax3, ax4):
        ax.grid(True, alpha=0.3); ax.tick_params(labelsize=8); ax.title.set_fontsize(9); ax.yaxis.label.set_size(8)
    figure.suptitle(result["geometry"]["label"] + " Venturi, " + result["fluid"]["name"] + ", "
                    + format(result["summary"]["flow_lpm"], ".2f") + " L/min (model prediction)", fontsize=10)
    figure.tight_layout()


def draw_calibration(figure, readings):
    """
    Q against sqrt(dh) for the recorded readings. For a Venturi this is a straight line through the
    origin; its slope is  Cd * A_t * sqrt(2g / (1 - beta^4)).  readings: list of (sqrt_dh, q_lpm, label).
    """
    figure.clear()
    ax = figure.subplots(1, 1)
    if readings:
        xs = [r[0] for r in readings]
        ys = [r[1] for r in readings]
        ax.scatter(xs, ys, color=ACTUAL, zorder=3)
        sxx = sum(x * x for x in xs)
        if sxx > 0:
            slope = sum(x * y for x, y in zip(xs, ys)) / sxx       # least-squares line through the origin
            ax.plot([0, max(xs) * 1.1], [0, slope * max(xs) * 1.1], color=IDEAL,
                    label="Best-fit line through origin (slope " + format(slope, ".3f") + ")")
            ax.legend(fontsize=7)
    ax.set_xlabel("sqrt(dh)  [sqrt(mm)]"); ax.set_ylabel("Q [L/min]")
    ax.set_title("Calibration: Q against sqrt(dh)", fontsize=9)
    ax.grid(True, alpha=0.3); ax.tick_params(labelsize=8)
    figure.tight_layout()
