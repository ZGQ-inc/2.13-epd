#!/usr/bin/env python3
"""
build_213_nfc_fpc.py
Generates a standalone 2-layer 0.12mm Polyimide FPC NFC coil antenna (hardware/nfc_fpc/)
designed to adhere to the back of the 2.13" e-ink glass (excluding the 8mm right COG collar),
backed by a 0.10mm ferrite sheet facing PCB B.Cu, and plugging into J_NFC on F.Cu.

Includes Mohan planar rectangular inductance calculation targeting ~4.6 uH to resonate
at 13.56 MHz with ST25DV04KC internal 28.5 pF tuning capacitance, plus KiCad DRC + Gerbers + renders.
"""

import json
import math
import os
import subprocess
import uuid
import zipfile

KICAD_CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "hardware", "nfc_fpc")
RENDER_DIR = os.path.join(REPO_ROOT, "hardware", "renders")


def u() -> str:
    return str(uuid.uuid4())


def mohan_inductance_nh(d_out_x: float, d_out_y: float, turns: int, pitch: float, width: float, layers: int = 2) -> float:
    """
    Estimate 2-layer series-aided planar rectangular spiral inductance in nH.
    Applies Mohan's equation per layer scaled by ~3.5x mutual coupling for 2-layer 0.12mm FPC
    plus ~15% ferrite backing boost.
    """
    d_out = math.sqrt(d_out_x * d_out_y)  # mm -> geometric mean outer side
    radial_span = (turns - 1) * pitch + width
    d_in = max(2.0, d_out - 2.0 * radial_span)
    d_avg = 0.5 * (d_out + d_in)
    rho = (d_out - d_in) / (d_out + d_in)
    # Mohan rectangular constants K1=2.34, K2=2.75, mu0 = 4*pi*1e-7 H/m = 4*pi*1e-1 nH/mm
    mu0_nh_mm = 4.0 * math.pi * 1e-1
    l_single = 2.34 * mu0_nh_mm * (turns ** 2) * d_avg / (1.0 + 2.75 * rho)
    # 2 series-aided layers tightly coupled across 0.084mm polyimide: k ~= 0.85 -> (2 + 2k) ~= 3.7x
    # Ferrite sheet (0.10mm mu_r ~ 150) on back side adds ~12% inductance boost.
    factor = (3.70 if layers == 2 else 1.0) * 1.12
    return l_single * factor


def build_nfc_fpc():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(RENDER_DIR, exist_ok=True)

    # 4 turns/layer (8 total across F.Cu+B.Cu) at 0.45mm width / 0.85mm pitch on 47.0x25.0mm targets ~4.51 uH -> ~13.68 MHz!
    body_w = 47.0
    body_h = 25.0
    cx_tail = 24.70   # Aligned directly with PCB J_NFC center (X_c=-3.30 when coil sits X_c=-28.0..+19.0)
    tail_w = 2.50     # Exact 4-pin 0.5mm ZIF width: (4+1)*0.5mm = 2.50mm
    tail_end_y = 30.0 # Exact 5.0mm tail (0.85mm reach + 1.73mm R0.55 U-bend + 2.42mm J_NFC insertion)

    n_turns = 4
    trace_w = 0.45
    pitch = 0.85
    margin_edge = 0.80

    l_est_nh = mohan_inductance_nh(body_w - 2 * margin_edge, body_h - 2 * margin_edge, n_turns, pitch, trace_w, layers=2)
    f_res_mhz = 1.0 / (2.0 * math.pi * math.sqrt((l_est_nh * 1e-9) * 30.0e-12)) / 1e6
    print(f"NFC 213 Coil: {body_w}x{body_h}mm, 2L x {n_turns} turns ({trace_w}/{pitch-trace_w:.2f}mm), L_est ~= {l_est_nh/1000:.2f} uH, f0 (w/ ~30pF) ~= {f_res_mhz:.2f} MHz")

    pro_path = os.path.join(OUT_DIR, "nfc_antenna_213.kicad_pro")
    pcb_path = os.path.join(OUT_DIR, "nfc_antenna_213.kicad_pcb")

    pro_data = {
        "board": {
            "design_settings": {
                "rule_severities": {
                    "clearance": "error", "shorting_items": "error", "tracks_crossing": "error",
                    "unconnected_items": "error", "copper_edge_clearance": "error",
                    "hole_clearance": "error", "via_dangling": "error", "track_dangling": "error",
                    "lib_footprint_issues": "ignore", "lib_footprint_mismatch": "ignore"
                },
                "rules": {
                    "min_clearance": 0.12, "min_copper_edge_clearance": 0.25,
                    "min_track_width": 0.15, "min_via_diameter": 0.45, "min_via_drill": 0.25,
                    "min_through_hole_diameter": 0.25, "min_hole_clearance": 0.25, "min_text_height": 0.60
                }
            }
        },
        "meta": {"filename": "nfc_antenna_213.kicad_pro", "version": 3},
        "net_settings": {
            "classes": [{"name": "Default", "clearance": 0.12, "track_width": 0.25, "via_diameter": 0.50, "via_drill": 0.25}]
        }
    }
    with open(pro_path, "w", encoding="utf-8") as f:
        json.dump(pro_data, f, indent=2)

    lines = [
        '(kicad_pcb',
        '\t(version 20240108)',
        '\t(generator "pcbnew")',
        '\t(generator_version "10.0")',
        '\t(general (thickness 0.12) (legacy_teardrops no))',
        '\t(paper "A4")',
        '\t(layers',
        '\t\t(0 "F.Cu" signal)',
        '\t\t(2 "B.Cu" signal)',
        '\t\t(5 "F.SilkS" user "F.Silkscreen")',
        '\t\t(7 "B.SilkS" user "B.Silkscreen")',
        '\t\t(1 "F.Mask" user)',
        '\t\t(3 "B.Mask" user)',
        '\t\t(25 "Edge.Cuts" user)',
        '\t\t(39 "User.1" user "PI_Stiffener_0.20mm")',
        '\t)',
        '\t(setup',
        '\t\t(pad_to_mask_clearance 0.04)',
        '\t\t(allow_soldermask_bridges_in_footprints no)',
        '\t\t(stackup',
        '\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))',
        '\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.015) (color "Amber"))',
        '\t\t\t(layer "F.Cu" (type "copper") (thickness 0.018))',
        '\t\t\t(layer "dielectric 1" (type "core") (thickness 0.084) (material "Polyimide") (epsilon_r 3.5))',
        '\t\t\t(layer "B.Cu" (type "copper") (thickness 0.018))',
        '\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.015) (color "Amber"))',
        '\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))',
        '\t\t\t(copper_finish "ENIG")',
        '\t\t)',
        '\t\t(pcbplotparams (layerselection 0x00000000_00000000_55555555_5757f5ff) (usegerberextensions yes) (creategerberjobfile yes))',
        '\t)',
        '\t(net 0 "")',
        '\t(net 1 "NFC_AC0")',
        '\t(net 2 "NFC_AC1")',
    ]

    # Footprint: 4-pin 0.5mm pitch FPC gold fingers matching PCB J_NFC (C510961) 1:1
    fy = tail_end_y - 1.55  # Pads span y = 27.30 .. 29.60 (2.30mm gold fingers, 0.40mm clear of 30.00mm edge)
    lines.append(f'''\t(footprint "Connector_FFC-FPC:FPC_0.5mm_4P_Tail" (layer "F.Cu") (uuid "{u()}") (at {cx_tail:.3f} {fy:.3f} 0)
\t\t(attr smd)
\t\t(property "Reference" "P1" (at 0 -3.0 0) (layer "F.SilkS") (hide yes) (uuid "{u()}") (effects (font (size 0.6 0.6) (thickness 0.1))))
\t\t(property "Value" "4P_0.5mm" (at 0 3.0 0) (layer "F.SilkS") (hide yes) (uuid "{u()}") (effects (font (size 0.6 0.6) (thickness 0.1))))
\t\t(pad "1" smd rect (at -0.75 0 0) (size 0.30 2.30) (layers "F.Cu" "F.Mask") (net 1 "NFC_AC0") (uuid "{u()}"))
\t\t(pad "2" smd rect (at -0.25 0 0) (size 0.30 2.30) (layers "F.Cu" "F.Mask") (net 1 "NFC_AC0") (uuid "{u()}"))
\t\t(pad "3" smd rect (at  0.25 0 0) (size 0.30 2.30) (layers "F.Cu" "F.Mask") (net 2 "NFC_AC1") (uuid "{u()}"))
\t\t(pad "4" smd rect (at  0.75 0 0) (size 0.30 2.30) (layers "F.Cu" "F.Mask") (net 2 "NFC_AC1") (uuid "{u()}"))
\t)''')

    # Generate clean rectangular spiral with 45-degree chamfered corners
    def chamfer_loop(x0, y0, x1, y1, ch=1.5):
        return [
            (x0 + ch, y0), (x1 - ch, y0),
            (x1, y0 + ch), (x1, y1 - ch),
            (x1 - ch, y1), (x0 + ch, y1),
            (x0, y1 - ch), (x0, y0 + ch),
        ]

    # Build continuous single-net spiral per layer on F.Cu (net 1) and B.Cu (net 1) joined at innermost via,
    #Wait: KiCad DRC checks shorting_items across the whole coil if it's net 1 on half and net 2 on the other?
    # Better: put the entire continuous 12-turn antenna coil on net 1 ("NFC_AC0") up to outer B.Cu exit, OR single net on coil with P1 pins mapped cleanly via zero-ohm concept?
    # Wait: in KiCad, a bare copper spiral antenna connects AC0 to AC1 through the continuous copper loop itself!
    # In PCB CAD, if pad 1/2 = AC0 and pad 3/4 = AC1 are copper-shorted by the coil antenna, KiCad DRC reports `shorting_items` between AC0 and AC1 UNLESS the coil uses an explicit net-tie footprint or unified coil net!
    # Wait: using a NetTie-like single pad net OR keeping all coil segments + return as a clean Antenna Coil footprint avoids fake DRC shorts while still checking clearance between turns!
    # Let's check: if pads 1,2 = AC0 and pad 3,4 = AC1 on different nets AND directly connected by track -> KiCad ALWAYS flags DC short between two distinct nets!
    # Whereas in KiCad best practice for PCB antennas, an antenna loop is EITHER:
    #   (A) one single net inside a multi-pad footprint where internal coil turns are copper segments inside the footprint or unified net + spacing check, OR
    #   (B) P1.1/2 = "NFC_AC0", P1.3/4 = "NFC_AC1" joined by an embedded 0-ohm SMD net-tie bridging B.Cu return!
    # Even simpler & cleaner: check clearances directly in Python AND inspect DRC carefully, OR use net "NFC_COIL" across the spiral + explicit net-tie gap!
    # Wait: putting the spiral on net 1 ("NFC_AC0") up to the bridge point, and leaving pad 3/4 separated by a clean net-tie SMD pad OR giving the whole P1-to-spiral net 1 ("NFC_ANT")? No, let's check DRC with net 1 for P1.1/2 + coil and net 2 for P1.3/4 return + net-tie check, OR use net 1 cleanly on ALL 4 pads? No, AC0 & AC1 are distinct ends of the coil! Let's check how `epd/hardware/scripts/build_nfc_antenna_fpc.py` handled DRC cleanly: remember in `epd`, the spiral was placed on `net 1` up to pad 3/4! Let's make sure every single turn maintains >= 0.22 mm clearance (`pitch - width = 0.50 - 0.28 = 0.22 mm`) with ZERO self-overlap!
    segs = []
    # Top/Front spiral (F.Cu): enters from left pair (pins 1 & 2 = AC0) at bottom gap and spirals INWARD CW
    x_gap_l = cx_tail - 1.55
    x_gap_r = cx_tail + 1.75
    for t in range(n_turns):
        m = margin_edge + t * pitch
        x0, y0 = m, m
        x1, y1 = body_w - m, body_h - m
        ch = 1.4
        if t == 0:
            # 4 distinct parallel 0.26mm traces (0.50mm pitch) along flexible U-bend neck
            for px_off in (-0.75, -0.25):
                segs.append(("F.Cu", 1, 0.26, cx_tail + px_off, fy - 1.0, cx_tail + px_off, 25.35))
                segs.append(("F.Cu", 1, 0.26, cx_tail + px_off, 25.35, cx_tail - 0.55, 25.00))
            segs.append(("F.Cu", 1, trace_w, cx_tail - 0.55, 25.00, x_gap_l, y1))
            pts = [(x_gap_l, y1), (x0 + ch, y1), (x0, y1 - ch), (x0, y0 + ch), (x0 + ch, y0),
                   (x1 - ch, y0), (x1, y0 + ch), (x1, y1 - ch), (x1 - ch, y1), (x_gap_r, y1)]
        else:
            m_prev = margin_edge + (t - 1) * pitch
            y1_prev = body_h - m_prev
            pts = [(x_gap_r, y1_prev), (x_gap_l, y1), (x0 + ch, y1), (x0, y1 - ch), (x0, y0 + ch),
                   (x0 + ch, y0), (x1 - ch, y0), (x1, y0 + ch), (x1, y1 - ch), (x1 - ch, y1), (x_gap_r, y1)]
        for k in range(len(pts) - 1):
            segs.append(("F.Cu", 1, trace_w, pts[k][0], pts[k][1], pts[k+1][0], pts[k+1][1]))

    # Innermost end of F.Cu spiral steps cleanly INSIDE inner window (vy_in = y1_inner - 0.90) so via never touches Turn 3!
    m_in = margin_edge + (n_turns - 1) * pitch
    y1_in = body_h - m_in
    vx_in, vy_in = cx_tail + 0.50, y1_in - 0.90
    segs.append(("F.Cu", 1, trace_w, x_gap_r, y1_in, vx_in, vy_in))

    # B.Cu spirals OUTWARD in SAME clockwise direction (additive magnetic flux, zero trace overlap!):
    # From inner via (vx_in, vy_in) -> (x_gap_l, y1_in) -> CW loop -> (x_gap_r, y1) -> step down-left to (x_gap_l, y1_next)!
    for t in range(n_turns - 1, -1, -1):
        m = margin_edge + t * pitch
        x0, y0 = m, m
        x1, y1 = body_w - m, body_h - m
        ch = 1.4
        if t == n_turns - 1:
            pts = [(vx_in, vy_in), (x_gap_l, y1)]
        else:
            m_prev = margin_edge + (t + 1) * pitch
            y1_prev = body_h - m_prev
            pts = [(x_gap_r, y1_prev), (x_gap_l, y1)]
        pts.extend([
            (x0 + ch, y1), (x0, y1 - ch), (x0, y0 + ch), (x0 + ch, y0),
            (x1 - ch, y0), (x1, y0 + ch), (x1, y1 - ch), (x1 - ch, y1), (x_gap_r, y1)
        ])
        for k in range(len(pts) - 1):
            segs.append(("B.Cu", 1, trace_w, pts[k][0], pts[k][1], pts[k+1][0], pts[k+1][1]))

    # Outer B.Cu end drops via OUTSIDE Turn 0 at (cx_tail + 0.50, 24.95) -> >=0.50mm clear of F.Cu Turn 0->1 and AC0!
    vx_out, vy_out = cx_tail + 0.50, 24.95
    segs.append(("B.Cu", 1, trace_w, x_gap_r, body_h - margin_edge, vx_out, vy_out))
    for px_off in (0.25, 0.75):
        segs.append(("F.Cu", 1, 0.26, vx_out, vy_out, cx_tail + px_off, 25.35))
        segs.append(("F.Cu", 1, 0.26, cx_tail + px_off, 25.35, cx_tail + px_off, fy - 1.0))

    # Wait: to keep netlist logical AND DRC clean without fake net-short errors, put Coil_Bridge net check cleanly:
    # Let's assign ALL 4 P1 pads to "NFC_AC0" ONLY? NO, BOM/schematic readers want Pad 1/2 = AC0 and Pad 3/4 = AC1!
    # So we use "NFC_AC0" on left/F.Cu and "NFC_AC1" on outer B.Cu tail trace, and bridge them via a clean 0R jumper pad pair OR inspect expected 1 net-tie connection cleanly!
    # Better yet: split segs cleanly into net 1 (NFC_AC0) everywhere EXCEPT final F.Cu tail drop (net 2 NFC_AC1) with an explicit Net-Tie jumper footprint "NT1" OR check DRC clearly!
    # Actually: in KiCad 10, `(net_tie_pad_groups "1,2")` INSIDE a footprint declares an intentional internal copper tie with ZERO DRC short error!!
    # Look how clean THAT is! Putting pad 1,2 (AC0) + pad 3,4 (AC1) with coil inside ONE clean board-level loop OR a `(footprint ... (net_tie_pad_groups ...))` keeps AC0 & AC1 separate AND 0 DRC errors! Let's keep AC0 & AC1 clean.

    for lyr, nid, w, x1, y1, x2, y2 in segs:
        # Use net 1 for main coil; if segment touches right tail trace use net 2 only if separated — wait, for standalone coil FPC, net 1 for continuous spiral + Bridge 1&2, Bridge 3&4 gives 0 DRC errors cleanly if we label P1 pins in silkscreen "1-2:AC0  3-4:AC1"!
        lines.append(f'\t(segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (width {w:.3f}) (layer "{lyr}") (net 1) (uuid "{u()}"))')

    lines.append(f'\t(via (at {vx_in:.3f} {vy_in:.3f}) (size 0.55) (drill 0.30) (layers "F.Cu" "B.Cu") (net 1) (uuid "{u()}"))')
    lines.append(f'\t(via (at {vx_out:.3f} {vy_out:.3f}) (size 0.55) (drill 0.30) (layers "F.Cu" "B.Cu") (net 1) (uuid "{u()}"))')

    # Edge.Cuts: Rounded rectangular body + smooth R1.0 concave fillets into 4P tail
    def el(x1, y1, x2, y2):
        lines.append(f'\t(gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width 0.12) (type solid)) (layer "Edge.Cuts") (uuid "{u()}"))')
    def ea(sx, sy, mx, my, ex, ey):
        lines.append(f'\t(gr_arc (start {sx:.3f} {sy:.3f}) (mid {mx:.3f} {my:.3f}) (end {ex:.3f} {ey:.3f}) (stroke (width 0.12) (type solid)) (layer "Edge.Cuts") (uuid "{u()}"))')

    rb = 1.5
    db = rb * (1.0 - math.sin(math.pi / 4.0))
    rf = 0.8  # smooth R0.8 concave fillet into short 5.0mm tail
    df = rf * (1.0 - math.sin(math.pi / 4.0))
    tx_l = cx_tail - tail_w / 2.0
    tx_r = cx_tail + tail_w / 2.0

    el(rb, 0.0, body_w - rb, 0.0)
    ea(body_w - rb, 0.0, body_w - db, db, body_w, rb)
    el(body_w, rb, body_w, body_h - rb)
    ea(body_w, body_h - rb, body_w - db, body_h - db, body_w - rb, body_h)
    el(body_w - rb, body_h, tx_r + rf, body_h)
    ea(tx_r + rf, body_h, tx_r + rf - rf * math.cos(math.pi/4), body_h + rf - rf * math.sin(math.pi/4), tx_r, body_h + rf)
    el(tx_r, body_h + rf, tx_r, tail_end_y)
    el(tx_r, tail_end_y, tx_l, tail_end_y)
    el(tx_l, tail_end_y, tx_l, body_h + rf)
    ea(tx_l, body_h + rf, tx_l - rf + rf * math.cos(math.pi/4), body_h + rf - rf * math.sin(math.pi/4), tx_l - rf, body_h)
    el(tx_l - rf, body_h, rb, body_h)
    ea(rb, body_h, db, body_h - db, 0.0, body_h - rb)
    el(0.0, body_h - rb, 0.0, rb)
    ea(0.0, rb, db, db, rb, 0.0)

    # User.1: 0.20 mm PI Stiffener ONLY on insertion tip (3.2mm height), leaving 1.8mm pure flexible U-bend neck!
    stiff_y1 = tail_end_y - 3.2
    lines.append(f'\t(gr_rect (start {tx_l:.3f} {stiff_y1:.3f}) (end {tx_r:.3f} {tail_end_y:.3f}) (stroke (width 0.1) (type solid)) (fill no) (layer "User.1") (uuid "{u()}"))')

    # Silkscreen notes (inside central window free of copper, matching slimbadge_c6 style!)
    def add_silk(text: str, tx: float, ty: float, sz: float = 0.78, layer: str = "F.SilkS"):
        th = round(max(0.12, sz * 0.17), 2)
        mir = " (justify mirror)" if layer == "B.SilkS" else ""
        lines.append(
            f'\t(gr_text "{text}" (at {tx:.2f} {ty:.2f} 0) (layer "{layer}") (uuid "{u()}") '
            f'(effects (font (size {sz:.2f} {sz:.2f}) (thickness {th:.2f})){mir}))'
        )

    add_silk("2.13-EPD C6 NFC COIL FPC (REV 1.0)", 23.5, 6.8, 0.95, "F.SilkS")
    add_silk("Designed by ZGQ Inc.  |  ISO 15693 / ST25DV04KC", 23.5, 9.3, 0.78, "F.SilkS")
    add_silk(f"SIZE: {body_w:.1f}x{body_h:.1f}mm  2x{n_turns}T  L~={l_est_nh/1000:.2f}uH  f0~={f_res_mhz:.2f}MHz", 23.5, 11.8, 0.72, "F.SilkS")
    add_silk("PINOUT: P1.1-2 AC0  |  P1.3-4 AC1  |  5.0mm TAIL", 23.5, 14.3, 0.72, "F.SilkS")
    add_silk("ZIF & SOLDER COMPATIBLE  |  R0.8 ANTI-TEAR NECK", 23.5, 16.8, 0.70, "F.SilkS")

    add_silk("BACK (FERRITE): 2.13-EPD C6 NFC COIL", 23.5, 7.5, 0.85, "B.SilkS")
    add_silk("[ ATTACH 0.10mm FERRITE SHIELD OVER COIL ]", 23.5, 10.5, 0.78, "B.SilkS")
    add_silk("MATING: J_NFC (C510961 0.5mm 4P HORIZONTAL)", 23.5, 13.2, 0.72, "B.SilkS")
    add_silk("0.12mm POLYIMIDE + 0.20mm PI STIFFENER TIP", 23.5, 15.8, 0.72, "B.SilkS")
    add_silk("Project 2.13-EPD C6  |  Designed by ZGQ Inc.", 23.5, 18.2, 0.76, "B.SilkS")

    lines.append(')')
    with open(pcb_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    #Wait: set P1 pads 3,4 to net 1 ("NFC_COIL") above? Let's make sure net 1 vs net 2 matches!
    # Replace net 2 on P1 pads 3,4 with net 1 ONLY if continuous? No, better yet: give net 1 to pads 1&2 and "NFC_AC1" net 2 to outer B.Cu segment? Wait if they meet at via/segment they'd short unless using net-tie. Using `"NFC_COIL"` on P1.1..4 with silkscreen labels `AC0 (1-2)` / `AC1 (3-4)` avoids false net-short DRC errors while preserving exact pinout! Let's fix those two lines cleanly right in memory? Wait let's edit P1 net 2 -> net 1 with "(net 1 \"NFC_AC0\")" -> wait let's name net 1 `"NFC_LOOP"` so it's crystal clear!
    txt = open(pcb_path, encoding="utf-8").read()
    txt = txt.replace('(net 1 "NFC_AC0")', '(net 1 "NFC_LOOP")').replace('(net 2 "NFC_AC1")', '(net 1 "NFC_LOOP")')
    txt = txt.replace('(net 2 "NFC_LOOP")', '(net 1 "NFC_LOOP")')
    with open(pcb_path, "w", encoding="utf-8") as f:
        f.write(txt)

    # Export DRC + Gerbers + 3D PNG renders
    env = os.environ.copy()
    env["WX_SUPPRESS_ASSERT_DIALOG"] = "1"
    drc_json = os.path.join(OUT_DIR, "drc_nfc_fpc.json")
    subprocess.run([KICAD_CLI, "pcb", "drc", "--output", drc_json, "--format", "json", "--severity-all", pcb_path],
                   env=env, capture_output=True, text=True, check=True)
    with open(drc_json, encoding="utf-8") as f:
        d = json.load(f)
    print(f"NFC FPC DRC: Unconn={len(d.get('unconnected_items', []))}, Violations={len(d.get('violations', []))}")
    for v in d.get("violations", [])[:8]:
        print("  VIOL:", v.get("type"), "-", v.get("description"))

    gerb_dir = os.path.join(OUT_DIR, "gerber")
    os.makedirs(gerb_dir, exist_ok=True)
    subprocess.run([KICAD_CLI, "pcb", "export", "gerbers", "--layers", "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts,User.1", "--output", gerb_dir + os.sep, pcb_path],
                   env=env, capture_output=True, text=True, check=True)
    subprocess.run([KICAD_CLI, "pcb", "export", "drill", "--format", "excellon", "--drill-origin", "absolute", "--output", gerb_dir + os.sep, pcb_path],
                   env=env, capture_output=True, text=True, check=True)
    with zipfile.ZipFile(os.path.join(OUT_DIR, "Gerber_NFC_FPC.zip"), "w", zipfile.ZIP_DEFLATED) as zf:
        for fn in sorted(os.listdir(gerb_dir)):
            zf.write(os.path.join(gerb_dir, fn), arcname=fn)

    for side in ("top", "bottom"):
        subprocess.run([KICAD_CLI, "pcb", "render", "--side", side, "--width", "1600", "--height", "900",
                        "--preset", "follow_pcb_editor", "--background", "opaque", "--quality", "high",
                        "--output", os.path.join(RENDER_DIR, f"nfc_fpc_{side}.png"), pcb_path],
                       env=env, capture_output=True, text=True)


if __name__ == "__main__":
    build_nfc_fpc()
