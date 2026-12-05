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
# Outer Enclosure Profile (Slim bezel: 69.80 x 35.70 mm vs 65.0 x 30.6 mm PCB)
OUT_X1, OUT_X2 = -35.80, 34.00  # 69.80 mm wide (-2.50 mm vs previous)
OUT_Y1, OUT_Y2 = -17.85, 17.85  # 35.70 mm tall (-3.00 mm vs previous)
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
# Carefully avoid Top switches (X in [-17.8..+16.9]), Bottom J_NFC (X in [-6..0]), Left ANT1/lanyard/optics, Right FPC slot!
SNAP_SPECS = [
    ("H", -24.5, +1, 6.5),   # Top-Left
    ("H", +24.5, +1, 6.5),   # Top-Right
    ("H", -20.0, -1, 7.0),   # Bottom-Left
    ("H", +19.5, -1, 7.0),   # Bottom-Right
    ("V", -9.5,  -1, 5.5),   # Left-Lower (below OPT3001, opposite ANT1 lanyard)
    ("V", +12.5, +1, 3.0),   # Right-Top corner (strictly above 21.4mm FPC channel [-10.7..+10.7])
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

    # 5. Screen-Back NFC FPC Tail Fold Relief at PCB notch (X_c in [-5.8, -0.8], Y_c in [-14.4, -12.8])
    cuts.append(rrect_prism(-5.8, -14.4, -0.8, -12.8, 0.2, Z_PCB_TOP - 0.05, 0.50))

    # 6. EPD FPC Right Bend Zone Clearance (1.9mm bend space X_c = +30.20 .. +32.15, Z = -0.80 .. +1.45)
    fpc_half_w = 7.2 if variant == "zif" else 10.7  # 14.4mm ZIF / 21.4mm Solder
    cuts.append(rrect_prism(30.15, -fpc_half_w, 32.15, fpc_half_w, 0.4, Z_SPLIT - 0.05, Z_GLASS_TOP))

    # 7. Main PCB Tray Recess (Z = -0.80 .. 0.00)
    cuts.append(rrect_prism(PCB_X1, PCB_Y1, PCB_X2, PCB_Y2, 1.6, Z_SPLIT - 0.05, Z_PCB_TOP + 0.02))

    # 7b. Exact Type-C Top Shell Relief (TYPE-C-31-M-12 top at Z=-0.80: +0.15mm clearance only in mouth X_c=J1_X+-4.72)
    cuts.append(rrect_prism(J1_X - 4.72, 15.25, J1_X + 4.72, 17.95, 1.45, Z_SPLIT - 0.05, Z_SPLIT + 0.15))

    # 8. Slimmed Snap-Fit Receiving Channels + Outward Undercut Pockets (>=1.0mm outer wall!)
    for axis, pos, sign, length in SNAP_SPECS:
        hl = length * 0.5 + 0.25  # +0.25 clearance per end
        if axis == "H":
            # Y_c wall (15.55..17.85): beam in [15.70, 16.50], undercut pocket in [16.30, 16.85], outer wall [16.85..17.85]=1.0mm
            by1, by2 = (15.70, 16.50) if sign > 0 else (-16.50, -15.70)
            uy1, uy2 = (16.30, 16.85) if sign > 0 else (-16.85, -16.30)
            cuts.append(rrect_prism(pos - hl, by1, pos + hl, by2, 0.15, Z_SPLIT - 0.05, 0.80))
            cuts.append(rrect_prism(pos - hl, uy1, pos + hl, uy2, 0.10, 0.05, 0.78))
        elif sign < 0:
            # Left wall (-33.55..-35.80): beam in [-34.65, -33.85], undercut [-35.00, -34.45], outer wall [-35.80..-35.00]=0.8mm? Wait shift beam [-34.55..-33.80], undercut [-34.85..-34.35] -> outer 0.95mm!
            cuts.append(rrect_prism(-34.55, pos - hl, -33.75, pos + hl, 0.15, Z_SPLIT - 0.05, 0.80))
            cuts.append(rrect_prism(-34.85, pos - hl, -34.35, pos + hl, 0.10, 0.05, 0.78))
        else:
            # Right wall (+31.95..+34.00): beam in [32.15, 32.85], undercut [32.70, 33.15], outer wall [33.15..34.00]=0.85mm
            cuts.append(rrect_prism(32.15, pos - hl, 32.85, pos + hl, 0.15, Z_SPLIT - 0.05, 0.80))
            cuts.append(rrect_prism(32.70, pos - hl, 33.15, pos + hl, 0.10, 0.05, 0.78))

    return body.cut(Part.makeCompound(cuts))


def build_back_cover(tier: str) -> Part.Shape:
    assert tier in ("standard", "longlife")
    # Battery height: 303040/303048 = 3.0mm + 0.35mm swell; 603040/603048 = 6.0mm + 0.35mm swell
    bat_h = 3.35 if tier == "standard" else 6.35
    z_bat_floor = -4.15  # Clears HRO TYPE-C-31-M-12 bottom (-0.80 - 3.21 = -4.01) safely!
    z_back_in = z_bat_floor - bat_h
    z_back_out = z_back_in - 1.25  # 1.25mm structural rear shell

    # 1. Outer solid shell [Z_back_out .. Z_SPLIT (-0.80)]
    shell = rrect_prism(OUT_X1, OUT_Y1, OUT_X2, OUT_Y2, OUT_R, z_back_out, Z_SPLIT)
    try:
        bot_edges = [e for e in shell.Edges if abs(e.CenterOfMass.z - z_back_out) < 0.05]
        shell = shell.makeChamfer(0.55, bot_edges)
    except Exception:
        pass

    # 2. Expanded continuous internal cavity: full component + giant battery zone up to ANT1 keepout edge!
    # Opens X_c in [-33.6, +32.0] down to z_back_in across entire height (battery fits up to ~56.5 x 31.1 mm cleanly!)
    cav_comp = rrect_prism(PCB_X1 - 0.25, PCB_Y1 - 0.25, PCB_X2 + 0.25, PCB_Y2 + 0.25, 1.4, z_bat_floor, Z_SPLIT + 0.1)
    cav_full_floor = rrect_prism(PCB_X1 - 0.15, PCB_Y1 - 0.15, PCB_X2 + 0.15, PCB_Y2 + 0.15, 1.3, z_back_in, z_bat_floor + 0.1)
    shell = shell.cut(Part.makeCompound([cav_comp, cav_full_floor]))

    # 3. Top Wall Control U-Slots & Side Lanyard in Left ANT1 Keepout Zone!
    ctrl_cuts = [
        # SW1 MSK12C02 cutout (center +13.20, outer wall ends at 17.85)
        rrect_prism(SW1_X - 2.6, 15.3, SW1_X + 2.6, 18.0, 0.3, -2.55, Z_SPLIT + 0.1),
        rrect_prism(SW1_X - 3.6, 15.3, SW1_X + 3.6, 17.0, 0.2, -3.05, Z_SPLIT + 0.1),  # Internal retaining rail pocket
        # SW2 Button cutout (center +4.20)
        rrect_prism(SW2_X - 2.0, 15.3, SW2_X + 2.0, 18.0, 0.45, -2.65, Z_SPLIT + 0.1),
        rrect_prism(SW2_X - 2.9, 15.3, SW2_X + 2.9, 17.0, 0.25, -3.10, Z_SPLIT + 0.1),  # Captive cap flange slot
        # J1 HRO TYPE-C-31-M-12 Tight Snug Opening (8.94x3.21mm shell + 0.25mm clearance -> 9.44x3.36mm, Z=[-4.16..-0.80])
        rrect_prism(J1_X - 4.72, 15.25, J1_X + 4.72, 17.95, 1.45, -4.16, Z_SPLIT + 0.1),
        frustum_rrect(J1_X - 4.72, 17.35, J1_X + 4.72, 17.95, 1.45, -4.16, Z_SPLIT + 0.05, 0.25),
        # SW3 Button cutout (center -14.80)
        rrect_prism(SW3_X - 2.0, 15.3, SW3_X + 2.0, 18.0, 0.45, -2.65, Z_SPLIT + 0.1),
        rrect_prism(SW3_X - 2.9, 15.3, SW3_X + 2.9, 17.0, 0.25, -3.10, Z_SPLIT + 0.1),
        # Left Side Lanyard Anchor Bar in empty ANT1 keepout side (Y_c = +7.5 .. +12.5, X_c = -35.80 .. -33.30)
        # Rear slot + Left side window leave a 1.35mm wide x 1.80mm thick flush outer bar at [-35.80..-34.45, z_back_out..z_back_out+1.8]
        rrect_prism(-34.45, 7.6, -33.25, 12.4, 0.45, z_back_out - 0.1, z_back_out + 4.0),
        rrect_prism(-35.95, 7.6, -33.25, 12.4, 0.45, z_back_out + 1.80, z_back_out + 4.0),
        # Fingernail pry notch on Bottom Center-Right seam edge (17.85)
        rrect_prism(7.5, -18.0, 12.5, -16.8, 0.3, -1.65, Z_SPLIT + 0.1),
    ]
    shell = shell.cut(Part.makeCompound(ctrl_cuts))

    # 4. Subtle 0.40mm L-Shaped Antenna Keepout Tactile Marker + 6 Slim Cantilever Snap-Fit Beams
    additions = [
        # Low 0.40mm tall x 0.80mm wide ridge gently indicating Top-Left ANT1 keepout zone [-33.6..-25.4, +5.8..+15.5]
        rrect_prism(-25.80, 5.4, -25.00, 15.50, 0.25, z_back_in - 0.1, z_back_in + 0.40),
        rrect_prism(-33.50, 5.4, -25.00, 6.20, 0.25, z_back_in - 0.1, z_back_in + 0.40),
    ]
    for axis, pos, sign, length in SNAP_SPECS:
        hl = length * 0.5
        if axis == "H":
            by1, by2 = (15.80, 16.40) if sign > 0 else (-16.40, -15.80)
            hy1, hy2 = (16.35, 16.75) if sign > 0 else (-16.75, -16.35)
            additions.append(rrect_prism(pos - hl, by1, pos + hl, by2, 0.12, Z_SPLIT - 1.2, 0.65))
            additions.append(rrect_prism(pos - hl, hy1, pos + hl, hy2, 0.08, 0.12, 0.48))
        elif sign < 0:
            additions.append(rrect_prism(-34.45, pos - hl, -33.85, pos + hl, 0.12, Z_SPLIT - 1.2, 0.65))
            additions.append(rrect_prism(-34.75, pos - hl, -34.35, pos + hl, 0.08, 0.12, 0.48))
        else:
            additions.append(rrect_prism(32.22, pos - hl, 32.78, pos + hl, 0.12, Z_SPLIT - 1.2, 0.65))
            additions.append(rrect_prism(32.72, pos - hl, 33.08, pos + hl, 0.08, 0.12, 0.48))

    return shell.fuse(Part.makeCompound(additions))


def build_switch_cap_slim() -> Part.Shape:
    """Captive power slide switch cap for SW1 (MSK12C02, 1.4x1.4x2.0mm knob)."""
    # Fits 2.55mm thin top wall [15.30..17.85]; flange inside [15.3..17.0], neck protrudes 0.75mm past 17.85!
    flange = rrect_prism(-3.3, -1.0, 3.3, 0.6, 0.3, 0.0, 1.45)
    neck = rrect_prism(-1.4, 0.5, 1.4, 2.1, 0.3, 0.15, 1.30)
    cap = flange.fuse(neck)
    slot = rrect_prism(-0.82, -1.05, 0.82, 0.35, 0.08, 0.25, 1.15)
    return cap.cut(slot)


def build_button_cap_func() -> Part.Shape:
    """Captive tactile keycap for SW2 / SW3 (B3U-3000P). Print 2 copies."""
    # Fits 2.55mm thin top wall [15.30..17.85]; flange inside [15.3..17.0], plunger protrudes cleanly past 17.85!
    flange = rrect_prism(-2.65, -0.7, 2.65, 0.0, 0.25, 0.0, 1.45)
    plunger = rrect_prism(-1.70, 0.0, 1.70, 2.35, 0.40, 0.12, 1.33)
    cap = flange.fuse(plunger)
    recess = cyl_z(0.0, -0.7, 0.65, 0.35, 1.05)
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
