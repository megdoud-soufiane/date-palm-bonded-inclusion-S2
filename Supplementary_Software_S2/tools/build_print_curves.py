"""Print artwork for the six quantitative charts in the text and two in the supplement."""
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from build_quantitative_figures import ASSETS, data, line, linear, logscale, new


INK = "#17222F"
GRID = "#D5DBDF"
BLUE = "#174B91"
RUST = "#A03C13"
TEAL = "#006C5D"
FONT_DIRS = [Path("C:/Windows/Fonts"), Path("/usr/share/fonts/truetype/dejavu")]
if "DEJAVU_FONT_DIR" in os.environ:
    FONT_DIRS.insert(0, Path(os.environ["DEJAVU_FONT_DIR"]))
for face, filename in [("Print", "DejaVuSans.ttf"), ("PrintBold", "DejaVuSans-Bold.ttf")]:
    font_file = next(d / filename for d in FONT_DIRS if (d / filename).is_file())
    font = TTFont(face, str(font_file))
    assert all(ord(ch) in font.face.charToGlyph for ch in "ₘ→°’")
    pdfmetrics.registerFont(font)


@dataclass(frozen=True)
class Series:
    color: str
    symbol: str
    dash: tuple = ()
    hollow: bool = False


X = Series(BLUE, "circle")
Y = Series(RUST, "diamond", (6, 2.7), True)
FORCE = Series(TEAL, "triangle", (7, 2, 1.4, 2))
SQUARE = Series(BLUE, "square", (4, 2.5), True)
RED = Series(RUST, "circle")
DEPTHS = [("edge", RED), ("s06", SQUARE), ("mid", FORCE)]
MESHES = ("M28Z10", "M28Z14E", "M28Z18E")


def label(c, x, y, text, size=9.1, align="left", bold=False, color=INK):
    c.setFont("PrintBold" if bold else "Print", size)
    c.setFillColor(HexColor(color))
    draw = {"left": c.drawString, "right": c.drawRightString, "center": c.drawCentredString}
    draw[align](x, y, text)


def vertical(c, x, y, text):
    c.saveState()
    c.translate(x, y)
    c.rotate(90)
    label(c, 0, 0, text, 9.7, "center", True)
    c.restoreState()


def symbol(c, x, y, style, r=2.65):
    c.setDash([])
    c.setStrokeColor(HexColor(style.color))
    c.setFillColor(white if style.hollow else HexColor(style.color))
    c.setLineWidth(1.15)
    if style.symbol == "circle":
        c.circle(x, y, r, fill=1)
    elif style.symbol == "square":
        c.rect(x-r, y-r, 2*r, 2*r, fill=1)
    else:
        verts = ([(0, 1.25), (1.12, 0), (0, -1.25), (-1.12, 0)]
                 if style.symbol == "diamond" else [(0, 1.2), (1.14, -.82), (-1.14, -.82)])
        p = c.beginPath()
        for i, (dx, dy) in enumerate(verts):
            cmd = p.moveTo if i == 0 else p.lineTo
            cmd(x + r*dx, y + r*dy)
        p.close()
        c.drawPath(p, stroke=1, fill=1)


def key(c, x, y, style, name, show_line=True, size=9.2):
    if show_line:
        line(c, [(x, y), (x+20, y)], style.color, 1.72, style.dash)
    symbol(c, x+10, y, style)
    label(c, x+24, y-3, name, size)


def save(c, stem):
    c.showPage()
    c.save()
    subprocess.run(["pdftoppm", "-r", "600", "-png", "-singlefile",
                    str(ASSETS / (stem+".pdf")), str(ASSETS / stem)], check=True)


def axes(c, left, right, bottom, top, y_range, ticks, show_y=True):
    def fy(v):
        return linear(v, y_range, (bottom, top))
    for val, name in ticks:
        y = fy(val)
        line(c, [(left, y), (right, y)], GRID, .52)
        line(c, [(left-3.2, y), (left, y)], INK, 1.0)
        if show_y:
            label(c, left-5.5, y-3, name, 9, "right")
    line(c, [(left, top), (left, bottom), (right, bottom)], INK, 1.3)
    return fy


def tick(c, x, bottom, name):
    line(c, [(x, bottom), (x, bottom-3.7)], INK, 1.05)
    label(c, x, bottom-14, name, 9, "center")


def draw_series(c, coords, style, marked=None):
    line(c, coords, style.color, 1.65, style.dash)
    for x, y in coords if marked is None else marked:
        symbol(c, x, y, style)


def row_ticks(vals):
    return [(v, f"{v:g}") for v in vals]


RATIO_TICKS = [(0.02, "0.02"), (.1, "0.1"), (1, "1"), (10, "10"), (50, "50")]
MODULUS_TICKS = [(.1, "0.1"), (.2, "0.2"), (.5, "0.5"), (1, "1"),
                 (2, "2"), (5, "5"), (10, "10"), (20, "20"), (70, "70")]


def axial(supplement=False):
    rows = data("Stress_Concentration_Modulus_Ratio_Data.csv")
    assert len(rows) == 16
    stem = "stiffness-dimensional" if supplement else "axial"
    c = new(stem, 195 if supplement else 178)
    base, top = (48, 152) if supplement else (37, 137)
    fy = axes(c, 40, 99, base, top, (.8, 4.5), row_ticks([1, 2, 3, 4]))
    left, right = 124, 446
    axes(c, left, right, base, top, (.8, 4.5), row_ticks([1, 2, 3, 4]), False)
    vertical(c, 11, (top+base)/2, "Axial concentration, Kₘ")
    label(c, 40, top+6, "(a) Open hole", 9.9, bold=True)
    label(c, left, top+6, "(b) Bonded plugs", 9.9, bold=True)
    key(c, 66, top+29, X, "X   Fibre-parallel")
    key(c, 240, top+29, Y, "Y   Fibre-transverse")
    lim = (.078, 91) if supplement else (.017, 66)
    fx = lambda v: logscale(v, lim, (left, right))
    for v, name in MODULUS_TICKS if supplement else RATIO_TICKS:
        tick(c, fx(v), base, name)
    if not supplement:
        line(c, [(fx(1), base+1), (fx(1), top)], "#7B8790", .85, (2.2, 2.2))
    for axis, style, ctrl_x in [("X", X, 55), ("Y", Y, 83)]:
        control = next(r for r in rows if r["case"] == "H_"+axis)
        tick(c, ctrl_x, base, axis)
        symbol(c, ctrl_x, fy(float(control["Km"])), style)
        group = sorted((r for r in rows if r["case"].endswith(axis) and r["Ep_MPa"]),
                       key=lambda r: float(r["Ep_MPa"]))
        assert len(group) == 7
        pts = [(fx(float(r["Ep_MPa"])/1000 if supplement else float(r["ratio"])),
                fy(float(r["Km"]))) for r in group]
        draw_series(c, pts, style)
    xtext = ("Plug Young’s modulus (GPa, log scale)" if supplement else
             "Plug-to-plate axial modulus ratio (log scale)")
    label(c, (left+right)/2, base-31, xtext, 10, "center", True)
    if supplement:
        controls = {r["case"][-1]: float(r["Km"]) for r in rows if not r["Ep_MPa"]}
        lowest = {axis: min(float(r["Km"]) for r in rows if r["Ep_MPa"] and r["case"].endswith(axis))
                  for axis in "XY"}
        label(c, 228, 2, f"Open hole:  X  {controls['X']:.4f}     Y  {controls['Y']:.4f}     |     "
              f"Lowest sampled:  X  {lowest['X']:.4f}     Y  {lowest['Y']:.4f}", 9, "center")
    else:
        # The two matched-modulus cases almost coincide. Keep their true positions
        # and draw the parallel case inside the open transverse diamond.
        matched_x = next(r for r in rows if r["case"].endswith("_X") and float(r["ratio"]) == 1)
        symbol(c, fx(1), fy(float(matched_x["Km"])), X, 1.05)
    save(c, stem)


def hoop():
    rows = data("Interface_Hoop_Stress_at_90deg.csv")
    stem = "hoop90"
    c = new(stem, 215)
    left, right, base, top = 48, 443, 39, 176
    fy = axes(c, left, right, base, top, (0, 4.15), row_ticks([0, 1, 2, 3, 4]))
    fx = lambda e: logscale(e, (.081, 86), (left, right))
    for v, name in MODULUS_TICKS:
        tick(c, fx(v), base, name)
    for axis, style in [("X", X), ("Y", Y)]:
        group = sorted((r for r in rows if r["fibre_orientation"] == axis), key=lambda r: float(r["Ep_GPa"]))
        assert len(group) == 7 and all(float(r["theta_deg"]) == 90 and float(r["z_mm"]) == 0 for r in group)
        draw_series(c, [(fx(float(r["Ep_GPa"])), fy(float(r["sigma_hoop_over_sigma_nom"]))) for r in group], style)
    key(c, 59, 198, X, "X   Fibre-parallel")
    key(c, 250, 198, Y, "Y   Fibre-transverse")
    vertical(c, 15, (top+base)/2, "Hoop / nominal stress at 90°")
    label(c, (left+right)/2, 7, "Plug Young’s modulus (GPa, log scale)", 10, "center", True)
    save(c, stem)


def benchmark():
    rows = data("Benchmark_Summary.csv")
    stem = "benchmark"
    c = new(stem, 181)
    fe, theory = Series(BLUE, "circle", hollow=True), Series(RUST, "diamond")
    key(c, 52, 169, fe, "Finite plate, FE", False)
    key(c, 226, 169, theory, "Infinite plate, analytical", False)
    base, top = 36, 135
    vertical(c, 10, (base+top)/2, "Hoop / nominal stress")
    for i, axis in enumerate("XY"):
        left, right = 31+217*i, 224+217*i
        fy = axes(c, left, right, base, top, (0, 4.52), row_ticks([0, 1, 2, 3, 4]))
        split = left + 31
        line(c, [(split, base+1), (split, top)], "#75828D", .85, (2, 2))
        fx = lambda v: logscale(v, (.016, 74), (split+7, right))
        tick(c, left+13, base, "Hole")
        for v, name in RATIO_TICKS:
            tick(c, fx(v), base, name)
        control = next(r for r in rows if r["case"] == "H_"+axis)
        group = [r for r in rows if r["axis"] == axis and float(r["ratio"])>0]
        assert len(group) == 7
        pairs = [(left+13, float(control["abaqus_at_90"]), float(control["analytical_at_90"]))]
        pairs.extend((fx(float(r["ratio"])), float(r["abaqus_nodal_max"]), float(r["analytical_max"])) for r in group)
        for x, val_fe, val_th in pairs:
            symbol(c, x, fy(val_fe), fe, 3.35)
            symbol(c, x, fy(val_th), theory, 1.42)
        label(c, left, 145, "(a) X, fibre-parallel" if axis == "X" else "(b) Y, fibre-transverse", 10, bold=True)
        stiff = max(group, key=lambda r: float(r["Ep_GPa"]))
        label(c, right-2, 123, "70 GPa plug", 9.1, "right", True)
        label(c, right-2, 111, f"FE  {float(stiff['abaqus_nodal_max']):.4f}", 8.7, "right", color=BLUE)
        label(c, right-2, 100, f"Analytical  {float(stiff['analytical_max']):.4f}", 8.7, "right", color=RUST)
    label(c, 233, 5, "Plug-to-plate axial modulus ratio (log scale for plugs)", 9.8, "center", True)
    save(c, stem)


def convergence():
    rows = {(r["coarse"], r["fine"]): float(r["Km_change_percent"])
            for r in data("Followup_changes.csv") if r["case"] == "P139_Y"}
    checks = [("M24Z6", "M28Z6", "0.50 mm"), ("M28Z10", "M32Z10", "0.30 mm"),
              ("M28Z6", "M28Z10", "0.50 → 0.30"), ("M28Z10", "M28Z14E", "0.30 → 0.10"),
              ("M28Z14E", "M28Z18E", "0.10 → 0.06")]
    assert set(rows) == {(a, b) for a, b, _ in checks}
    stem = "p139-convergence"
    c = new(stem, 177)
    left, right, base = 210, 439, 34
    fx = lambda v: logscale(v, (1e-5, .1), (left, right))
    for v, lab in [(1e-5, "0.00001"), (1e-4, "0.0001"), (.001, "0.001"), (.01, "0.01"), (.1, "0.1")]:
        x = fx(v)
        line(c, [(x, base), (x, 140)], GRID, .65)
        tick(c, x, base, lab)
    line(c, [(left, base), (right, base)], INK, 1.3)
    label(c, 3, 145, "Mesh pair", 9.5, bold=True)
    label(c, 125, 145, "Outer layer (mm)", 9.05, bold=True)
    key(c, 207, 164, X, "In-plane", False)
    key(c, 305, 164, Y, "Through-thickness", False)
    line(c, [(4, 99), (444, 99)], GRID, .7)
    for i, ((a, b, outer), y) in enumerate(zip(checks, [128, 110, 86, 66, 46])):
        label(c, 3, y-3, f"{a} → {b}", 8.9)
        label(c, 125, y-3, outer.replace(" mm", ""), 9.0)
        value = rows[a, b]
        x = fx(value)
        style = X if i<2 else Y
        symbol(c, x, y, style, 3.15)
        near_right = x>right-33
        number = f"{value:.3g}" if value >= .001 else f"{value*100000:.2f} × 10⁻⁵"
        label(c, x-7 if near_right else x+7, y+2.7, number,
              8.8, "right" if near_right else "left", color=style.color)
    label(c, 305, 3, "Absolute change in Kₘ (% of finer value, log scale)", 9.7, "center", True)
    save(c, stem)


def refinement_rows():
    lookup = {(r["case"], r["mesh"]): r for r in data("Followup_metrics.csv")}
    return {case: [lookup[case, mesh] for mesh in MESHES] for case in ("P139_Y", "P01_X", "P70_Y")}


def layer_ticks(c, left, right, bottom):
    def fx(v):
        return linear(v, (.312, .048), (left, right))
    for v in [.30, .10, .06]:
        tick(c, fx(v), bottom, f"{v:.2f}")
    return fx


def edges():
    rows = refinement_rows()
    stem = "edge-refinement"
    c = new(stem, 180)
    series = [("P139_Y", FORCE), ("P01_X", SQUARE), ("P70_Y", RED)]
    for x, (case, style) in zip([62, 195, 325], series):
        key(c, x, 170, style, case)
    base, top = 37, 132
    for i, (metric, title, ymax, vals) in enumerate([
        ("normal", "(a) Normal traction", 3.5, [0, 1, 2, 3]),
        ("shear", "(b) Shear magnitude", 1.6, [0, .4, .8, 1.2, 1.6])]):
        left, right = 40+219*i, 222+219*i
        fy = axes(c, left, right, base, top, (0, ymax), row_ticks(vals))
        fx = layer_ticks(c, left, right, base)
        label(c, left, 143, title, 10, bold=True)
        for case, style in series:
            draw_series(c, [(fx(float(r["edge_layer_mm"])), fy(float(r["avg_edge_"+metric]))) for r in rows[case]], style)
    vertical(c, 11, (base+top)/2, "Edge peak (MPa)")
    label(c, 230, 6, "Outermost layer thickness (mm)", 10, "center", True)
    save(c, stem)


def patches():
    stem = "patch-shear-profiles"
    c = new(stem, 180)
    methods = [("radial_matrix_shear_mean", RED, "Composite projection"),
               ("radial_plug_shear_mean", SQUARE, "Plug projection"),
               ("nodal_matrix_shear_mean", FORCE, "Nodal force recovery")]
    for x, (_, style, title) in zip([10, 174, 306], methods):
        key(c, x, 169, style, title, size=8.9)
    base, top = 36, 133
    for i, (case, ymax, yt) in enumerate([("P01_X", .20, [0, .05, .10, .15, .20]),
                                          ("P70_Y", .90, [0, .2, .4, .6, .8])]):
        left, right = 43+222*i, 218+222*i
        fy = axes(c, left, right, base, top, (0, ymax), [(v, f"{v:.2f}") for v in yt])
        fx = lambda v: linear(v, (0, 90), (left, right))
        for v in (0, 30, 60, 90):
            tick(c, fx(v), base, str(v))
        label(c, left, 143, ("(a) " if i==0 else "(b) ")+case+" / J1", 10, bold=True)
        group = sorted((r for r in data("J1_M32Z18E_"+case+"_top_profiles.csv") if 0<=float(r["theta_deg"])<=90),
                       key=lambda r: float(r["theta_deg"]))
        assert [float(r["theta_deg"]) for r in group] == [k/2 for k in range(181)]
        for j, (col, style, _) in enumerate(methods):
            pts = [(fx(float(r["theta_deg"])), fy(float(r[col]))) for r in group]
            draw_series(c, pts, style, pts[9+12*j::49])
    vertical(c, 10, (base+top)/2, "Mean shear (MPa)")
    label(c, 230, 5, "Patch centre angle (degrees)", 10, "center", True)
    save(c, stem)


def depth_comparison():
    rows = refinement_rows()
    stem = "edge-three-locations"
    c = new(stem, 340)
    for x, (name, style) in zip([5, 125, 322], DEPTHS):
        key(c, x, 328, style, {"edge":"Free edge", "s06":"0.60 mm from free face", "mid":"Midplane"}[name])
    limits = {"P139_Y": [(1.027, 1.035, [1.028, 1.031, 1.034]), (.460, .464, [.460, .462, .464])],
              "P01_X": [(.075, .209, [.08, .12, .16, .20]), (.043, .091, [.05, .07, .09])],
              "P70_Y": [(1.32, 3.28, [1.4, 2.0, 2.6, 3.2]), (.61, 1.56, [.7, 1.1, 1.5])]}
    for i, (case, group) in enumerate(rows.items()):
        base = 237 - i*96
        top = base+62
        for j, metric in enumerate(("normal", "shear")):
            left, right = 47+221*j, 218+221*j
            lo, hi, yt = limits[case][j]
            fy = axes(c, left, right, base, top, (lo, hi), row_ticks(yt))
            fx = layer_ticks(c, left, right, base)
            label(c, left, top+5, f"({chr(97+2*i+j)}) {case}  /  {metric}", 9.5, bold=True)
            for location, style in DEPTHS:
                values = [float(r[f"avg_{location}_{metric}"]) for r in group]
                assert all(lo <= val <= hi for val in values), (case, metric, location, values)
                draw_series(c, [(fx(float(r["edge_layer_mm"])), fy(val)) for r, val in zip(group, values)], style)
    vertical(c, 9, 170, "Traction peak (MPa)")
    label(c, 228, 14, "Outermost layer thickness (mm)", 10, "center", True)
    save(c, stem)


if __name__ == "__main__":
    axial()
    hoop()
    benchmark()
    convergence()
    edges()
    patches()
    axial(supplement=True)
    depth_comparison()
