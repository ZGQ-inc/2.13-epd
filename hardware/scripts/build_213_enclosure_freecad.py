#!/usr/bin/env freecadcmd
"""
build_213_enclosure_freecad.py
FreeCAD 1.1 OpenCASCADE B-rep generator for the 2.13" e-ink wearable/badge snap-fit enclosure.

Generates 6 watertight binary STL models + STEP assemblies in hardware/3d_models/:
  2 Front Housings (screwless snap-fit, zero acrylic window, 0.55mm protective screen lip):
    - case_front_zif.stl     (14.4mm wide FPC bend slot with 1.9mm bend radius space)
    - case_front_solder.stl  (21.4mm wide FPC bend slot with 1.9mm bend radius space)
  2 Back Covers (interchangeable snap-fit onto either Front Housing = 4 configurations):
    - case_back_standard.stl (303040 400mAh LiPo, 10.85mm total stacked thickness)
    - case_back_longlife.stl (603040 800mAh LiPo, 13.85mm total stacked thickness, <14mm ESL ref)
  Captive Side Controls & Lanyard Pin:
    - switch_cap_slim.stl    (SW1 power slider cap)
    - button_cap_func.stl    (SW2 / SW3 tactile caps - print x2)
    - lanyard_pin.stl        (Flush captive hourglass spool pin for top-left lanyard slot)

Run with: "C:\\Program Files\\FreeCAD 1.1\\bin\\freecadcmd.exe" build_213_enclosure_freecad.py
"""

import math
import os
import FreeCAD
import Part
import MeshPart

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "hardware", "3d_models")
os.makedirs(OUT_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Shared Precision Coordinate Frame (Origin = X_c = 31.7 - X_k, Y_c = 15.3 - Y_k, Z_c = B.Cu)
# ---------------------------------------------------------------------------
# Outer Enclosure Profile (Slim bezel: 69.80 x 35.10 mm, 1.00 mm front lip over J1 Type-C mouth at +16.55)
OUT_X1, OUT_X2 = -35.80, 34.00  # 69.80 mm wide
OUT_Y1, OUT_Y2 = -17.55, 17.55  # 35.10 mm tall (exact 1.00mm over J1 mouth at Y_c=+16.55!)
OUT_R = 3.20

# Z Stack Planes (B.Cu = 0.00)
Z_FRONT_FACE = 2.00     # Front face (+Z)
Z_GLASS_TOP  = 1.45     # Bottom of 0.55mm protective front lip / Top of glass
Z_PCB_TOP    = 0.00     # B.Cu plane
Z_SPLIT      = -0.80    # F.Cu plane & snap seam line

# Screen & Viewing Window (Centered on 48.2x23.2mm AA at (-2.0, 0.0))
WIN_X1, WIN_X2 = -26.40, 22.40   # 48.8 mm (tight 0.30 mm bezel tolerance)
WIN_Y1, WIN_Y2 = -11.90, 11.90   # 23.8 mm
SCR_X1, SCR_X2 = -29.35, 30.40   # 59.75 mm pocket (59.3mm glass +0.45 tol)
SCR_Y1, SCR_Y2 = -14.80, 14.80   # 29.60 mm pocket (29.2mm glass +0.40 tol)

# PCB Recess Pocket (65.0 x 30.6 mm + 0.25mm clearance per side)
PCB_X1, PCB_X2 = -33.55, 31.95
PCB_Y1, PCB_Y2 = -15.55, 15.55

# Top Wall Controls (X_c = 31.7 - X_k)
SW1_X = 31.7 - 18.5  # +13.20
SW2_X = 31.7 - 27.5  # +4.20
J1_X  = 31.7 - 37.0  # -5.30
SW3_X = 31.7 - 46.5  # -14.80

# Left Bezel Front Sensors (B.Cu facing Front +Z at X_c = -30.50, thermally isolated from F.Cu C6)
LED_X,   LED_Y   = -30.50,  3.10
OPT_X,   OPT_Y   = -30.50, -2.90
SHT40_X, SHT40_Y = -30.50, -8.50


def rrect_wire(x1: float, y1: float, x2: float, y2: float, r: float, z: float = 0.0) -> Part.Wire:
    """Create a closed XY rounded rectangle wire at height z without risky tangent fillets."""
    r = max(0.05, min(r, 0.48 * min(x2 - x1, y2 - y1)))
    k = r * (1.0 - math.sqrt(0.5))
    edges = [
        Part.makeLine(FreeCAD.Vector(x1 + r, y1, z), FreeCAD.Vector(x2 - r, y1, z)),
        Part.Arc(FreeCAD.Vector(x2 - r, y1, z), FreeCAD.Vector(x2 - k, y1 + k, z), FreeCAD.Vector(x2, y1 + r, z)).toShape(),
        Part.makeLine(FreeCAD.Vector(x2, y1 + r, z), FreeCAD.Vector(x2, y2 - r, z)),
        Part.Arc(FreeCAD.Vector(x2, y2 - r, z), FreeCAD.Vector(x2 - k, y2 - k, z), FreeCAD.Vector(x2 - r, y2, z)).toShape(),
        Part.makeLine(FreeCAD.Vector(x2 - r, y2, z), FreeCAD.Vector(x1 + r, y2, z)),
        Part.Arc(FreeCAD.Vector(x1 + r, y2, z), FreeCAD.Vector(x1 + k, y2 - k, z), FreeCAD.Vector(x1, y2 - r, z)).toShape(),
        Part.makeLine(FreeCAD.Vector(x1, y2 - r, z), FreeCAD.Vector(x1, y1 + r, z)),
        Part.Arc(FreeCAD.Vector(x1, y1 + r, z), FreeCAD.Vector(x1 + k, y1 + k, z), FreeCAD.Vector(x1 + r, y1, z)).toShape(),
    ]
    return Part.Wire(edges)


def rrect_prism(x1: float, y1: float, x2: float, y2: float, r: float, z1: float, z2: float) -> Part.Shape:
    w = rrect_wire(x1, y1, x2, y2, r, z1)
    f = Part.Face(w)
    return f.extrude(FreeCAD.Vector(0, 0, z2 - z1))


def frustum_rrect(x1: float, y1: float, x2: float, y2: float, r: float, z1: float, z2: float, expand_top: float) -> Part.Shape:
    """Create a chamfered/tapered rounded-rect prism for sloped viewing apertures or snap barbs."""
    w1 = rrect_wire(x1, y1, x2, y2, r, z1)
    w2 = rrect_wire(x1 - expand_top, y1 - expand_top, x2 + expand_top, y2 + expand_top, max(0.2, r + expand_top), z2)
    return Part.makeLoft([w1, w2], True)


def cyl_z(x: float, y: float, r: float, z1: float, z2: float) -> Part.Shape:
    return Part.makeCylinder(r, abs(z2 - z1), FreeCAD.Vector(x, y, min(z1, z2)), FreeCAD.Vector(0, 0, 1))


def stadium_xz_wire(xc: float, y: float, zc: float, w: float, h: float) -> Part.Wire:
    """Create a true rounded-end stadium/pill wire in the XZ plane (semicircles of r=h/2 at both X ends)."""
    r = min(h * 0.499, w * 0.48)
    dx = w * 0.5 - r
    edges = [
        Part.makeLine(FreeCAD.Vector(xc - dx, y, zc - r), FreeCAD.Vector(xc + dx, y, zc - r)),
        Part.Arc(FreeCAD.Vector(xc + dx, y, zc - r), FreeCAD.Vector(xc + dx + r, y, zc), FreeCAD.Vector(xc + dx, y, zc + r)).toShape(),
        Part.makeLine(FreeCAD.Vector(xc + dx, y, zc + r), FreeCAD.Vector(xc - dx, y, zc + r)),
        Part.Arc(FreeCAD.Vector(xc - dx, y, zc + r), FreeCAD.Vector(xc - dx - r, y, zc), FreeCAD.Vector(xc - dx, y, zc - r)).toShape(),
    ]
    return Part.Wire(edges)


def stadium_y_prism(xc: float, y1: float, y2: float, zc: float, w: float, h: float) -> Part.Shape:
    """Extrude an XZ stadium/pill profile cleanly along +Y from y1 to y2 (true rounded port opening!)."""
    w1 = stadium_xz_wire(xc, y1, zc, w, h)
    return Part.Face(w1).extrude(FreeCAD.Vector(0, y2 - y1, 0))


def stadium_y_loft(xc: float, y1: float, y2: float, zc: float, w1: float, h1: float, w2: float, h2: float) -> Part.Shape:
    """Tapered/chamfered stadium loft along +Y for cable plug lead-in bezel."""
    return Part.makeLoft([stadium_xz_wire(xc, y1, zc, w1, h1), stadium_xz_wire(xc, y2, zc, w2, h2)], True)


def stadium_yz_wire(x: float, yc: float, zc: float, dy: float, dz: float) -> Part.Wire:
    """Create a closed rounded-pill/octagon-free stadium wire in the YZ plane at X=x."""
    r = min(dy, dz) * 0.48
    hy = dy * 0.5 - r
    hz = dz * 0.5 - r
    # Rounded rectangle in YZ using 4 corner arcs
    if abs(hy) < 1e-4 and abs(hz) < 1e-4:
        return Part.Wire(Part.makeCircle(r, FreeCAD.Vector(x, yc, zc), FreeCAD.Vector(1, 0, 0)))
    k = r * (1.0 - math.sqrt(0.5))
    pts_edges = [
        Part.makeLine(FreeCAD.Vector(x, yc - hy, zc - r - hz), FreeCAD.Vector(x, yc + hy, zc - r - hz)),
        Part.Arc(FreeCAD.Vector(x, yc + hy, zc - r - hz), FreeCAD.Vector(x, yc + hy + r - k, zc - hz - r + k), FreeCAD.Vector(x, yc + hy + r, zc - hz)).toShape(),
        Part.makeLine(FreeCAD.Vector(x, yc + hy + r, zc - hz), FreeCAD.Vector(x, yc + hy + r, zc + hz)),
        Part.Arc(FreeCAD.Vector(x, yc + hy + r, zc + hz), FreeCAD.Vector(x, yc + hy + r - k, zc + hz + r - k), FreeCAD.Vector(x, yc + hy, zc + hz + r)).toShape(),
        Part.makeLine(FreeCAD.Vector(x, yc + hy, zc + hz + r), FreeCAD.Vector(x, yc - hy, zc + hz + r)),
        Part.Arc(FreeCAD.Vector(x, yc - hy, zc + hz + r), FreeCAD.Vector(x, yc - hy - r + k, zc + hz + r - k), FreeCAD.Vector(x, yc - hy - r, zc + hz)).toShape(),
        Part.makeLine(FreeCAD.Vector(x, yc - hy - r, zc + hz), FreeCAD.Vector(x, yc - hy - r, zc - hz)),
        Part.Arc(FreeCAD.Vector(x, yc - hy - r, zc - hz), FreeCAD.Vector(x, yc - hy - r + k, zc - hz - r + k), FreeCAD.Vector(x, yc - hy, zc - r - hz)).toShape(),
    ]
    return Part.Wire(pts_edges)


def export_stl(shape: Part.Shape, name: str):
    stl_path = os.path.join(OUT_DIR, f"{name}.stl")
    step_path = os.path.join(OUT_DIR, f"{name}.step")
    shape = shape.removeSplitter()
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.03, AngularDeflection=0.15, Relative=False)
    mesh.write(stl_path)
    shape.exportStep(step_path)
    print(f"Exported {name}: vol={shape.Volume:.1f} mm^3, watertight={mesh.isSolid()}, facets={mesh.CountFacets}")


# Snap-fit placement specs: (axis='H' top/bot | 'V' left/right, center_along, side_sign, span_len)
# Carefully avoid Top switches (X in [-17.2..+16.9]), Flush Lanyard (X in [-30.0..-22.5]), Bottom J_NFC (X in [-6..0]), Left ANT1/optics, Right FPC slot!
LANYARD_X = -26.20
SNAP_SPECS = [
    ("H", -20.0, +1, 3.8),   # Top-Left (between SW3 and flush top-left lanyard cradle)
    ("H", +24.5, +1, 6.5),   # Top-Right
    ("H", -20.0, -1, 7.0),   # Bottom-Left
    ("H", +19.5, -1, 7.0),   # Bottom-Right
    ("V", -9.5,  -1, 5.5),   # Left-Lower (below OPT3001)
    ("V", +12.5, +1, 3.0),   # Right-Top corner (strictly above FPC slot & on solid PCB corner lug)
]


def build_front_housing(variant: str) -> Part.Shape:
    assert variant in ("zif", "solder")
    # 1. Outer blank [Z = -0.80 .. +2.00]
    body = rrect_prism(OUT_X1, OUT_Y1, OUT_X2, OUT_Y2, OUT_R, Z_SPLIT, Z_FRONT_FACE)

    # Outer front face perimeter chamfer
    try:
        top_edges = [e for e in body.Edges if abs(e.CenterOfMass.z - Z_FRONT_FACE) < 0.05]
        body = body.makeChamfer(0.45, top_edges)
    except Exception:
        pass

    cuts = []
    # 2. Chamfered viewing window (48.8x23.8 at glass_top, expanding +0.45mm to front face)
    cuts.append(frustum_rrect(WIN_X1, WIN_Y1, WIN_X2, WIN_Y2, 0.65, Z_GLASS_TOP - 0.1, Z_FRONT_FACE + 0.1, 0.45))

    # 3. Screen + NFC + Ferrite Pocket (Z = 0.00 .. +1.45)
    cuts.append(rrect_prism(SCR_X1, SCR_Y1, SCR_X2, SCR_Y2, 0.4, Z_PCB_TOP - 0.05, Z_GLASS_TOP))

    # 4. Left Wing B.Cu Component Clearance (SK6805, OPT3001, C30, C34) + Front Optical Windows
    cuts.append(rrect_prism(PCB_X1, PCB_Y1, SCR_X1 + 0.2, PCB_Y2, 0.4, Z_PCB_TOP - 0.05, 1.05))
    # RGB LED window & diffuser recess (r=1.00 leaves 0.15mm solid web to SCR_X1=-29.35)
    cuts.append(cyl_z(LED_X, LED_Y, 1.00, 0.90, 1.45))
    cuts.append(cyl_z(LED_X, LED_Y, 0.65, 0.90, Z_FRONT_FACE + 0.1))
    # OPT3001 Ambient Lux aperture (r=1.05 leaves 0.10mm solid clearance to SCR_X1=-29.35)
    cuts.append(cyl_z(OPT_X, OPT_Y, 1.05, 0.90, 1.45))
    cuts.append(cyl_z(OPT_X, OPT_Y, 0.75, 0.90, Z_FRONT_FACE + 0.1))
    # SHT40 Front Breathable Vent Aperture (r=1.05 inner pocket -> r=0.80 front air hole, isolated from rear C6 heat)
    cuts.append(cyl_z(SHT40_X, SHT40_Y, 1.05, 0.90, 1.45))
    cuts.append(cyl_z(SHT40_X, SHT40_Y, 0.80, 0.90, Z_FRONT_FACE + 0.1))

    # 5. Screen-Back NFC FPC Tail Fold Relief at PCB notch (X_c in [-5.8, -0.8], Y_c in [-14.4, -12.8])
    cuts.append(rrect_prism(-5.8, -14.4, -0.8, -12.8, 0.2, Z_PCB_TOP - 0.05, 0.50))

    # 6. EPD FPC Right Bend Zone Clearance (1.9mm bend space X_c = +30.20 .. +32.15, Z = -0.80 .. +1.45)
    fpc_half_w = 7.2 if variant == "zif" else 10.7  # 14.4mm ZIF / 21.4mm Solder
    cuts.append(rrect_prism(30.15, -fpc_half_w, 32.15, fpc_half_w, 0.4, Z_SPLIT - 0.05, Z_GLASS_TOP))

    # 7. Main PCB Tray Recess (Z = -0.80 .. 0.00)
    cuts.append(rrect_prism(PCB_X1, PCB_Y1, PCB_X2, PCB_Y2, 1.6, Z_SPLIT - 0.05, Z_PCB_TOP + 0.02))

    # 7b. Tight XZ Stadium Pill Type-C Relief in Front Housing:
    # TYPE-C-31-M-12 sits at Y_c = +15.30..+16.55 (overhang 1.25mm, leaving 1.00mm outer wall 16.55..17.55!).
    # Metal shell (8.94x3.20mm) spans Z=-4.00..-0.80 -> centered Z_c=-2.40. True 9.30x3.52mm pill (r=1.76mm)!
    cuts.append(stadium_y_prism(J1_X, 15.20, 17.65, -2.40, 9.30, 3.52))
    cuts.append(stadium_y_loft(J1_X, 17.25, 17.65, -2.40, 9.30, 3.52, 9.80, 4.02))

    # 8. Slimmed Snap-Fit Receiving Channels + Outward Undercut Pockets (matching 17.55 wall!)
    for axis, pos, sign, length in SNAP_SPECS:
        hl = length * 0.5 + 0.25  # +0.25 clearance per end
        if axis == "H":
            # Y_c wall (15.55..17.55): beam in [15.65, 16.30], undercut pocket in [16.15, 16.62], outer wall 0.93mm
            by1, by2 = (15.65, 16.30) if sign > 0 else (-16.30, -15.65)
            uy1, uy2 = (16.15, 16.62) if sign > 0 else (-16.62, -16.15)
            cuts.append(rrect_prism(pos - hl, by1, pos + hl, by2, 0.12, Z_SPLIT - 0.05, 0.80))
            cuts.append(rrect_prism(pos - hl, uy1, pos + hl, uy2, 0.08, 0.05, 0.78))
        elif sign < 0:
            cuts.append(rrect_prism(-34.55, pos - hl, -33.75, pos + hl, 0.15, Z_SPLIT - 0.05, 0.80))
            cuts.append(rrect_prism(-34.85, pos - hl, -34.35, pos + hl, 0.10, 0.05, 0.78))
        else:
            cuts.append(rrect_prism(32.15, pos - hl, 32.85, pos + hl, 0.15, Z_SPLIT - 0.05, 0.80))
            cuts.append(rrect_prism(32.70, pos - hl, 33.15, pos + hl, 0.10, 0.05, 0.78))

    body = body.cut(Part.makeCompound(cuts))
    # Anti-rattle downward clamping ribs pressing on twin flanges of lanyard_pin in outer wall margin (outside PCB_Y2=+15.55)
    clamp_ribs = Part.makeCompound([
        rrect_prism(LANYARD_X - 3.26, 15.58, LANYARD_X - 2.02, 15.90, 0.10, -1.00, Z_SPLIT + 0.10),
        rrect_prism(LANYARD_X + 2.02, 15.58, LANYARD_X + 3.26, 15.90, 0.10, -1.00, Z_SPLIT + 0.10),
    ])
    return body.fuse(clamp_ribs)


def build_back_cover(tier: str) -> Part.Shape:
    assert tier in ("standard", "longlife")
    # Battery height: 303040/303048 = 3.0mm + 0.35mm swell; 603040/603048 = 6.0mm + 0.35mm swell
    bat_h = 3.35 if tier == "standard" else 6.35
    z_bat_floor = -4.15  # Clears Type-C (-4.01) and JST SH1.0 2P (-3.76) cleanly!
    z_back_in = z_bat_floor - bat_h
    z_back_out = z_back_in - 1.45  # 1.45mm structural rear shell (allows 0.50mm deep EPD-side wire trough w/ 0.95mm floor!)

    # 1. Outer solid shell [Z_back_out .. Z_SPLIT (-0.80)]
    shell = rrect_prism(OUT_X1, OUT_Y1, OUT_X2, OUT_Y2, OUT_R, z_back_out, Z_SPLIT)
    try:
        bot_edges = [e for e in shell.Edges if abs(e.CenterOfMass.z - z_back_out) < 0.05]
        shell = shell.makeChamfer(0.55, bot_edges)
    except Exception:
        pass

    # 2. Expanded continuous internal cavity + Dedicated Recessed Battery Wire Channel on EPD-FPC Side (+X_c)
    cav_comp = rrect_prism(PCB_X1 - 0.25, PCB_Y1 - 0.25, PCB_X2 + 0.25, PCB_Y2 + 0.25, 1.4, z_bat_floor, Z_SPLIT + 0.1)
    cav_full_floor = rrect_prism(PCB_X1 - 0.15, PCB_Y1 - 0.15, PCB_X2 + 0.15, PCB_Y2 + 0.15, 1.3, z_back_in, z_bat_floor + 0.1)
    # 6.8mm x 30.1mm recessed wire trench (X_c = +25.20..+32.00) on the EPD-FPC side, aligned with J_BAT (X_c=+25.58, Y_c=-12.40)
    cav_wire_trench = rrect_prism(25.20, PCB_Y1 + 0.20, 32.00, PCB_Y2 - 0.55, 0.65, z_back_in - 0.50, z_back_in + 0.15)
    shell = shell.cut(Part.makeCompound([cav_comp, cav_full_floor, cav_wire_trench]))

    # 2b. Integral Flush Top-Edge Lanyard Anchor Cradle (strictly above z_bat_floor=-4.15, zero intrusion on battery!)
    # Fuse solid cradle boss first at Y_c=[12.50..17.20], X_c=[-30.10..-22.35], Z=[-4.05..-0.90] (0.80mm thick rear pocket walls!)
    cradle_boss = rrect_prism(LANYARD_X - 3.90, 12.50, LANYARD_X + 3.85, 17.20, 0.30, -4.05, -0.90)
    shell = shell.fuse(cradle_boss)

    # 3. Top Wall Snug Control Slots, True Pill Type-C Port & Flush Top-Left Lanyard Port + Captive Pin Cradle
    ctrl_cuts = [
        # SW1 MSK12C02 snug slide slot (center +13.20, travel 2.0mm + 2.55mm neck = 4.80mm window, 1.35mm Z height)
        rrect_prism(SW1_X - 2.40, 15.30, SW1_X + 2.40, 17.75, 0.25, -2.15, Z_SPLIT + 0.1),
        rrect_prism(SW1_X - 3.35, 15.30, SW1_X + 3.35, 16.45, 0.20, -2.30, Z_SPLIT + 0.1),  # Flange guide rail
        # SW2 Snug Pill Button Cutout (center +4.20, 3.50 x 1.30mm window -> only 0.12mm running clearance!)
        rrect_prism(SW2_X - 1.75, 15.30, SW2_X + 1.75, 17.75, 0.35, -2.10, Z_SPLIT + 0.1),
        rrect_prism(SW2_X - 2.40, 15.30, SW2_X + 2.40, 16.30, 0.20, -2.25, Z_SPLIT + 0.1),  # Flange pocket
        # J1 HRO TYPE-C-31-M-12 TRUE ROUNDED PILL OPENING (1.00mm wall over J1 mouth +16.55 -> +17.55!)
        stadium_y_prism(J1_X, 15.20, 17.65, -2.40, 9.30, 3.52),
        stadium_y_loft(J1_X, 17.25, 17.65, -2.40, 9.30, 3.52, 9.80, 4.02),
        # SW3 Snug Pill Button Cutout (center -14.80, 3.50 x 1.30mm window)
        rrect_prism(SW3_X - 1.75, 15.30, SW3_X + 1.75, 17.75, 0.35, -2.10, Z_SPLIT + 0.1),
        rrect_prism(SW3_X - 2.40, 15.30, SW3_X + 2.40, 16.30, 0.20, -2.25, Z_SPLIT + 0.1),
        # Flush Top-Edge Lanyard Stadium Aperture (centered X_c=-26.20, Z_c=-2.40 aligned w/ Type-C, zero external protrusion!)
        stadium_y_prism(LANYARD_X, 15.65, 17.65, -2.40, 3.80, 2.10),
        stadium_y_loft(LANYARD_X, 17.15, 17.65, -2.40, 3.80, 2.10, 4.30, 2.60),
        # Twin flange seats (0.07mm fit in X/Y around lanyard_pin 6.56x2.48x2.68mm flanges; Z=-3.70 floor)
        rrect_prism(LANYARD_X - 3.35, 13.30, LANYARD_X - 1.93, 15.96, 0.22, -3.70, Z_SPLIT + 0.1),
        rrect_prism(LANYARD_X + 1.93, 13.30, LANYARD_X + 3.35, 15.96, 0.22, -3.70, Z_SPLIT + 0.1),
        # Center cord-wrap clearance well between flanges (gives >=0.95mm clearance around spool waist)
        rrect_prism(LANYARD_X - 2.02, 12.35, LANYARD_X + 2.02, 16.05, 0.35, -3.95, Z_SPLIT + 0.1),
        # Fingernail pry notch on Bottom Center-Right seam edge (17.55)
        rrect_prism(7.5, -17.70, 12.5, -16.55, 0.3, -1.65, Z_SPLIT + 0.1),
    ]
    shell = shell.cut(Part.makeCompound(ctrl_cuts))

    # 4. Snap Retention Nibs (pre-clicks lanyard_pin firmly during assembly), ANT1 Ridge, Wire Guide Rib & 6 Snap Beams
    additions = [
        # Pre-assembly snap retention nibs on flange outer seat walls (0.18mm interference hold at Z=-1.85..-1.45)
        rrect_prism(LANYARD_X - 3.38, 14.15, LANYARD_X - 3.17, 15.10, 0.08, -1.85, -1.45),
        rrect_prism(LANYARD_X + 3.17, 14.15, LANYARD_X + 3.38, 15.10, 0.08, -1.85, -1.45),
        rrect_prism(-25.80, 5.4, -25.00, 12.40, 0.25, z_back_in - 0.1, z_back_in + 0.40),
        rrect_prism(-33.50, 5.4, -25.00, 6.20, 0.25, z_back_in - 0.1, z_back_in + 0.40),
        rrect_prism(24.40, -8.50, 25.10, 14.80, 0.25, z_back_in - 0.1, z_back_in + 0.40),
    ]
    for axis, pos, sign, length in SNAP_SPECS:
        hl = length * 0.5
        if axis == "H":
            by1, by2 = (15.72, 16.24) if sign > 0 else (-16.24, -15.72)
            hy1, hy2 = (16.18, 16.52) if sign > 0 else (-16.52, -16.18)
            additions.append(rrect_prism(pos - hl, by1, pos + hl, by2, 0.10, Z_SPLIT - 1.2, 0.65))
            additions.append(rrect_prism(pos - hl, hy1, pos + hl, hy2, 0.06, 0.12, 0.48))
        elif sign < 0:
            additions.append(rrect_prism(-34.45, pos - hl, -33.85, pos + hl, 0.12, Z_SPLIT - 1.2, 0.65))
            additions.append(rrect_prism(-34.75, pos - hl, -34.35, pos + hl, 0.08, 0.12, 0.48))
        else:
            additions.append(rrect_prism(32.22, pos - hl, 32.78, pos + hl, 0.12, Z_SPLIT - 1.2, 0.65))
            additions.append(rrect_prism(32.72, pos - hl, 33.08, pos + hl, 0.08, 0.12, 0.48))

    return shell.fuse(Part.makeCompound(additions))


def build_switch_cap_slim() -> Part.Shape:
    """Zero-rattle captive power slide switch cap for SW1 (MSK12C02, 1.40x1.40mm actuator knob)."""
    # Wall [15.30..17.55]; flange rides in [15.30..16.35]; neck exits through 1.35x4.80mm slot cleanly by 0.85mm
    flange = rrect_prism(-3.15, -0.85, 3.15, 0.25, 0.25, 0.0, 1.18)
    neck = rrect_prism(-1.28, 0.20, 1.28, 2.25, 0.30, 0.04, 1.14)
    cap = flange.fuse(neck)
    # Snug 1.48x1.45mm socket over MSK12C02 1.40x1.40mm slider actuator
    slot = rrect_prism(-0.74, -0.90, 0.74, 0.55, 0.06, 0.18, 1.05)
    return cap.cut(slot)


def build_button_cap_func() -> Part.Shape:
    """Zero-rattle captive tactile keycap for SW2 / SW3 (B3U-3000P at Y_c=+15.75). Print 2 copies."""
    # Back of flange sits flush at Y_c=15.75 against B3U-3000P plunger -> zero axial rattle!
    # 3.26x1.12mm plunger slides cleanly in 3.50x1.30mm outer window (0.12mm side gap) & protrudes 0.75mm past +17.55!
    flange = rrect_prism(-2.25, -0.50, 2.25, 0.00, 0.20, 0.0, 1.18)
    plunger = rrect_prism(-1.63, 0.00, 1.63, 2.05, 0.35, 0.03, 1.15)
    cap = flange.fuse(plunger)
    # Snug rear cradle recess over B3U-3000P plunger tip
    recess = rrect_prism(-0.72, -0.55, 0.72, -0.10, 0.15, 0.25, 0.95)
    return cap.cut(recess)


def build_lanyard_pin() -> Part.Shape:
    """Captive anti-rattle hourglass spool pin for the flush top-left lanyard slot.

    Install flow: thread lanyard loop through flush top opening, hook onto central waist,
    press pin into back-cover snap cradle until it clicks, then close front housing to lock Z.
    """
    flange_l = rrect_prism(-3.28, -1.24, -1.98, 1.24, 0.24, 0.00, 2.68)
    flange_r = rrect_prism(1.98, -1.24, 3.28, 1.24, 0.24, 0.00, 2.68)
    zc = 1.30
    beam = Part.makeLoft([
        stadium_yz_wire(-2.02, 0.0, zc, 1.48, 1.48),
        stadium_yz_wire(-1.15, 0.0, zc, 1.36, 1.36),
        stadium_yz_wire(0.00, 0.0, zc, 1.12, 1.12),
        stadium_yz_wire(1.15, 0.0, zc, 1.36, 1.36),
        stadium_yz_wire(2.02, 0.0, zc, 1.48, 1.48),
    ], True, True)
    return Part.makeCompound([flange_l, flange_r, beam]).fuse(flange_l).fuse(flange_r).fuse(beam)


def main():
    for v in ("zif", "solder"):
        export_stl(build_front_housing(v), f"case_front_{v}")
    for t in ("standard", "longlife"):
        export_stl(build_back_cover(t), f"case_back_{t}")
    export_stl(build_switch_cap_slim(), "switch_cap_slim")
    export_stl(build_button_cap_func(), "button_cap_func")
    export_stl(build_lanyard_pin(), "lanyard_pin")


if __name__ in ("__main__", "build_213_enclosure_freecad"):
    main()
