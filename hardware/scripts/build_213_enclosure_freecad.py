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
  Captive Side Controls:
    - switch_cap_slim.stl    (SW1 power slider cap)
    - button_cap_func.stl    (SW2 / SW3 tactile caps - print x2)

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
# Outer Enclosure Profile
OUT_X1, OUT_X2 = -36.80, 35.50  # 72.30 mm wide
OUT_Y1, OUT_Y2 = -19.35, 19.35  # 38.70 mm tall
OUT_R = 4.50

# Z Stack Planes (B.Cu = 0.00)
Z_FRONT_FACE = 2.00     # Front face (+Z)
Z_GLASS_TOP  = 1.45     # Bottom of 0.55mm protective front lip / Top of glass
Z_PCB_TOP    = 0.00     # B.Cu plane
Z_SPLIT      = -0.80    # F.Cu plane & snap seam line

# Screen & Viewing Window (Centered on 48.2x23.2mm AA at (-2.0, 0.0))
WIN_X1, WIN_X2 = -26.50, 22.50   # 49.0 mm
WIN_Y1, WIN_Y2 = -12.00, 12.00   # 24.0 mm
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

# Left Bezel Optical Sensors (B.Cu at X_c = -30.50)
LED_X, LED_Y = -30.50, 3.10
OPT_X, OPT_Y = -30.50, -2.90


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


def export_stl(shape: Part.Shape, name: str):
    stl_path = os.path.join(OUT_DIR, f"{name}.stl")
    step_path = os.path.join(OUT_DIR, f"{name}.step")
    shape = shape.removeSplitter()
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.03, AngularDeflection=0.15, Relative=False)
    mesh.write(stl_path)
    shape.exportStep(step_path)
    print(f"Exported {name}: vol={shape.Volume:.1f} mm^3, watertight={mesh.isSolid()}, facets={mesh.CountFacets}")


# Snap-fit placement specs: (axis='H' top/bot | 'V' left/right, center_along, side_sign, span_len)
# Carefully avoid Top switches (X in [-17..+16]), Bottom J_NFC (X in [-7..+1]), Left optics, Right FPC slot!
SNAP_SPECS = [
    ("H", -24.5, +1, 7.0),   # Top-Left
    ("H", +24.0, +1, 7.0),   # Top-Right
    ("H", -20.0, -1, 7.0),   # Bottom-Left
    ("H", +19.5, -1, 7.0),   # Bottom-Right
    ("V", -8.5,  -1, 6.0),   # Left-Lower (above lanyard, below OPT3001)
    ("V", +12.5, +1, 4.0),   # Right-Top corner (strictly above 21.4mm FPC channel [-10.7..+10.7])
]


def build_front_housing(variant: str) -> Part.Shape:
    assert variant in ("zif", "solder")
    # 1. Outer blank [Z = -0.80 .. +2.00]
    body = rrect_prism(OUT_X1, OUT_Y1, OUT_X2, OUT_Y2, OUT_R, Z_SPLIT, Z_FRONT_FACE)

    # Outer front face perimeter chamfer (0.5mm x 45 deg edge break via subtraction frame or selective fillet)
    try:
        top_edges = [e for e in body.Edges if abs(e.CenterOfMass.z - Z_FRONT_FACE) < 0.05]
        body = body.makeChamfer(0.45, top_edges)
    except Exception:
        pass

    cuts = []
    # 2. Chamfered viewing window (49.0x24.0 at glass_top, expanding +0.55mm to front face)
    cuts.append(frustum_rrect(WIN_X1, WIN_Y1, WIN_X2, WIN_Y2, 0.7, Z_GLASS_TOP - 0.1, Z_FRONT_FACE + 0.1, 0.55))

    # 3. Screen + NFC + Ferrite Pocket (Z = 0.00 .. +1.45)
    cuts.append(rrect_prism(SCR_X1, SCR_Y1, SCR_X2, SCR_Y2, 0.4, Z_PCB_TOP - 0.05, Z_GLASS_TOP))

    # 4. Left Wing B.Cu Component Clearance (SK6805, OPT3001, C30, C34) + Front Optical Windows
    cuts.append(rrect_prism(PCB_X1, PCB_Y1, SCR_X1 + 0.2, PCB_Y2, 0.4, Z_PCB_TOP - 0.05, 1.05))
    # RGB LED window & diffuser recess (r=1.00 leaves 0.15mm solid web to SCR_X1=-29.35, avoiding zero-thickness tangent!)
    cuts.append(cyl_z(LED_X, LED_Y, 1.00, 0.90, 1.45))
    cuts.append(cyl_z(LED_X, LED_Y, 0.65, 0.90, Z_FRONT_FACE + 0.1))
    # OPT3001 Ambient Lux aperture (r=1.05 leaves 0.10mm solid clearance to SCR_X1=-29.35)
    cuts.append(cyl_z(OPT_X, OPT_Y, 1.05, 0.90, 1.45))
    cuts.append(cyl_z(OPT_X, OPT_Y, 0.75, 0.90, Z_FRONT_FACE + 0.1))

    # 5. Screen-Back NFC FPC Bottom Tail Wrap Relief (Y_c in [-15.55, -14.20], X_c in [-6.2, -0.4])
    cuts.append(rrect_prism(-6.2, -15.6, -0.4, -14.2, 0.2, Z_PCB_TOP - 0.05, 0.55))

    # 6. EPD FPC Right Bend Zone Clearance (>=1.5mm reserve: X_c = +30.20 .. +32.15, Z = -0.80 .. +1.45)
    fpc_half_w = 7.2 if variant == "zif" else 10.7  # 14.4mm ZIF / 21.4mm Solder
    cuts.append(rrect_prism(30.15, -fpc_half_w, 32.15, fpc_half_w, 0.4, Z_SPLIT - 0.05, Z_GLASS_TOP))

    # 7. Main PCB Tray Recess (Z = -0.80 .. 0.00) + inner locating step clearing snap beams
    cuts.append(rrect_prism(PCB_X1, PCB_Y1, PCB_X2, PCB_Y2, 1.6, Z_SPLIT - 0.05, Z_PCB_TOP + 0.02))

    # 8. Snap-Fit Receiving Channels + Outward Undercut Pockets
    # Beams run in ring between inner guide wall and outer 1.2mm shell!
    for axis, pos, sign, length in SNAP_SPECS:
        hl = length * 0.5 + 0.25  # +0.25 clearance per end
        if axis == "H":
            # Y_c wall: beam sits in [16.45, 17.75], undercut pocket reaches 18.25 inside outer 19.35 wall!
            by1, by2 = (16.45, 17.85) if sign > 0 else (-17.85, -16.45)
            uy1, uy2 = (17.55, 18.30) if sign > 0 else (-18.30, -17.55)
            cuts.append(rrect_prism(pos - hl, by1, pos + hl, by2, 0.2, Z_SPLIT - 0.05, 0.80))
            cuts.append(rrect_prism(pos - hl, uy1, pos + hl, uy2, 0.15, 0.05, 0.78))
        elif sign < 0:
            # Left wall (-33.55..-36.80): beam in [-35.55, -34.35], undercut [-35.95, -35.25]
            cuts.append(rrect_prism(-35.55, pos - hl, -34.35, pos + hl, 0.2, Z_SPLIT - 0.05, 0.80))
            cuts.append(rrect_prism(-35.95, pos - hl, -35.25, pos + hl, 0.15, 0.05, 0.78))
        else:
            # Right wall (+32.15..+35.50): beam in [32.95, 34.15], undercut [33.85, 34.55]
            cuts.append(rrect_prism(32.95, pos - hl, 34.15, pos + hl, 0.2, Z_SPLIT - 0.05, 0.80))
            cuts.append(rrect_prism(33.85, pos - hl, 34.55, pos + hl, 0.15, 0.05, 0.78))

    # 9. Dual Lanyard Eyelets at Bottom-Left Corner (outside PCB R1.5 corner)
    cuts.append(cyl_z(-34.6, -15.8, 0.90, Z_SPLIT - 0.1, Z_FRONT_FACE + 0.1))
    cuts.append(cyl_z(-32.2, -17.3, 0.90, Z_SPLIT - 0.1, Z_FRONT_FACE + 0.1))
    # Back channel groove connecting twin lanyard holes flush along Z_SPLIT
    cuts.append(rrect_prism(-35.0, -17.8, -31.8, -15.3, 0.4, Z_SPLIT - 0.05, 0.15))

    return body.cut(Part.makeCompound(cuts))


def build_back_cover(tier: str) -> Part.Shape:
    assert tier in ("standard", "longlife")
    # Battery height: 303040 = 3.0mm + 0.35mm swell; 603040 = 6.0mm + 0.35mm swell
    bat_h = 3.35 if tier == "standard" else 6.35
    z_bat_floor = -4.25  # Clears Type-C (height 3.26mm -> Z=-4.06) + components safely!
    z_back_in = z_bat_floor - bat_h
    z_back_out = z_back_in - 1.30  # 1.30mm structural rear shell

    # 1. Outer solid shell [Z_back_out .. Z_SPLIT (-0.80)]
    shell = rrect_prism(OUT_X1, OUT_Y1, OUT_X2, OUT_Y2, OUT_R, z_back_out, Z_SPLIT)
    try:
        bot_edges = [e for e in shell.Edges if abs(e.CenterOfMass.z - z_back_out) < 0.05]
        shell = shell.makeChamfer(0.55, bot_edges)
    except Exception:
        pass

    # 2. Inner component & battery cavity (leaving perimeter rim thickness matching Front outer shell!)
    # Perimeter cavity fits PCB_X1..PCB_X2 (with +0.35mm internal shelf support) down to z_bat_floor,
    # then battery pouch pocket in X_c in [-10.8, +31.4], Y_c in [-15.3, +15.3] down to z_back_in!
    cav_comp = rrect_prism(PCB_X1 - 0.3, PCB_Y1 - 0.3, PCB_X2 + 0.3, PCB_Y2 + 0.3, 1.5, z_bat_floor, Z_SPLIT + 0.1)
    cav_bat = rrect_prism(-10.8, -15.3, 31.4, 15.3, 1.2, z_back_in, z_bat_floor + 0.1)
    shell = shell.cut(Part.makeCompound([cav_comp, cav_bat]))

    # Also cut thin wire trough from Battery pouch (-10.8) to BAT+/BAT- PCB solder pads at X_k=30/27 -> X_c=+1.7/+4.5, Y_c=-13.1
    # Note cav_comp already reaches PCB at Y_c=-15.5..+15.5 down to z_bat_floor!
    # Keep Antenna Zone Left X_c < -15 completely empty solid air/cavity down to z_back_in (no thick plastic block needed)?
    # Even better: recess left zone down to z_back_in + 0.8mm ribbed tray for lighter weight and lower dielectric near ANT1!
    cav_ant_pocket = rrect_prism(PCB_X1, PCB_Y1, -13.0, PCB_Y2, 1.2, z_back_in + 0.8, z_bat_floor + 0.1)
    shell = shell.cut(cav_ant_pocket)

    # 3. Top Wall Control U-Slots (open at Z_SPLIT = -0.80 so PCB drops vertically without obstruction!)
    ctrl_cuts = [
        # SW1 MSK12C02 cutout (center +13.20, travel slot + guide rail pocket)
        rrect_prism(SW1_X - 2.6, 15.3, SW1_X + 2.6, 19.6, 0.3, -2.65, Z_SPLIT + 0.1),
        rrect_prism(SW1_X - 3.6, 15.3, SW1_X + 3.6, 17.6, 0.2, -3.15, Z_SPLIT + 0.1),  # Internal retaining rail pocket
        # SW2 Button cutout (center +4.20)
        rrect_prism(SW2_X - 2.1, 15.3, SW2_X + 2.1, 19.6, 0.5, -2.75, Z_SPLIT + 0.1),
        rrect_prism(SW2_X - 3.0, 15.3, SW2_X + 3.0, 17.6, 0.3, -3.20, Z_SPLIT + 0.1),  # Captive cap flange slot
        # J1 Type-C Opening (center -5.30, body [-9.8..-0.8] + plug sleeve clearance)
        rrect_prism(J1_X - 4.9, 15.3, J1_X + 4.9, 19.6, 1.4, -4.60, Z_SPLIT + 0.1),
        frustum_rrect(J1_X - 4.8, 17.6, J1_X + 4.8, 19.6, 1.2, -4.55, Z_SPLIT + 0.05, 0.35),
        # SW3 Button cutout (center -14.80)
        rrect_prism(SW3_X - 2.1, 15.3, SW3_X + 2.1, 19.6, 0.5, -2.75, Z_SPLIT + 0.1),
        rrect_prism(SW3_X - 3.0, 15.3, SW3_X + 3.0, 17.6, 0.3, -3.20, Z_SPLIT + 0.1),
        # Twin Lanyard Holes on back cover corner + fingernail pry notch at bottom-right seam
        cyl_z(-34.6, -15.8, 0.90, z_back_out - 0.1, Z_SPLIT + 0.1),
        cyl_z(-32.2, -17.3, 0.90, z_back_out - 0.1, Z_SPLIT + 0.1),
        # Fingernail pry notch on Bottom Center-Right edge
        rrect_prism(7.5, -19.5, 12.5, -18.0, 0.3, -1.65, Z_SPLIT + 0.1),
    ]
    shell = shell.cut(Part.makeCompound(ctrl_cuts))

    # 4. Add 6 Cantilever Snap-Fit Beams protruding forward (+Z from Z_SPLIT to Z=+0.65)
    beams = []
    for axis, pos, sign, length in SNAP_SPECS:
        hl = length * 0.5
        if axis == "H":
            by1, by2 = (16.60, 17.55) if sign > 0 else (-17.55, -16.60)
            hy1, hy2 = (17.50, 18.05) if sign > 0 else (-18.05, -17.50)
            # Root anchor extends slightly into z_back wall for solid union
            beams.append(rrect_prism(pos - hl, by1, pos + hl, by2, 0.15, Z_SPLIT - 1.2, 0.65))
            # Outward snap barb with tapered lead-in
            beams.append(rrect_prism(pos - hl, hy1, pos + hl, hy2, 0.10, 0.10, 0.45))
            beams.append(Part.makeBox(length, 0.55, 0.25,
                                      FreeCAD.Vector(pos - hl, 17.50 if sign > 0 else -18.05, 0.42)))
        elif sign < 0:
            beams.append(rrect_prism(-35.30, pos - hl, -34.45, pos + hl, 0.15, Z_SPLIT - 1.2, 0.65))
            beams.append(rrect_prism(-35.75, pos - hl, -35.25, pos + hl, 0.10, 0.10, 0.48))
        else:
            beams.append(rrect_prism(33.10, pos - hl, 33.95, pos + hl, 0.15, Z_SPLIT - 1.2, 0.65))
            beams.append(rrect_prism(33.90, pos - hl, 34.40, pos + hl, 0.10, 0.10, 0.48))

    return shell.fuse(Part.makeCompound(beams))


def build_switch_cap_slim() -> Part.Shape:
    """Captive power slide switch cap for SW1 (MSK12C02, 1.4x1.4x2.0mm knob)."""
    # Flange rides inside case_back [-3.15..-0.80] groove; neck protrudes through 4.8mm window; ribbed grip outside
    flange = rrect_prism(-3.3, -1.0, 3.3, 0.8, 0.3, 0.0, 1.50)
    neck = rrect_prism(-1.4, 0.7, 1.4, 2.2, 0.3, 0.15, 1.35)
    cap = flange.fuse(neck)
    # Tight 1.55x1.55mm internal pocket for MSK12C02 actuator
    slot = rrect_prism(-0.82, -1.05, 0.82, 0.40, 0.08, 0.30, 1.20)
    return cap.cut(slot)


def build_button_cap_func() -> Part.Shape:
    """Captive tactile keycap for SW2 / SW3 (B3U-3000P). Print 2 copies."""
    # Rear flange holds cap inside housing; outer chamfered keycap protrudes 0.9mm cleanly
    flange = rrect_prism(-2.75, -0.8, 2.75, 0.0, 0.25, 0.0, 1.50)
    plunger = rrect_prism(-1.80, 0.0, 1.80, 2.55, 0.40, 0.12, 1.38)
    cap = flange.fuse(plunger)
    # Small side-locator recess over B3U plunger
    recess = cyl_z(0.0, -0.8, 0.65, 0.40, 1.10)
    return cap.cut(recess)


def main():
    for v in ("zif", "solder"):
        export_stl(build_front_housing(v), f"case_front_{v}")
    for t in ("standard", "longlife"):
        export_stl(build_back_cover(t), f"case_back_{t}")
    export_stl(build_switch_cap_slim(), "switch_cap_slim")
    export_stl(build_button_cap_func(), "button_cap_func")


if __name__ in ("__main__", "build_213_enclosure_freecad"):
    main()
