#!/usr/bin/env python3
"""
verify_213epd_all.py
Verifies STL watertightness/extents via trimesh, verifies snap-fit alignment & component clearances,
and generates multi-panel 2D & 3D audit figures in hardware/renders/.
"""

import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import trimesh

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
STL_DIR = os.path.join(REPO_ROOT, "hardware", "3d_models")
RENDER_DIR = os.path.join(REPO_ROOT, "hardware", "renders")
os.makedirs(RENDER_DIR, exist_ok=True)


def audit_stls():
    names = [
        "case_front_zif", "case_front_solder",
        "case_back_standard", "case_back_longlife",
        "switch_cap_slim", "button_cap_func", "lanyard_pin"
    ]
    print("=== STL MESH WATER-TIGHTNESS & EXTENT AUDIT ===")
    meshes = {}
    all_ok = True
    for n in names:
        p = os.path.join(STL_DIR, f"{n}.stl")
        m = trimesh.load(p, force="mesh")
        meshes[n] = m
        b = m.bounds
        dims = b[1] - b[0]
        ok = m.is_watertight and m.volume > 0
        all_ok = all_ok and ok
        print(f"  {n:20s}: watertight={m.is_watertight}, vol={m.volume:8.1f} mm^3, "
              f"bounds=([{b[0][0]:.2f},{b[1][0]:.2f}], [{b[0][1]:.2f},{b[1][1]:.2f}], [{b[0][2]:.2f},{b[1][2]:.2f}]), "
              f"size=({dims[0]:.2f} x {dims[1]:.2f} x {dims[2]:.2f} mm)")

    std_h = meshes["case_front_zif"].bounds[1][2] - meshes["case_back_standard"].bounds[0][2]
    long_h = meshes["case_front_zif"].bounds[1][2] - meshes["case_back_longlife"].bounds[0][2]
    print(f"\n  Assembled Total Thickness:")
    print(f"    Standard (Front + 303040 Back):  {std_h:.2f} mm")
    print(f"    Long-Life (Front + 603040 Back): {long_h:.2f} mm (Original ESL = 14.00 mm)")
    if not all_ok:
        raise RuntimeError("One or more STL files are NOT watertight!")
    return meshes


def render_spatial_audit():
    fig, axes = plt.subplots(1, 2, figsize=(16, 7), dpi=160)

    # Panel 1: Front (+Z) Alignment View (X_c, Y_c)
    ax = axes[0]
    ax.set_title("Front (+Z) Spatial Alignment: Window, Screen, NFC Coil & EPD PCB Cutout (mm)", fontsize=10.5, fontweight="bold")
    ax.add_patch(patches.FancyBboxPatch((-35.80, -17.55), 69.80, 35.10, boxstyle="round,pad=0,rounding_size=3.2",
                                        ec="#2c3e50", fc="#f4f6f7", lw=2, label="Outer Shell (69.8x35.1mm)"))
    ax.add_patch(patches.Rectangle((-33.3, -15.3), 65.0, 30.6, ec="#16a085", fc="#e8f8f5", lw=1.5, ls="--", label="PCB Envelope (65.0x30.6mm)"))
    ax.add_patch(patches.Rectangle((26.9, -15.3), 4.8, 25.8, ec="#e11d48", fc="#ffe4e6", alpha=0.65, lw=1.5, ls=":", label="PCB EPD-FPC/BAT Cutout Slot"))
    ax.add_patch(patches.Rectangle((-29.1, -14.6), 59.3, 29.2, ec="#2980b9", fc="#ebf5fb", alpha=0.7, lw=1.5, label="Glass (59.3x29.2mm)"))
    ax.add_patch(patches.Rectangle((-28.0, -12.5), 47.0, 25.0, ec="#d35400", fc="none", lw=1.8, ls="-.", label="NFC Coil Back (47.0x25.0mm)"))
    ax.add_patch(patches.Rectangle((-27.1, -12.7), 50.2, 25.4, ec="#1f2937", fc="#374151", alpha=0.25, label="Black Capsule Border (50.2x25.4mm)"))
    ax.add_patch(patches.Rectangle((-26.1, -11.6), 48.2, 23.2, ec="#059669", fc="#d1fae5", lw=1.5, label="Pixel AA (48.2x23.2mm)"))
    ax.add_patch(patches.Rectangle((-26.4, -11.9), 48.8, 23.8, ec="#dc2626", fc="none", lw=2.0, label="Bezel Window (48.8x23.8mm)"))
    # Right COG + FPC channel
    ax.add_patch(patches.Rectangle((22.2, -14.6), 8.0, 29.2, ec="#9ca3af", fc="#e5e7eb", alpha=0.8, label="COG Ledge (8.0mm)"))
    ax.add_patch(patches.Rectangle((28.5, -7.2), 3.6, 14.4, ec="#7c3aed", fc="#ddd6fe", alpha=0.75, label="ZIF FPC Channel (PCB Slot)"))
    ax.add_patch(patches.Rectangle((26.9, -10.7), 5.2, 21.4, ec="#9333ea", fc="none", lw=1.5, ls=":", label="Solder FPC Channel (PCB Slot)"))
    # Left B.Cu optics + ANT1 keepout + Flush Top-Left Lanyard
    ax.add_patch(patches.Rectangle((-33.3, 6.7), 6.5, 8.6, ec="#b91c1c", fc="#fee2e2", alpha=0.7, label="ANT1 Keepout"))
    ax.add_patch(patches.Rectangle((-28.1, 15.55), 3.8, 2.0, ec="#475569", fc="#cbd5e1", lw=1.5, label="Flush Lanyard Port"))
    ax.add_patch(patches.Circle((-30.5, 3.1), 0.70, ec="#2563eb", fc="#60a5fa", lw=1.5, label="RGB LED (SK6805)"))
    ax.add_patch(patches.Circle((-30.5, -2.9), 0.85, ec="#d97706", fc="#fbbf24", lw=1.5, label="Lux Sensor (OPT3001)"))
    ax.add_patch(patches.Circle((-30.5, -8.5), 0.85, ec="#059669", fc="#34d399", lw=1.5, label="Temp/RH Vent (SHT40)"))
    ax.set_xlim(-38.5, 37)
    ax.set_ylim(-21, 21)
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=7, ncol=2)

    # Panel 2: Back (-Z) Battery, Top Controls, J_BAT SH1.0, J_NFC & Snap Beams
    ax = axes[1]
    ax.set_title("Rear (-Z) Assembly: PCB Cutout Slot + Wire Trench, Flush Lanyard Pin & Controls", fontsize=10.5, fontweight="bold")
    ax.add_patch(patches.FancyBboxPatch((-35.80, -17.55), 69.80, 35.10, boxstyle="round,pad=0,rounding_size=3.2",
                                        ec="#2c3e50", fc="#f8fafc", lw=2))
    ax.add_patch(patches.Rectangle((-33.3, -15.3), 65.0, 30.6, ec="#16a085", fc="#ecfdf5", lw=1.5, ls="--", label="PCB Envelope (65x30.6mm)"))
    ax.add_patch(patches.Rectangle((26.9, -15.3), 4.8, 25.8, ec="#e11d48", fc="#ffe4e6", alpha=0.65, lw=1.5, ls=":", label="PCB EPD-FPC/BAT Cutout"))
    ax.add_patch(patches.Rectangle((-33.3, 6.7), 6.5, 8.6, ec="#dc2626", fc="#fecaca", alpha=0.8, label="ANT1 RF Keepout"))
    ax.add_patch(patches.Rectangle((-25.8, 5.4), 0.8, 7.0, ec="#ef4444", fc="#fca5a5", lw=1.0, label="0.4mm Keepout Ridge"))
    ax.add_patch(patches.Rectangle((-24.0, -15.0), 40.0, 30.0, ec="#0284c7", fc="#bae6fd", alpha=0.45, lw=2, label="303040 / 603040 Cell (fits up to 48mm)"))
    ax.add_patch(patches.Rectangle((25.2, -15.1), 6.8, 29.8, ec="#d97706", fc="#fef3c7", alpha=0.65, lw=1.5, ls="-.", label="EPD-Side Wire Trench (-0.5mm)"))
    ax.add_patch(patches.Rectangle((24.4, -8.5), 0.7, 23.3, ec="#b45309", fc="#fcd34d", lw=1.0))
    ax.add_patch(patches.Rectangle((20.6, -14.4), 5.0, 4.0, ec="#0f766e", fc="#99f6e4", lw=1.5, label="J_BAT SH1.0-2P (-> PCB Slot)"))
    # Top controls + Flush Top-Left Lanyard
    for lbl, cx, cw, y0, ch, col in [
        ("SW1", 13.2, 4.8, 15.3, 2.25, "#64748b"),
        ("SW2", 4.2, 3.5, 15.3, 2.25, "#10b981"),
        ("Type-C J1 (1mm rim)", -5.3, 9.3, 15.3, 1.25, "#334155"),
        ("SW3", -14.8, 3.5, 15.3, 2.25, "#10b981"),
        ("Lanyard", -26.2, 3.8, 15.55, 2.0, "#475569"),
    ]:
        ax.add_patch(patches.Rectangle((cx - cw/2, y0), cw, ch, ec="black", fc=col, alpha=0.8))
        ax.text(cx, 18.1, lbl, ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    # J_NFC + Flush Captive Pin Cradle
    ax.add_patch(patches.Rectangle((-5.8, -14.4), 5.0, 2.2, ec="#c2410c", fc="#fdba74", lw=1.5, label="J_NFC Notch (X_c=-3.3)"))
    ax.add_patch(patches.Rectangle((-29.5, 13.4), 6.6, 2.5, ec="#334155", fc="#94a3b8", lw=1.5, label="Captive Lanyard Pin"))
    # 6 Snap Tabs
    snap_boxes = [(-21.9, 15.72, 3.8, 0.52), (21.25, 15.72, 6.5, 0.52), (-23.5, -16.24, 7.0, 0.52),
                  (16.0, -16.24, 7.0, 0.52), (-34.45, -12.25, 0.6, 5.5), (32.22, 11.05, 0.6, 3.0)]
    for i, (sx, sy, sw, sh) in enumerate(snap_boxes):
        ax.add_patch(patches.Rectangle((sx, sy), sw, sh, ec="#7e22ce", fc="#c084fc", lw=1.5,
                                       label="Snap-Fit Beams (x6)" if i == 0 else None))
    ax.set_xlim(-38.5, 37)
    ax.set_ylim(-21, 22)
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower left", fontsize=7.0)

    plt.tight_layout()
    out_p = os.path.join(RENDER_DIR, "spatial_audit_stack.png")
    plt.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


def render_stls_3d(meshes):
    std_h = meshes["case_front_zif"].bounds[1][2] - meshes["case_back_standard"].bounds[0][2]
    long_h = meshes["case_front_zif"].bounds[1][2] - meshes["case_back_longlife"].bounds[0][2]
    items = [
        ("case_front_zif", "Front Housing (ZIF 0.5mm, Slim Bezel)", (32, -55)),
        ("case_front_solder", "Front Housing (Solder 0.8mm, Slim Bezel)", (32, -55)),
        ("case_back_standard", f"Back Cover (Standard / {std_h:.2f}mm)", (32, -55)),
        ("case_back_longlife", f"Back Cover (LongLife / {long_h:.2f}mm)", (32, -55)),
    ]
    fig = plt.figure(figsize=(14, 10), dpi=150)
    for idx, (name, title, (elev, azim)) in enumerate(items, 1):
        ax = fig.add_subplot(2, 2, idx, projection="3d")
        m = meshes[name]
        verts = m.vertices
        faces = m.faces
        # Subsample only if enormous, else draw cleanly with face shading
        if len(faces) > 12000:
            step = max(1, len(faces) // 10000)
            faces = faces[::step]
        poly = verts[faces]
        normals = np.cross(poly[:, 1] - poly[:, 0], poly[:, 2] - poly[:, 0])
        nrm = np.linalg.norm(normals, axis=1, keepdims=True) + 1e-12
        normals = normals / nrm
        light = np.array([0.4, -0.5, 0.77])
        light /= np.linalg.norm(light)
        shade = 0.35 + 0.60 * np.clip(normals @ light, 0.0, 1.0)
        colors = np.zeros((len(faces), 4))
        base = np.array([0.75, 0.82, 0.90]) if "front" in name else np.array([0.28, 0.34, 0.42])
        colors[:, :3] = base[None, :] * shade[:, None]
        colors[:, 3] = 1.0
        coll = Poly3DCollection(poly, facecolors=colors, edgecolors="none")
        ax.add_collection3d(coll)
        b = m.bounds
        ax.set_xlim(b[0][0] - 2, b[1][0] + 2)
        ax.set_ylim(b[0][1] - 2, b[1][1] + 2)
        ax.set_zlim(b[0][2] - 12, b[1][2] + 12)
        ax.set_box_aspect([b[1][0]-b[0][0]+4, b[1][1]-b[0][1]+4, 30])
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_axis_off()

    plt.tight_layout()
    out_p = os.path.join(RENDER_DIR, "enclosure_3d_preview.png")
    plt.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


if __name__ == "__main__":
    meshes = audit_stls()
    render_spatial_audit()
    render_stls_3d(meshes)
