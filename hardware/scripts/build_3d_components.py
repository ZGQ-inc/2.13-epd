#!/usr/bin/env freecadcmd
"""
build_3d_components.py
Generates clean 3D STEP component models in hardware/3d_models/components/
for custom/non-KiCad-builtin footprints so `kicad-cli pcb render` produces
accurate populated photorealistic PCB renders.
"""

import math
import os
import FreeCAD
import Part

try:
    import Import
    HAS_IMPORT = True
except Exception:
    HAS_IMPORT = False

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
COMP_DIR = os.path.join(REPO_ROOT, "hardware", "3d_models", "components")
os.makedirs(COMP_DIR, exist_ok=True)


def rrect_prism(x1: float, y1: float, x2: float, y2: float, r: float, z1: float, z2: float) -> Part.Shape:
    r = max(0.03, min(r, 0.48 * min(x2 - x1, y2 - y1)))
    k = r * (1.0 - math.sqrt(0.5))
    edges = [
        Part.makeLine(FreeCAD.Vector(x1 + r, y1, z1), FreeCAD.Vector(x2 - r, y1, z1)),
        Part.Arc(FreeCAD.Vector(x2 - r, y1, z1), FreeCAD.Vector(x2 - k, y1 + k, z1), FreeCAD.Vector(x2, y1 + r, z1)).toShape(),
        Part.makeLine(FreeCAD.Vector(x2, y1 + r, z1), FreeCAD.Vector(x2, y2 - r, z1)),
        Part.Arc(FreeCAD.Vector(x2, y2 - r, z1), FreeCAD.Vector(x2 - k, y2 - k, z1), FreeCAD.Vector(x2 - r, y2, z1)).toShape(),
        Part.makeLine(FreeCAD.Vector(x2 - r, y2, z1), FreeCAD.Vector(x1 + r, y2, z1)),
        Part.Arc(FreeCAD.Vector(x1 + r, y2, z1), FreeCAD.Vector(x1 + k, y2 - k, z1), FreeCAD.Vector(x1, y2 - r, z1)).toShape(),
        Part.makeLine(FreeCAD.Vector(x1, y2 - r, z1), FreeCAD.Vector(x1, y1 + r, z1)),
        Part.Arc(FreeCAD.Vector(x1, y1 + r, z1), FreeCAD.Vector(x1 + k, y1 + k, z1), FreeCAD.Vector(x1 + r, y1, z1)).toShape(),
    ]
    return Part.Face(Part.Wire(edges)).extrude(FreeCAD.Vector(0, 0, z2 - z1))


def export_colored_step(filename: str, named_parts: list[tuple[str, Part.Shape, tuple[float, float, float]]]):
    out_path = os.path.join(COMP_DIR, filename)
    doc = FreeCAD.newDocument("StepExport")
    try:
        if HAS_IMPORT:
            objs = []
            for idx, (label, shape, _rgb) in enumerate(named_parts):
                obj = doc.addObject("Part::Feature", f"Part_{idx}_{label}")
                obj.Shape = shape
                objs.append(obj)
            Import.export(objs, out_path)
        else:
            Part.makeCompound([s for _, s, _ in named_parts]).exportStep(out_path)
    finally:
        FreeCAD.closeDocument(doc.Name)

    # Also export multi-material colored VRML97 (.wrl, KiCad scale 1 unit = 2.54 mm) for photorealistic pcb render
    wrl_path = os.path.splitext(out_path)[0] + ".wrl"
    wrl_lines = ["#VRML V2.0 utf8\n"]
    inv = 1.0 / 2.54
    for label, shape, (r, g, b) in named_parts:
        verts, tris = shape.tessellate(0.03)
        wrl_lines.append(
            f"Shape {{\n"
            f"  appearance Appearance {{ material Material {{ diffuseColor {r:.3f} {g:.3f} {b:.3f} specularColor 0.25 0.25 0.25 shininess 0.35 }} }}\n"
            f"  geometry IndexedFaceSet {{\n"
            f"    coord Coordinate {{ point [\n"
        )
        wrl_lines.extend(f"      {v.x * inv:.5f} {v.y * inv:.5f} {v.z * inv:.5f},\n" for v in verts)
        wrl_lines.append("    ] }\n    coordIndex [\n")
        wrl_lines.extend(f"      {a}, {c1}, {c2}, -1,\n" for a, c1, c2 in tris)
        wrl_lines.append("    ]\n  }\n}\n")
    with open(wrl_path, "w", encoding="utf-8") as wf:
        wf.writelines(wrl_lines)
    print(f"Exported component STEP + WRL: {filename}")


def make_typec_hro():
    """HRO TYPE-C-31-M-12 (8.94x7.35x3.16mm): Y_step=-3.65 is mouth (ly_pcb=+3.65 -> rot=180 Y_k=0)."""
    # Outer stainless shell (Z=0..3.16mm, X=-4.47..+4.47, Y_step=-3.65..+3.70, wall=0.32mm)
    outer = rrect_prism(-4.47, -3.65, 4.47, 3.70, 1.50, 0.00, 3.16)
    cavity = rrect_prism(-4.15, -3.75, 4.15, 2.80, 1.25, 0.30, 2.86)
    shell = outer.cut(cavity)
    # 4 through-hole mounting shield tabs extending -0.95..0.00 (Y_step = -ly_pcb -> +3.13 & -1.05)
    for sx, sy in [(-4.32, 3.13), (4.32, 3.13), (-4.32, -1.05), (4.32, -1.05)]:
        shell = shell.fuse(rrect_prism(sx - 0.28, sy - 0.55, sx + 0.28, sy + 0.55, 0.15, -0.95, 0.25))
    # Internal black LCP tongue + rear insulator (+Y_step)
    tongue = rrect_prism(-3.35, -2.95, 3.35, 3.35, 0.20, 1.28, 1.88)
    back_ins = rrect_prism(-4.10, 2.50, 4.10, 3.55, 0.20, 0.25, 2.80)
    # SMD gull-wing rear contacts (ly_pcb=-4.045 -> Y_step=+4.045)
    pins = [rrect_prism(px - 0.14, 3.50, px + 0.14, 4.35, 0.05, 0.00, 0.45)
            for px in (-3.25, -2.45, -1.75, -1.25, -0.75, -0.25, 0.25, 0.75, 1.25, 1.75, 2.45, 3.25)]
    export_colored_step("HRO_TYPE-C-31-M-12.step", [
        ("Shell", shell, (0.56, 0.58, 0.62)),
        ("Tongue", tongue.fuse(back_ins), (0.10, 0.10, 0.12)),
        ("Contacts", Part.makeCompound(pins), (0.88, 0.74, 0.22)),
    ])


def make_j_nfc():
    """4P 0.5mm Horizontal ZIF Socket (C510961): pins at +Y=+0.85 -> PCB -Y=-0.85 (north), FPC mouth faces south."""
    # Note: In KiCad STEP coords, +Y_step corresponds to -Y_pcb (North).
    # J_NFC pads 1..4 sit at Y_pcb = -0.85 (North -> Y_step = +0.85).
    body = rrect_prism(-1.75, -1.10, 1.75, 0.75, 0.15, 0.05, 1.15)
    mouth_slot = rrect_prism(-1.35, -1.15, 1.35, -0.10, 0.05, 0.25, 0.70)
    housing = body.cut(mouth_slot)
    latch = rrect_prism(-1.60, -1.35, 1.60, -0.45, 0.10, 0.75, 1.22)
    pins = [rrect_prism(px - 0.12, 0.40, px + 0.12, 1.15, 0.04, 0.00, 0.30)
            for px in (-0.75, -0.25, 0.25, 0.75)]
    ears = [rrect_prism(ex - 0.30, -0.45, ex + 0.30, 0.15, 0.05, 0.00, 0.45) for ex in (-1.90, 1.90)]
    export_colored_step("FPC_0.5mm_4P_Horizontal.step", [
        ("Housing", housing, (0.90, 0.86, 0.76)),
        ("Latch", latch, (0.18, 0.18, 0.20)),
        ("Contacts", Part.makeCompound(pins + ears), (0.85, 0.72, 0.22)),
    ])


def make_ant_ceramic():
    """Walsin RFANT3216120A5T (3.2x1.6x1.2mm ceramic chip antenna)."""
    core = rrect_prism(-1.15, -0.80, 1.15, 0.80, 0.08, 0.02, 1.20)
    cap_l = rrect_prism(-1.60, -0.80, -1.15, 0.80, 0.08, 0.00, 1.22)
    cap_r = rrect_prism(1.15, -0.80, 1.60, 0.80, 0.08, 0.00, 1.22)
    export_colored_step("RFANT3216120A5T.step", [
        ("Ceramic", core, (0.94, 0.94, 0.92)),
        ("Endcaps", cap_l.fuse(cap_r), (0.82, 0.83, 0.85)),
    ])


def make_sk6805():
    """SK6805-EC15 1.5x1.5x0.70mm addressable RGB LED."""
    body = rrect_prism(-0.75, -0.75, 0.75, 0.75, 0.10, 0.00, 0.55)
    lens = Part.makeCylinder(0.48, 0.22, FreeCAD.Vector(0, 0, 0.50), FreeCAD.Vector(0, 0, 1))
    export_colored_step("SK6805_EC15.step", [
        ("Body", body, (0.95, 0.95, 0.93)),
        ("Lens", lens, (0.92, 0.85, 0.25)),
    ])


def make_opt3001():
    """OPT3001DNPR 2.0x2.0x0.65mm optical ambient light sensor."""
    body = rrect_prism(-1.00, -1.00, 1.00, 1.00, 0.08, 0.00, 0.65)
    eye = rrect_prism(-0.50, -0.50, 0.50, 0.50, 0.10, 0.58, 0.68)
    export_colored_step("OPT3001_SON6.step", [
        ("Body", body, (0.20, 0.22, 0.26)),
        ("Window", eye, (0.45, 0.62, 0.85)),
    ])


def make_sht40():
    """Sensirion SHT40-AD1B-R2 1.5x1.5x0.50mm DFN-4 temperature & humidity sensor."""
    body = rrect_prism(-0.75, -0.75, 0.75, 0.75, 0.06, 0.02, 0.50)
    membrane = Part.makeCylinder(0.36, 0.04, FreeCAD.Vector(0, 0, 0.48), FreeCAD.Vector(0, 0, 1))
    pins = [rrect_prism(px - 0.20, py - 0.12, px + 0.20, py + 0.12, 0.03, 0.00, 0.16)
            for px in (-0.56, 0.56) for py in (-0.40, 0.40)]
    export_colored_step("SHT40_DFN4.step", [
        ("Body", body, (0.18, 0.19, 0.22)),
        ("Membrane", membrane, (0.86, 0.87, 0.89)),
        ("Contacts", Part.makeCompound(pins), (0.88, 0.74, 0.22)),
    ])


def main():
    make_typec_hro()
    make_j_nfc()
    make_ant_ceramic()
    make_sk6805()
    make_opt3001()
    make_sht40()


if __name__ in ("__main__", "build_3d_components"):
    main()
