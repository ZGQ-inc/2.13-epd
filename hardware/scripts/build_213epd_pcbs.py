#!/usr/bin/env python3
"""
build_213epd_pcbs.py
Generates complete KiCad 10 projects (schematic, routed 4-layer PCB, Pro/Lite BOMs, CPL)
and runs KiCad CLI DRC with zone refill + Gerber/STEP/3D exports for both 2.13" EPD variants:
  1. hardware/pcb_zif    (0.5mm 24-pin dual-contact ZIF connector: HINK-E0213A07-A1 / E213A18)
  2. hardware/pcb_solder (0.8mm 24-pin ENIG solder fingers: HINK-E0213A41-FPC)

All dimensions follow JLCPCB 4-layer 0.8mm ENIG coupon rules (<=100x100mm, >=5mil track/clr).
"""

import csv
import heapq
import json
import math
import os
import subprocess
import uuid
import zipfile
from collections import Counter, defaultdict

KICAD_CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
STEP_ROOT = "C:/Program Files/KiCad/10.0/share/kicad/3dmodels"
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
COMP_STEP_ROOT = os.path.join(REPO_ROOT, "hardware", "3d_models", "components").replace("\\", "/")

BOARD_W = 65.0
BOARD_H = 30.6
CORNER_R = 1.5


def u() -> str:
    return str(uuid.uuid4())


def rot_pt(lx: float, ly: float, deg: float) -> tuple[float, float]:
    """Rotate local pad offset (lx, ly) matching KiCad Y-down CCW footprint rotation."""
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return (lx * c + ly * s, -lx * s + ly * c)


# ---------------------------------------------------------------------------
# Net Definitions
# ---------------------------------------------------------------------------
ALL_NETS = [
    "", "GND", "VCC_3V3", "VBUS", "VCC_SYS_IN", "VCC_SYS", "BAT_RAW",
    "USB_D+", "USB_D-", "CC1", "CC2", "CHG_STAT", "TP4054_PROG",
    "VBAT_ADC", "CHIP_PU", "RF_ANT", "RF_NODE1", "ANT_TERM",
    "XTAL_P", "XTAL_P_RAW", "XTAL_N", "XTAL_32K_P", "XTAL_32K_N",
    "RTC_OSCI", "RTC_OSCO", "I2C_SDA", "I2C_SCL",
    "SW2_BOOT", "SW2_WAKE", "SW3_BTN", "IMU_INT", "NFC_GPO", "RTC_INT", "FG_ALRT",
    "NFC_AC0", "NFC_AC1", "NFC_VEH",
    "RGB_VDD", "RGB_DIN", "RGB_PWR_EN",
    "EPD_BUSY", "EPD_RST", "EPD_DC", "EPD_CS", "EPD_SCK", "EPD_DIN",
    "EPD_GDR", "EPD_RESE", "EPD_SW", "PREVGH", "PREVGL", "EPD_CP",
    "EPD_VGH", "EPD_VGL", "EPD_VDD", "EPD_VPP", "EPD_VSH1", "EPD_VSL", "EPD_VCOM",
]
NET_MAP = {n: i for i, n in enumerate(ALL_NETS)}


# ---------------------------------------------------------------------------
# Component & Footprint Builder
# ---------------------------------------------------------------------------
class BoardBuilder:
    def __init__(self, variant: str):
        assert variant in ("zif", "solder")
        self.variant = variant
        self.footprints: list[str] = []
        self.pads_info: list[dict] = []
        self.components: list[tuple[str, str, float, float]] = []
        self.silk_boxes: dict[str, list[tuple[float, float, float, float]]] = {"F.Cu": [], "B.Cu": []}
        self.fanout_stubs: list[tuple[str, float, float, float, float, float, str]] = []  # net, x1, y1, x2, y2, w, layer
        self.rf_segments: list[tuple[str, str, float, float, float, float, float]] = []
        self.bom_rows: list[dict] = []
        self.cpl_rows: list[dict] = []

    def _record_bom(self, ref, val, fp_name, lcsc, pro=True, lite=True, note=""):
        self.bom_rows.append({
            "Ref": ref, "Value": val, "Footprint": fp_name,
            "LCSC": lcsc, "Pro": pro, "Lite": lite, "Note": note
        })

    def _add_pad_record(self, ref, pnum, gx, gy, gw, gh, layer, net_name,
                        body_cx=None, body_cy=None, fanout_len=0.0, pad_type="smd"):
        self.pads_info.append({
            "ref": ref, "pad": str(pnum),
            "x": gx, "y": gy, "w": gw, "h": gh,
            "layer": layer, "net": net_name,
            "body_cx": body_cx if body_cx is not None else gx,
            "body_cy": body_cy if body_cy is not None else gy,
            "fanout_len": fanout_len,
            "pad_type": pad_type,
        })

    def add_fp_raw(self, ref, val, fp_lib, lcsc, x, y, rot, layer, pads,
                   silk_rects=None, silk_lines=None, fab_lines=None, step_model=None,
                   step_offset=(0, 0, 0), step_rot=(0, 0, 0), pro=True, lite=True,
                   note="", in_bom=True, fanout_len=0.0, extra_pad_sexps=None):
        if in_bom:
            self._record_bom(ref, val, fp_lib, lcsc, pro=pro, lite=lite, note=note)
            side = "bottom" if layer == "B.Cu" else "top"
            self.cpl_rows.append({
                "Designator": ref, "Mid X": f"{x:.3f}mm", "Mid Y": f"{-y:.3f}mm",
                "Layer": side, "Rotation": f"{rot}"
            })
        is_b = (layer == "B.Cu")
        silk_l = "B.SilkS" if is_b else "F.SilkS"
        fab_l = "B.Fab" if is_b else "F.Fab"
        paste_l = "B.Paste" if is_b else "F.Paste"
        mask_l = "B.Mask" if is_b else "F.Mask"
        mir = " (justify mirror)" if is_b else ""

        lines = [
            f'\t(footprint "{fp_lib}" (layer "{layer}") (uuid "{u()}") (at {x:.3f} {y:.3f} {rot})',
            '\t\t(attr smd)',
            f'\t\t(property "Reference" "{ref}" (at 0 -1.6 {rot}) (layer "{silk_l}") (hide yes) (uuid "{u()}") (effects (font (size 0.65 0.65) (thickness 0.12)){mir}))',
            f'\t\t(property "Value" "{val}" (at 0 1.6 {rot}) (layer "{fab_l}") (hide yes) (uuid "{u()}") (effects (font (size 0.65 0.65) (thickness 0.12)){mir}))',
            f'\t\t(property "LCSC" "{lcsc}" (at 0 0 {rot}) (hide yes) (layer "{fab_l}") (uuid "{u()}") (effects (font (size 0.5 0.5) (thickness 0.12)){mir}))',
            '\t\t(duplicate_pad_numbers_are_jumpers no)',
        ]
        self.components.append((ref, layer, x, y))

        def _add_silk_obs(sx: float, sy: float, ex: float, ey: float) -> None:
            rx1, ry1 = rot_pt(sx, sy, rot)
            rx2, ry2 = rot_pt(ex, ey, rot)
            pad_m = 0.20
            self.silk_boxes[layer].append((
                x + min(rx1, rx2) - pad_m, y + min(ry1, ry2) - pad_m,
                x + max(rx1, rx2) + pad_m, y + max(ry1, ry2) + pad_m,
            ))
            if is_b:
                mx1, my1 = rot_pt(-sx, sy, rot)
                mx2, my2 = rot_pt(-ex, ey, rot)
                self.silk_boxes[layer].append((
                    x + min(mx1, mx2) - pad_m, y + min(my1, my2) - pad_m,
                    x + max(mx1, mx2) + pad_m, y + max(my1, my2) + pad_m,
                ))

        for sr in (silk_rects or []):
            _add_silk_obs(sr[0], sr[1], sr[2], sr[3])
            lines.append(f'\t\t(fp_rect (start {sr[0]:.3f} {sr[1]:.3f}) (end {sr[2]:.3f} {sr[3]:.3f}) (stroke (width 0.12) (type solid)) (fill no) (layer "{silk_l}") (uuid "{u()}"))')
        for sl in (silk_lines or []):
            _add_silk_obs(sl[0], sl[1], sl[2], sl[3])
            lines.append(f'\t\t(fp_line (start {sl[0]:.3f} {sl[1]:.3f}) (end {sl[2]:.3f} {sl[3]:.3f}) (stroke (width 0.12) (type solid)) (layer "{silk_l}") (uuid "{u()}"))')
        for fl in (fab_lines or []):
            lines.append(f'\t\t(fp_line (start {fl[0]:.3f} {fl[1]:.3f}) (end {fl[2]:.3f} {fl[3]:.3f}) (stroke (width 0.10) (type solid)) (layer "{fab_l}") (uuid "{u()}"))')

        for p in pads:
            pnum, lx, ly, pw, ph, pnet = p[:6]
            p_layers = p[6] if len(p) > 6 else f'"{layer}" "{mask_l}" "{paste_l}"'
            shape = p[7] if len(p) > 7 else "rect"
            nid = NET_MAP.get(pnet, 0)
            rr_str = " (roundrect_rratio 0.25)" if shape == "roundrect" else ""
            lines.append(f'\t\t(pad "{pnum}" smd {shape} (at {lx:.3f} {ly:.3f} {rot}) (size {pw:.3f} {ph:.3f}){rr_str} (layers {p_layers}) (net {nid} "{pnet}") (uuid "{u()}"))')
            rx, ry = rot_pt(lx, ly, rot)
            gx, gy = x + rx, y + ry
            gw, gh = (ph, pw) if (int(round(rot)) % 180 != 0) else (pw, ph)
            # Stagger alternate fine-pitch pads outward by 0.65mm (keep U10.5/6/7 uniform so U10.6/U10.7 lift cleanly to B.Cu)
            stagger = 0.0
            if fanout_len > 0.0 and pnum.isdigit():
                if ref == "U10" and pnum in ("5", "6", "7"):
                    stagger = -0.10
                else:
                    stagger = 0.65 if (int(pnum) % 2 == 1) else 0.0
            self._add_pad_record(ref, pnum, gx, gy, gw, gh, layer, pnet, x, y,
                                 fanout_len=(fanout_len + stagger if fanout_len > 0 else 0.0), pad_type="smd")

        for ep in (extra_pad_sexps or []):
            # ep = dict with keys: raw, pnum, lx, ly, gw, gh, net, layer, pad_type
            lines.append(ep["raw"])
            if ep["layer"] != "NONE":
                rx, ry = rot_pt(ep["lx"], ep["ly"], rot)
                gx, gy = x + rx, y + ry
                gw, gh = (ep["gh"], ep["gw"]) if (int(round(rot)) % 180 != 0) else (ep["gw"], ep["gh"])
                # thru-hole blocks both F.Cu and B.Cu
                if ep["layer"] == "ALL":
                    for lyr in ("F.Cu", "B.Cu"):
                        self._add_pad_record(ref, ep["pnum"], gx, gy, gw, gh, lyr, ep["net"], x, y, 0.0, ep["pad_type"])
                else:
                    self._add_pad_record(ref, ep["pnum"], gx, gy, gw, gh, ep["layer"], ep["net"], x, y, 0.0, ep["pad_type"])

        if step_model:
            norm = step_model.replace("\\", "/")
            if norm.startswith("components/"):
                model_path = f"{COMP_STEP_ROOT}/{norm.split('/', 1)[1]}"
            else:
                model_path = f"{STEP_ROOT}/{norm}"
            lines.append(f'\t\t(model "{model_path}"')
            lines.append(f'\t\t\t(offset (xyz {step_offset[0]} {step_offset[1]} {step_offset[2]}))')
            lines.append('\t\t\t(scale (xyz 1 1 1))')
            lines.append(f'\t\t\t(rotate (xyz {step_rot[0]} {step_rot[1]} {step_rot[2]}))')
            lines.append('\t\t)')
        lines.append('\t)')
        self.footprints.append("\n".join(lines))

    def add_chip2(self, ref, val, pkg, lcsc, x, y, rot, n1, n2, layer="F.Cu", pro=True, lite=True, note=""):
        specs = {
            "0402": (1.0, 0.5, 0.50, 0.60, 0.90),
            "0603": (1.6, 0.8, 0.80, 0.85, 1.55),
            "0805": (2.0, 1.25, 1.00, 1.25, 1.95),
            "SOD-323": (1.7, 1.25, 0.85, 0.85, 2.15),
            "SOD-123F": (3.7, 1.8, 1.20, 1.20, 3.00),
            "3012": (3.0, 3.0, 1.10, 2.70, 2.00),
            "3215": (3.2, 1.5, 1.00, 1.50, 2.50),
        }
        w, h, pw, ph, pdist = specs[pkg]
        if ref.startswith("R"):
            lib = f"Resistor_SMD:R_{pkg}_{'1005' if pkg=='0402' else '1608'}Metric"
            step = rf"Resistor_SMD.3dshapes\R_{pkg}_{'1005' if pkg=='0402' else '1608'}Metric.step"
        elif ref.startswith("C"):
            m = {"0402": "1005", "0603": "1608", "0805": "2012"}[pkg]
            lib = f"Capacitor_SMD:C_{pkg}_{m}Metric"
            step = rf"Capacitor_SMD.3dshapes\C_{pkg}_{m}Metric.step"
        elif ref.startswith("D"):
            lib = f"Diode_SMD:D_{pkg}"
            step = rf"Diode_SMD.3dshapes\D_{pkg}.step"
        elif ref.startswith("L"):
            if pkg == "0402":
                lib = "Inductor_SMD:L_0402_1005Metric"
                step = r"Inductor_SMD.3dshapes\L_0402_1005Metric.step"
            else:
                lib = "Inductor_SMD:L_1210_3225Metric"
                step = r"Inductor_SMD.3dshapes\L_1210_3225Metric.step"
        elif ref.startswith("Y"):
            lib = "Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm"
            step = r"Crystal.3dshapes\Crystal_SMD_3215-2Pin_3.2x1.5mm.step"
        else:
            lib = pkg
            step = None

        pads = [("1", -pdist/2, 0, pw, ph, n1), ("2", pdist/2, 0, pw, ph, n2)]
        fab = [(-w/2, -h/2, w/2, -h/2), (w/2, -h/2, w/2, h/2), (w/2, h/2, -w/2, h/2), (-w/2, h/2, -w/2, -h/2)]
        self.add_fp_raw(ref, val, lib, lcsc, x, y, rot, layer, pads, fab_lines=fab,
                        step_model=step, pro=pro, lite=lite, note=note)

    def add_esp32_c6fh8(self, x, y, rot):
        c6_pins = {
            1: "RF_ANT", 2: "VCC_3V3", 3: "VCC_3V3", 4: "CHIP_PU", 5: "VCC_3V3",
            6: "XTAL_32K_P", 7: "XTAL_32K_N", 8: "SW2_WAKE",
            9: "SW3_BTN", 10: "VBAT_ADC", 11: "IMU_INT", 12: "NFC_GPO",
            13: "RTC_INT", 14: "I2C_SDA", 15: "SW2_BOOT", 16: "USB_D-",
            17: "USB_D+", 18: "I2C_SCL", 19: "FG_ALRT", 20: "VCC_3V3",
            21: "RGB_DIN", 22: "RGB_PWR_EN", 23: "EPD_DIN", 24: "EPD_SCK",
            25: "EPD_CS", 26: "EPD_DC", 27: "EPD_RST", 28: "EPD_BUSY",
            29: "VCC_3V3", 30: "XTAL_N", 31: "XTAL_P_RAW", 32: "VCC_3V3",
        }
        pads = []
        for i in range(1, 9):
            pads.append((str(i), -2.45, -1.75 + (i - 1) * 0.5, 0.72, 0.26, c6_pins[i]))
        for i in range(9, 17):
            pads.append((str(i), -1.75 + (i - 9) * 0.5, 2.45, 0.26, 0.72, c6_pins[i]))
        for i in range(17, 25):
            pads.append((str(i), 2.45, 1.75 - (i - 17) * 0.5, 0.72, 0.26, c6_pins[i]))
        for i in range(25, 33):
            pads.append((str(i), 1.75 - (i - 25) * 0.5, -2.45, 0.26, 0.72, c6_pins[i]))
        pads.append(("33", 0.0, 0.0, 3.3, 3.3, "GND"))

        self.add_fp_raw(
            "U1", "ESP32-C6FH8", "Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.7x3.7mm", "C41459370",
            x, y, rot, "F.Cu", pads,
            silk_rects=[(-2.5, -2.5, 2.5, 2.5)],
            step_model=r"Package_DFN_QFN.3dshapes\QFN-32-1EP_5x5mm_P0.5mm_EP3.7x3.7mm.step",
            note="Bare SoC w/ 8MB internal Flash", fanout_len=0.70
        )

    def add_xtal_40mhz(self, x, y, rot):
        pads = [
            ("1", -1.10,  0.85, 1.10, 0.90, "XTAL_P"),
            ("2",  1.10,  0.85, 1.10, 0.90, "GND"),
            ("3",  1.10, -0.85, 1.10, 0.90, "XTAL_N"),
            ("4", -1.10, -0.85, 1.10, 0.90, "GND"),
        ]
        self.add_fp_raw(
            "Y_MAIN", "40MHz_10ppm", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "C5380316",
            x, y, rot, "F.Cu", pads,
            silk_rects=[(-1.6, -1.25, 1.6, 1.25)],
            step_model=r"Crystal.3dshapes\Crystal_SMD_3225-4Pin_3.2x2.5mm.step",
            note="40MHz +/-10ppm 12pF"
        )

    def add_ant_ceramic(self, x, y, rot):
        pads = [
            ("1", -1.45, 0.0, 0.90, 1.60, "RF_NODE1"),
            ("2",  1.45, 0.0, 0.90, 1.60, "ANT_TERM"),
        ]
        self.add_fp_raw(
            "ANT1", "RFANT3216120A5T", "RF_Antenna:Walsin_RFANT3216120A5T", "C127629",
            x, y, rot, "F.Cu", pads,
            silk_rects=[(-1.6, -0.8, 1.6, 0.8)],
            step_model="components/RFANT3216120A5T.wrl",
            note="2.4GHz Ceramic Antenna (6.5x8.5mm Keepout)"
        )

    def add_sot23_3(self, ref, val, lcsc, x, y, rot, p1, p2, p3, note=""):
        pads = [("1", -0.95, 1.0, 0.6, 0.8, p1), ("2", 0.95, 1.0, 0.6, 0.8, p2), ("3", 0.0, -1.0, 0.6, 0.8, p3)]
        self.add_fp_raw(
            ref, val, "Package_TO_SOT_SMD:SOT-23", lcsc, x, y, rot, "F.Cu", pads,
            silk_lines=[(-1.4, -0.35, -1.4, 0.35), (1.4, -0.35, 1.4, 0.35)],
            step_model=r"Package_TO_SOT_SMD.3dshapes\SOT-23.step",
            note=note
        )

    def add_sot23_5(self, ref, val, lcsc, x, y, rot, p1, p2, p3, p4, p5, note=""):
        pads = [
            ("1", -0.95, 1.35, 0.6, 0.85, p1),
            ("2",  0.00, 1.35, 0.6, 0.85, p2),
            ("3",  0.95, 1.35, 0.6, 0.85, p3),
            ("4",  0.95, -1.35, 0.6, 0.85, p4),
            ("5", -0.95, -1.35, 0.6, 0.85, p5),
        ]
        self.add_fp_raw(
            ref, val, "Package_TO_SOT_SMD:SOT-23-5", lcsc, x, y, rot, "F.Cu", pads,
            silk_lines=[(-1.45, -0.65, -1.45, 0.65), (1.45, -0.65, 1.45, 0.65)],
            step_model=r"Package_TO_SOT_SMD.3dshapes\SOT-23-5.step",
            note=note
        )

    def add_sot23_6(self, ref, val, lcsc, x, y, rot, p1, p2, p3, p4, p5, p6, note=""):
        pads = [
            ("1", -0.95, 1.35, 0.6, 0.85, p1), ("2", 0.0, 1.35, 0.6, 0.85, p2), ("3", 0.95, 1.35, 0.6, 0.85, p3),
            ("4", 0.95, -1.35, 0.6, 0.85, p4), ("5", 0.0, -1.35, 0.6, 0.85, p5), ("6", -0.95, -1.35, 0.6, 0.85, p6),
        ]
        self.add_fp_raw(
            ref, val, "Package_TO_SOT_SMD:SOT-23-6", lcsc, x, y, rot, "F.Cu", pads,
            silk_lines=[(-1.45, -0.65, -1.45, 0.65), (1.45, -0.65, 1.45, 0.65)],
            step_model=r"Package_TO_SOT_SMD.3dshapes\SOT-23-6.step",
            note=note
        )

    def add_max17048(self, x, y, rot):
        pins = ["", "GND", "", "BAT_RAW", "GND", "FG_ALRT", "GND", "I2C_SCL", "I2C_SDA"]
        pads = []
        for i in range(1, 5):
            pads.append((str(i), -0.95, -0.75 + (i - 1) * 0.5, 0.65, 0.26, pins[i]))
        for i in range(5, 9):
            pads.append((str(i), 0.95, 0.75 - (i - 5) * 0.5, 0.65, 0.26, pins[i]))
        pads.append(("9", 0.0, 0.0, 0.85, 1.50, "GND"))
        self.add_fp_raw(
            "U4", "MAX17048G+T10", "Package_DFN_QFN:DFN-8-1EP_2x2mm_P0.5mm_EP1.05x1.75mm", "C2682616",
            x, y, rot, "F.Cu", pads,
            silk_lines=[(-1.0, -1.1, 1.0, -1.1), (-1.0, 1.1, 1.0, 1.1)],
            step_model=r"Package_DFN_QFN.3dshapes\DFN-8-1EP_2x2mm_P0.5mm_EP1.05x1.75mm.step",
            pro=True, lite=False, note="Fuel Gauge (Pro only)", fanout_len=0.65
        )

    def add_qmi8658c(self, x, y, rot):
        qmi_nets = {
            1: "VCC_3V3", 2: "I2C_SCL", 3: "I2C_SDA", 4: "VCC_3V3", 5: "VCC_3V3",
            6: "IMU_INT", 7: "", 8: "GND", 9: "GND", 10: "", 11: "", 12: "",
            13: "GND", 14: "VCC_3V3"
        }
        pads = []
        for i in range(1, 8):
            pads.append((str(i), -1.05, -1.5 + (i - 1) * 0.5, 0.45, 0.25, qmi_nets[i]))
        for i in range(8, 15):
            pads.append((str(i), 1.05, 1.5 - (i - 8) * 0.5, 0.45, 0.25, qmi_nets[i]))
        self.add_fp_raw(
            "U6", "QMI8658C", "Package_LGA:LGA-14_2.5x3mm_P0.5mm", "C3021082",
            x, y, rot, "F.Cu", pads,
            silk_lines=[(-1.25, -1.8, 1.25, -1.8), (-1.25, 1.8, 1.25, 1.8)],
            step_model="Package_LGA.3dshapes/Bosch_LGA-14_3x2.5mm_P0.5mm.step",
            step_rot=(0, 0, 90),
            pro=True, lite=False, note="6-Axis IMU (Pro only)", fanout_len=0.70
        )

    def add_opt3001_bcu(self, x, y, rot):
        pads = [
            ("1", -0.9,  0.65, 0.5, 0.35, "VCC_3V3"),
            ("2", -0.9,  0.00, 0.5, 0.35, "VCC_3V3"),
            ("3", -0.9, -0.65, 0.5, 0.35, "GND"),
            ("4",  0.9, -0.65, 0.5, 0.35, "I2C_SCL"),
            ("5",  0.9,  0.00, 0.5, 0.35, "GND"),
            ("6",  0.9,  0.65, 0.5, 0.35, "I2C_SDA"),
        ]
        self.add_fp_raw(
            "U8", "OPT3001DNPR", "Package_SON:Texas_S-PDSO-N6", "C90462",
            x, y, rot, "B.Cu", pads,
            silk_lines=[(-1.0, -1.1, 1.0, -1.1), (-1.0, 1.1, 1.0, 1.1)],
            step_model="components/OPT3001_SON6.wrl",
            pro=True, lite=False, note="Ambient Lux Sensor on B.Cu (Pro only)", fanout_len=0.50
        )

    def add_sht40_bcu(self, x, y, rot):
        """Sensirion SHT40-AD1B-R2 DFN-4 (1.5x1.5mm) on B.Cu facing Front +Z vent away from C6 heat."""
        pads = [
            ("1", -0.7, -0.4, 0.50, 0.30, "I2C_SDA"),
            ("2", -0.7,  0.4, 0.50, 0.30, "I2C_SCL"),
            ("3",  0.7,  0.4, 0.50, 0.30, "VCC_3V3"),
            ("4",  0.7, -0.4, 0.50, 0.30, "GND"),
        ]
        fab = [(-0.75, -0.75, 0.75, -0.75), (0.75, -0.75, 0.75, 0.75),
               (0.75, 0.75, -0.75, 0.75), (-0.75, 0.75, -0.75, -0.75)]
        self.add_fp_raw(
            "U7", "SHT40-AD1B-R2", "Sensor_Humidity:Sensirion_DFN-4_1.5x1.5mm_P0.8mm_SHT4x_NoCentralPad",
            "C2909890",
            x, y, rot, "B.Cu", pads,
            silk_lines=[(-0.75, -0.86, 0.75, -0.86), (-0.75, 0.86, 0.75, 0.86)],
            fab_lines=fab,
            step_model="components/SHT40_DFN4.wrl",
            pro=True, lite=False, note="Front Temp/RH Sensor on B.Cu isolated from C6 heat (Pro only)", fanout_len=0.45
        )

    def add_pcf8563t(self, x, y, rot):
        p_nets = ["", "RTC_OSCI", "RTC_OSCO", "RTC_INT", "GND", "I2C_SDA", "I2C_SCL", "", "VCC_3V3"]
        pads = []
        for i in range(1, 5):
            pads.append((str(i), -2.8, -0.975 + (i - 1) * 0.65, 1.1, 0.38, p_nets[i]))
        for i in range(5, 9):
            pads.append((str(i), 2.8, 0.975 - (i - 5) * 0.65, 1.1, 0.38, p_nets[i]))
        self.add_fp_raw(
            "U9", "PCF8563T", "Package_SO:TSSOP-8_4.4x3mm_P0.65mm", "C7787",
            x, y, rot, "F.Cu", pads,
            silk_rects=[(-1.8, -1.5, 1.8, 1.5)],
            step_model=r"Package_SO.3dshapes\TSSOP-8_4.4x3mm_P0.65mm.step",
            pro=True, lite=False, note="External RTC (Pro only)", fanout_len=0.55
        )

    def add_st25dv04k(self, x, y, rot):
        p_nets = ["", "NFC_VEH", "NFC_AC0", "NFC_AC1", "GND", "I2C_SDA", "I2C_SCL", "NFC_GPO", "VCC_3V3"]
        pads = []
        for i in range(1, 5):
            pads.append((str(i), -1.4, -0.75 + (i - 1) * 0.5, 0.6, 0.26, p_nets[i]))
        for i in range(5, 9):
            pads.append((str(i), 1.4, 0.75 - (i - 5) * 0.5, 0.6, 0.26, p_nets[i]))
        self.add_fp_raw(
            "U10", "ST25DV04KC", "Package_SO:UFDFPN-8_2x3mm_P0.5mm", "C2908287",
            x, y, rot, "F.Cu", pads,
            silk_lines=[(-1.0, -1.4, 1.0, -1.4), (-1.0, 1.4, 1.0, 1.4)],
            step_model=r"Package_DFN_QFN.3dshapes\DFN-8-1EP_2x3mm_P0.5mm_EP0.61x2.2mm.step",
            pro=True, lite=False, note="Dynamic NFC Tag IC (Pro only)", fanout_len=0.65
        )

    def add_j_nfc(self, x, y, rot):
        # 4P 0.5mm bottom-entry ZIF at notch (32.5..37.5, 28.6..30.6)
        pads = [
            ("1", -0.75, -0.85, 0.30, 0.90, "NFC_AC0"),
            ("2", -0.25, -0.85, 0.30, 0.90, "NFC_AC0"),
            ("3",  0.25, -0.85, 0.30, 0.90, "NFC_AC1"),
            ("4",  0.75, -0.85, 0.30, 0.90, "NFC_AC1"),
            ("MP1", -1.9, 0.15, 0.70, 1.00, "GND"),
            ("MP2",  1.9, 0.15, 0.70, 1.00, "GND"),
        ]
        self.add_fp_raw(
            "J_NFC", "FPC_0.5mm_4P", "Connector_FFC-FPC:FPC_0.5mm_4P_Horizontal", "C510961",
            x, y, rot, "F.Cu", pads,
            silk_lines=[(-1.3, -0.1, 1.3, -0.1), (-1.3, 0.7, 1.3, 0.7)],
            step_model="components/FPC_0.5mm_4P_Horizontal.wrl",
            pro=True, lite=False, note="Screen-back NFC FPC socket (Pro only)", fanout_len=0.50
        )

    def add_sk6805_bcu(self, x, y, rot):
        pads = [
            ("1", -0.55, -0.55, 0.50, 0.50, "RGB_DIN"),
            ("2",  0.55, -0.55, 0.50, 0.50, "RGB_VDD"),
            ("3",  0.55,  0.55, 0.50, 0.50, ""),
            ("4", -0.55,  0.55, 0.50, 0.50, "GND"),
        ]
        self.add_fp_raw(
            "LED1", "SK6805-EC15", "LED_SMD:LED_SK6805_1515", "C2890035",
            x, y, rot, "B.Cu", pads,
            silk_lines=[(-0.95, 0.0, 0.95, 0.0)],
            step_model="components/SK6805_EC15.wrl",
            note="Addressable RGB LED on B.Cu", fanout_len=0.45
        )

    def add_typec_hro(self, x, y, rot=180):
        """
        Official HRO TYPE-C-31-M-12 (LCSC C165948) top-mount 16P Type-C receptacle.
        Mouth edge overhangs 1.25mm past Y_k = 0 (Y_c = +16.55) when placed at (x, 2.40, rot=180),
        leaving an exact 1.00mm front wall thickness on the enclosure (OUT_Y2 = +17.55).
        """
        pads = []
        # 16 electrical pins collapsed to 12/14 SMD pads matching KiCad official HRO TYPE-C-31-M-12
        pin_defs = [
            ("A1", -3.25, "GND", 0.60), ("A4", -2.45, "VBUS", 0.60),
            ("A5", -1.25, "CC1", 0.30), ("A6", -0.25, "USB_D+", 0.30),
            ("A7",  0.25, "USB_D-", 0.30), ("A8",  1.25, "", 0.30),
            ("A9",  2.45, "VBUS", 0.60), ("A12", 3.25, "GND", 0.60),
            ("B5",  1.75, "CC2", 0.30), ("B6",  0.75, "USB_D+", 0.30),
            ("B7", -0.75, "USB_D-", 0.30), ("B8", -1.75, "", 0.30),
        ]
        for pnum, px, pnet, pw in pin_defs:
            pads.append((pnum, px, -4.045, pw, 1.45, pnet, '"F.Cu" "F.Mask" "F.Paste"', "roundrect"))

        extra = [
            {"raw": f'\t\t(pad "" np_thru_hole circle (at -2.89 -2.60 {rot}) (size 0.65 0.65) (drill 0.65) (layers "*.Mask") (uuid "{u()}"))',
             "pnum": "NP1", "lx": -2.89, "ly": -2.60, "gw": 0.65, "gh": 0.65, "net": "", "layer": "ALL", "pad_type": "npth"},
            {"raw": f'\t\t(pad "" np_thru_hole circle (at 2.89 -2.60 {rot}) (size 0.65 0.65) (drill 0.65) (layers "*.Mask") (uuid "{u()}"))',
             "pnum": "NP2", "lx": 2.89, "ly": -2.60, "gw": 0.65, "gh": 0.65, "net": "", "layer": "ALL", "pad_type": "npth"},
            {"raw": f'\t\t(pad "SH" thru_hole oval (at -4.32 -3.13 {rot}) (size 1.0 2.1) (drill oval 0.6 1.7) (property pad_prop_mechanical) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (net {NET_MAP["GND"]} "GND") (uuid "{u()}"))',
             "pnum": "SH1", "lx": -4.32, "ly": -3.13, "gw": 1.0, "gh": 2.1, "net": "GND", "layer": "ALL", "pad_type": "th"},
            {"raw": f'\t\t(pad "SH" thru_hole oval (at 4.32 -3.13 {rot}) (size 1.0 2.1) (drill oval 0.6 1.7) (property pad_prop_mechanical) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (net {NET_MAP["GND"]} "GND") (uuid "{u()}"))',
             "pnum": "SH2", "lx": 4.32, "ly": -3.13, "gw": 1.0, "gh": 2.1, "net": "GND", "layer": "ALL", "pad_type": "th"},
            {"raw": f'\t\t(pad "SH" thru_hole oval (at -4.32 1.05 {rot}) (size 1.0 1.6) (drill oval 0.6 1.2) (property pad_prop_mechanical) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (net {NET_MAP["GND"]} "GND") (uuid "{u()}"))',
             "pnum": "SH3", "lx": -4.32, "ly": 1.05, "gw": 1.0, "gh": 1.6, "net": "GND", "layer": "ALL", "pad_type": "th"},
            {"raw": f'\t\t(pad "SH" thru_hole oval (at 4.32 1.05 {rot}) (size 1.0 1.6) (drill oval 0.6 1.2) (property pad_prop_mechanical) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (net {NET_MAP["GND"]} "GND") (uuid "{u()}"))',
             "pnum": "SH4", "lx": 4.32, "ly": 1.05, "gw": 1.0, "gh": 1.6, "net": "GND", "layer": "ALL", "pad_type": "th"},
        ]
        self.add_fp_raw(
            "J1", "TYPE-C-31-M-12", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "C165948",
            x, y, rot, "F.Cu", pads,
            silk_lines=[(-5.05, -1.80, -5.05, 1.90), (5.05, -1.80, 5.05, 1.90)],
            step_model="components/HRO_TYPE-C-31-M-12.wrl",
            note="Top-mount 16P USB-C (Basic Part)", fanout_len=0.75, extra_pad_sexps=extra
        )

    def add_sw_slide(self, x, y, rot):
        pads = [
            ("1", -2.0, 0.0, 0.8, 1.5, ""),
            ("2",  0.0, 0.0, 0.8, 1.5, "VCC_SYS_IN"),
            ("3",  2.0, 0.0, 0.8, 1.5, "VCC_SYS"),
            ("SH1", -4.0, 0.0, 1.2, 1.5, "GND"),
            ("SH2",  4.0, 0.0, 1.2, 1.5, "GND"),
        ]
        self.add_fp_raw(
            "SW1", "MSK12C02", "Button_Switch_SMD:SW_SPDT_PCM12", "C431540",
            x, y, rot, "F.Cu", pads,
            silk_lines=[(-4.5, 1.25, 4.5, 1.25)],
            step_model=r"Button_Switch_SMD.3dshapes\SW_SPDT_PCM12.step",
            step_rot=(0, 0, 180),
            note="Hard Power Cutoff Switch"
        )

    def add_sw_tactile(self, ref, x, y, rot, net_sig):
        pads = [
            ("1", -1.7, 0.0, 0.9, 1.7, net_sig),
            ("2",  1.7, 0.0, 0.9, 1.7, "GND"),
        ]
        self.add_fp_raw(
            ref, "B3U-3000P", "Button_Switch_SMD:SW_SPST_B3U-3000P", "C135850",
            x, y, rot, "F.Cu", pads,
            silk_lines=[(-1.1, 1.4, 1.1, 1.4)],
            step_model=r"Button_Switch_SMD.3dshapes\SW_SPST_B3U-3000P.step",
            note="Side Tactile Button"
        )

    def add_jst_sh_2p(self, x, y, rot=270):
        """
        JST SH 1.0mm 2P horizontal SMD battery connector (SM02B-SRSS-TB, LCSC C160402).
        At rot=270 on bottom-left (8.6, 27.7), plug entry faces outward (-X_k = +X_c)
        directly into the EPD-FPC-side battery wire channel!
        """
        pads = [
            ("1", -0.5, -2.0, 0.60, 1.55, "BAT_RAW", '"F.Cu" "F.Mask" "F.Paste"', "roundrect"),
            ("2",  0.5, -2.0, 0.60, 1.55, "GND", '"F.Cu" "F.Mask" "F.Paste"', "roundrect"),
            ("MP1", -1.8, 1.875, 1.20, 1.80, "GND", '"F.Cu" "F.Mask" "F.Paste"', "roundrect"),
            ("MP2",  1.8, 1.875, 1.20, 1.80, "GND", '"F.Cu" "F.Mask" "F.Paste"', "roundrect"),
        ]
        silk = [
            (-2.0, -1.675, -1.05, -1.675), (1.05, -1.675, 2.0, -1.675),
            (-2.0, -1.675, -2.0, 0.75), (2.0, -1.675, 2.0, 0.75),
            (-0.95, 2.575, 0.95, 2.575),
        ]
        fab = [
            (-2.0, -1.675, 2.0, -1.675), (2.0, -1.675, 2.0, 2.575),
            (2.0, 2.575, -2.0, 2.575), (-2.0, 2.575, -2.0, -1.675),
        ]
        self.add_fp_raw(
            "J_BAT", "SM02B-SRSS-TB",
            "Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal",
            "C160402",
            x, y, rot, "F.Cu", pads,
            silk_lines=silk, fab_lines=fab,
            step_model="Connector_JST.3dshapes/JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal.step",
            note="JST SH 1.0mm 2P LiPo Battery Connector", fanout_len=0.0
        )

    def add_epd_connector(self):
        epd_nets = [
            "", "", "EPD_GDR", "EPD_RESE", "EPD_VGL", "EPD_VGH", "", "", "GND",
            "EPD_BUSY", "EPD_RST", "EPD_DC", "EPD_CS", "EPD_SCK", "EPD_DIN",
            "VCC_3V3", "VCC_3V3", "GND", "EPD_VDD", "EPD_VPP", "EPD_VSH1",
            "PREVGH", "EPD_VSL", "PREVGL", "EPD_VCOM"
        ]
        if self.variant == "zif":
            pads = []
            for i in range(1, 25):
                py = -5.75 + (i - 1) * 0.5
                pads.append((str(i), 1.4, py, 1.3, 0.28, epd_nets[i]))
            pads.append(("MP1", -1.2, -7.0, 1.4, 1.8, "GND"))
            pads.append(("MP2", -1.2,  7.0, 1.4, 1.8, "GND"))
            self.add_fp_raw(
                "J_EPD_B", "AFC24-S24FIC-00", "Connector_FFC-FPC:FPC_0.5mm_24P_DualContact", "C262292",
                8.8, 15.3, 0, "F.Cu", pads,
                silk_lines=[(-0.2, -7.8, 2.1, -7.8), (-0.2, 7.8, 2.1, 7.8)],
                step_model="Connector_FFC-FPC.3dshapes/Hirose_FH12-24S-0.5SH_1x24-1MP_P0.50mm_Horizontal.step",
                step_offset=(-0.4, 0, 0),
                step_rot=(0, 0, 90),
                note="0.5mm 24P Dual-Contact ZIF", fanout_len=0.80
            )
        else:
            pads = []
            for i in range(1, 25):
                py = -9.2 + (i - 1) * 0.8
                pads.append((str(i), 0.0, py, 2.8, 0.50, epd_nets[i]))
            self.add_fp_raw(
                "J_EPD_A", "EPD_0.8mm_24P", "Adapter:0.8mm_24P_ENIG", "DNP",
                12.0, 15.3, 0, "F.Cu", pads,
                silk_lines=[(-1.6, -10.2, 1.6, -10.2), (-1.6, 10.2, 1.6, 10.2)],
                in_bom=False,
                note="0.8mm 24P ENIG Solder Fingers", fanout_len=0.70
            )

    def populate(self):
        # 1. Zone 1: EPD Connector
        self.add_epd_connector()

        # 2. Zone 2: Top Edge Controls (identical X/Y coordinates for ZIF & Solder!)
        self.add_sw_slide(18.5, 1.6, 0)
        self.add_sw_tactile("SW2", 27.5, 1.5, 0, "SW2_BOOT")
        self.add_typec_hro(37.0, 2.40, 180)
        self.add_sw_tactile("SW3", 46.5, 1.5, 0, "SW3_BTN")

        # 3. Zone 3: EPD Boost Driver
        self.add_chip2("L1", "68uH", "3012", "C497561", 17.5, 7.2, 0, "VCC_3V3", "EPD_SW", note="EPD Boost Inductor")
        self.add_chip2("C1", "4.7uF", "0603", "C19666", 18.5, 4.1, 0, "VCC_3V3", "GND")
        self.add_sot23_3("Q1", "AO3400A", "C20917", 17.5, 11.4, 0, "EPD_GDR", "EPD_RESE", "EPD_SW", note="EPD Boost N-MOS")
        self.add_chip2("R9", "10k", "0402", "C25744", 21.2, 9.6, 0, "EPD_GDR", "GND")
        self.add_chip2("R12", "2.2R", "0603", "C23345", 21.2, 12.2, 0, "EPD_RESE", "GND")
        self.add_chip2("D1", "MBR0540", "SOD-123F", "C77337", 17.8, 15.8, 0, "EPD_SW", "PREVGH")
        self.add_chip2("D4", "MBR0540", "SOD-123F", "C77337", 17.8, 19.6, 0, "EPD_CP", "GND")
        self.add_chip2("D3", "MBR0540", "SOD-123F", "C77337", 17.8, 23.4, 0, "PREVGL", "EPD_CP")
        self.add_chip2("C2", "4.7uF_50V", "0805", "C98192", 17.8, 27.2, 0, "EPD_SW", "EPD_CP")

        epd_caps = [
            ("C5", "EPD_VGL", "C15849", 7.8),
            ("C6", "EPD_VGH", "C15849", 10.0),
            ("C7", "VCC_3V3", "C15849", 12.2),
            ("C8", "EPD_VDD", "C15849", 14.4),
            ("C9", "EPD_VPP", "C15849", 16.6),
            ("C10", "EPD_VSH1", "C15849", 18.8),
            ("C11", "PREVGH", "C15849", 21.0),
            ("C12", "EPD_VSL", "C15849", 23.2),
            ("C13", "PREVGL", "C15849", 25.4),
            ("C14", "EPD_VCOM", "C15849", 27.6),
        ]
        for cref, cnet, clcsc, cy in epd_caps:
            self.add_chip2(cref, "1uF_50V", "0603", clcsc, 24.5, cy, 0, cnet, "GND")

        # 4. Zone 4: USB ESD, Charger, Power Path, LDO, Fuel Gauge, ADC, NFC Conn, Battery Pads
        self.add_chip2("R7", "5.1k", "0402", "C25905", 30.6, 7.6, 90, "CC1", "GND")
        self.add_chip2("R8", "5.1k", "0402", "C25905", 42.9, 7.4, 90, "CC2", "GND")
        self.add_sot23_6("U2", "USBLC6-2SC6", "C7519", 37.0, 11.6, 0,
                         "USB_D+", "GND", "USB_D-", "USB_D-", "VBUS", "USB_D+", note="USB ESD")

        # TP4054 + Power Path
        self.add_sot23_5("U3", "TP4054", "C382138", 30.8, 13.6, 0,
                         "CHG_STAT", "GND", "BAT_RAW", "TP4054_PROG", "VBUS", note="300mA LiPo Charger")
        self.add_chip2("R_ISET", "3.3k", "0402", "C25890", 30.8, 16.8, 0, "TP4054_PROG", "GND")
        self.add_chip2("C_VBUS", "4.7uF", "0603", "C19666", 27.8, 10.6, 90, "VBUS", "GND")
        self.add_chip2("C_BAT", "10uF", "0603", "C19702", 27.8, 15.0, 90, "BAT_RAW", "GND")

        self.add_chip2("D5", "MBR0540", "SOD-123F", "C77337", 36.8, 15.0, 0, "VBUS", "VCC_SYS_IN", note="Power-path Diode")
        self.add_sot23_3("Q3", "AO3401A", "C15127", 36.8, 18.8, 0, "VBUS", "VCC_SYS_IN", "BAT_RAW", note="Power-path P-MOS")
        self.add_chip2("R_PP", "100k", "0402", "C2889345", 40.6, 17.8, 90, "VBUS", "GND")

        # 3.3V LDO
        self.add_sot23_5("U5", "ME6211C33M5G", "C82942", 30.8, 21.8, 0,
                         "VCC_SYS", "GND", "VCC_SYS", "GND", "VCC_3V3", note="3.3V 500mA LDO")
        self.add_chip2("C24", "10uF", "0603", "C19702", 27.8, 20.8, 90, "VCC_SYS", "GND")
        self.add_chip2("C25", "10uF", "0603", "C19702", 27.8, 24.4, 90, "VCC_3V3", "GND")

        # Pro Fuel Gauge MAX17048 + Lite ADC Divider
        self.add_max17048(36.8, 22.8, 0)
        self.add_chip2("C_FG", "0.1uF", "0402", "C1525", 40.2, 22.6, 90, "BAT_RAW", "GND", pro=True, lite=False)
        self.add_chip2("R_ADC1", "1M", "0402", "C26083", 40.5, 25.0, 0, "BAT_RAW", "VBAT_ADC", pro=False, lite=True, note="Lite ADC divider")
        self.add_chip2("R_ADC2", "1M", "0402", "C26083", 40.5, 26.8, 0, "VBAT_ADC", "GND", pro=False, lite=True)
        self.add_chip2("C_ADC", "0.1uF", "0402", "C1525", 40.5, 28.6, 0, "VBAT_ADC", "GND", pro=False, lite=True)

        # J_NFC & JST SH 1.0mm 2P Battery Connector (bottom-left on F.Cu, plug opening faces -X_k = +X_c EPD-side wire trench!)
        self.add_j_nfc(35.0, 27.3, 0)
        self.add_jst_sh_2p(8.6, 27.7, 270)

        # 5. Zone 5: ESP32-C6FH8 Bare SoC + Crystals + RF Match + Sensors
        self.add_esp32_c6fh8(50.8, 13.6, 270)
        self.add_xtal_40mhz(58.4, 13.6, 90)
        self.add_chip2("L_XTAL", "24nH", "0402", "C20613007", 58.2, 10.6, 0, "XTAL_P_RAW", "XTAL_P", note="40MHz Harmonic Choke")
        self.add_chip2("C_X1", "12pF", "0402", "C1547", 59.0, 17.0, 0, "XTAL_P", "GND")
        self.add_chip2("C_X2", "12pF", "0402", "C1547", 56.8, 17.4, 0, "XTAL_N", "GND")

        # RF CLCCL Matching -> ANT1 (RF_ANT pin 1 of U1 is at 50.8+1.75=52.55, 13.6-2.45=11.15)
        self.add_chip2("C_M1", "1.0pF", "0402", "C1550", 54.0, 8.8, 270, "RF_ANT", "GND", note="RF Shunt C1")
        self.add_chip2("L_M1", "2.7nH", "0402", "C1332386", 55.6, 6.8, 0, "RF_ANT", "RF_NODE1", note="RF Series L1")
        self.add_chip2("C_M2", "1.8pF", "0402", "C1553", 57.2, 8.8, 270, "RF_NODE1", "GND", note="RF Shunt C2")
        self.add_ant_ceramic(61.6, 4.0, 0)
        self.add_chip2("R_ANT_GND", "0R", "0402", "C17168", 63.05, 9.6, 270, "ANT_TERM", "GND", note="0R for RFANT3216120A5T / DNP for 2450AT")

        # C6 Decoupling, EN RC, Y_C6 (keep X=43.8..48.0, Y=11.0..17.0 wide open in front of U1 left pins!)
        self.add_chip2("C_RF1", "0.1uF", "0402", "C1525", 50.8, 8.0, 0, "VCC_3V3", "GND")
        self.add_chip2("C_RF2", "10uF", "0603", "C19702", 48.0, 7.8, 0, "VCC_3V3", "GND")
        self.add_chip2("C15", "0.1uF", "0402", "C1525", 45.8, 10.8, 0, "VCC_3V3", "GND")
        self.add_chip2("C16", "0.1uF", "0402", "C1525", 45.8, 17.6, 0, "VCC_3V3", "GND")
        self.add_chip2("R1", "10k", "0402", "C25744", 49.0, 5.8, 0, "VCC_3V3", "CHIP_PU")
        self.add_chip2("C3", "1uF", "0402", "C5137499", 51.6, 5.8, 0, "CHIP_PU", "GND")

        self.add_chip2("Y_C6", "32.768kHz", "3215", "C32346", 44.8, 5.2, 0, "XTAL_32K_P", "XTAL_32K_N", note="C6 32kHz XTAL (Both Pro & Lite)")
        self.add_chip2("C_32K1", "12pF", "0402", "C1547", 44.1, 7.6, 270, "XTAL_32K_P", "GND")
        self.add_chip2("C_32K2", "12pF", "0402", "C1547", 45.5, 7.6, 270, "XTAL_32K_N", "GND")

        # SW2 Wake Diode + Pullups placed right beside SW2 in open Zone 2 bay -> leaves Zone 5 left corridor wide open!
        self.add_chip2("D2", "BAT54WS", "SOD-323", "C124205", 25.8, 6.8, 0, "SW2_WAKE", "SW2_BOOT", note="SW2 Deep-Sleep Wake Isolation")
        self.add_chip2("R_SW2W", "10k", "0402", "C25744", 28.8, 7.6, 270, "SW2_WAKE", "VCC_3V3")
        self.add_chip2("R_SW2B", "10k", "0402", "C25744", 25.8, 4.6, 0, "SW2_BOOT", "VCC_3V3")
        self.add_chip2("R_SW3", "10k", "0402", "C25744", 48.2, 3.6, 180, "VCC_3V3", "SW3_BTN")
        self.add_sot23_3("Q2", "AO3401A", "C15127", 60.2, 21.4, 0, "RGB_PWR_EN", "VCC_3V3", "RGB_VDD", note="RGB Sleep Power Cutoff")
        self.add_chip2("R_RGB_PU", "100k", "0402", "C2889345", 60.2, 24.4, 0, "VCC_3V3", "RGB_PWR_EN")

        # I2C Pullups tucked between U6 & U10 + Sensor Pullups (leaves Y=16.2..19.5 wide open under U1!)
        self.add_chip2("R2", "4.7k", "0402", "C25900", 49.0, 19.6, 90, "VCC_3V3", "I2C_SDA")
        self.add_chip2("R3", "4.7k", "0402", "C25900", 50.4, 19.6, 90, "VCC_3V3", "I2C_SCL")
        self.add_chip2("R11", "10k", "0402", "C25744", 42.6, 24.4, 90, "VCC_3V3", "FG_ALRT", pro=True, lite=False)
        self.add_chip2("R21", "10k", "0402", "C25744", 45.6, 24.4, 0, "VCC_3V3", "RTC_INT", pro=True, lite=False)
        self.add_chip2("R23", "10k", "0402", "C25744", 56.6, 24.4, 0, "VCC_3V3", "NFC_GPO", pro=True, lite=False)

        # Pro Sensors: U6 QMI8658C, U10 ST25DV04KC, U9 PCF8563T + Y_RTC
        self.add_qmi8658c(45.4, 21.2, 0)
        self.add_chip2("C28", "0.1uF", "0402", "C1525", 48.9, 21.6, 90, "GND", "VCC_3V3", pro=True, lite=False)

        self.add_st25dv04k(53.4, 21.4, 0)
        self.add_chip2("C32", "0.1uF", "0402", "C1525", 53.0, 24.8, 0, "NFC_VEH", "GND", pro=True, lite=False)
        self.add_chip2("C33", "0.1uF", "0402", "C1525", 60.2, 27.6, 0, "VCC_3V3", "GND", pro=True, lite=False)

        self.add_pcf8563t(45.6, 27.6, 0)
        self.add_chip2("Y_RTC", "32.768kHz", "3215", "C32346", 52.6, 27.8, 0, "RTC_OSCI", "RTC_OSCO", pro=True, lite=False, note="PCF8563T 32kHz XTAL (Pro only)")
        self.add_chip2("C31", "0.1uF", "0402", "C1525", 56.8, 27.8, 90, "VCC_3V3", "GND", pro=True, lite=False)

        # 6. Zone 6: Left Bezel Wing (B.Cu facing Front +Z, thermally isolated from F.Cu C6/PMIC)
        self.add_sk6805_bcu(62.2, 12.2, 0)
        self.add_chip2("C34", "0.1uF", "0402", "C1525", 62.2, 14.4, 0, "RGB_VDD", "GND", layer="B.Cu")
        self.add_opt3001_bcu(62.2, 18.2, 0)
        self.add_chip2("C30", "0.1uF", "0402", "C1525", 62.2, 20.8, 0, "VCC_3V3", "GND", layer="B.Cu", pro=True, lite=False)
        self.add_sht40_bcu(62.2, 23.8, 0)


# ---------------------------------------------------------------------------
# High-Precision Obstacle-Aware 4-Layer A* Router (0.05 mm / 2 mil grid)
# ---------------------------------------------------------------------------
class MultiLayerRouter:
    def __init__(self, pads_info: list[dict], variant: str):
        self.res = 0.05  # Exact 0.50mm pin-pitch compatible grid (1301 x 613)
        self.nx = int(round(BOARD_W / self.res)) + 1
        self.ny = int(round(BOARD_H / self.res)) + 1
        self.layers = ["F.Cu", "B.Cu"]
        # Flat 1D int lists per layer for C-speed indexing
        sz = self.nx * self.ny
        self.cu = [[0] * sz for _ in range(2)]
        self.halo = [[0] * sz for _ in range(2)]
        self.vias_pos: list[tuple[float, float, str]] = []
        self.segments: list[tuple[str, str, float, float, float, float, float]] = []
        self.pads_info = pads_info
        self.variant = variant
        self.pad_exits: dict[tuple[str, str], tuple[float, float]] = {}
        self.pad_exit_layers: dict[tuple[str, str], int] = {}
        self._mark_static_obstacles()
        self._emit_explicit_rf_and_fanout()

    def _gx(self, x: float) -> int:
        return max(0, min(self.nx - 1, int(round(x / self.res))))

    def _gy(self, y: float) -> int:
        return max(0, min(self.ny - 1, int(round(y / self.res))))

    def _paint_copper_box(self, li: int, x1: float, y1: float, x2: float, y2: float, nid: int, clr: float):
        ny = self.ny
        cu_l = self.cu[li]
        ha_l = self.halo[li]
        ix1, ix2 = self._gx(x1 - clr), self._gx(x2 + clr)
        iy1, iy2 = self._gy(y1 - clr), self._gy(y2 + clr)
        for ix in range(ix1, ix2 + 1):
            wx = ix * self.res
            in_x = (x1 - 1e-4 <= wx <= x2 + 1e-4)
            dx = 0.0 if in_x else (x1 - wx if wx < x1 else wx - x2)
            base = ix * ny
            for iy in range(iy1, iy2 + 1):
                wy = iy * self.res
                in_y = (y1 - 1e-4 <= wy <= y2 + 1e-4)
                dy = 0.0 if in_y else (y1 - wy if wy < y1 else wy - y2)
                idx = base + iy
                if in_x and in_y:
                    cu_l[idx] = nid
                elif math.hypot(dx, dy) <= clr + 1e-4:
                    cur_h = ha_l[idx]
                    if cur_h == 0:
                        ha_l[idx] = nid
                    elif cur_h != nid:
                        ha_l[idx] = -1

    def _paint_copper_seg(self, li: int, x1: float, y1: float, x2: float, y2: float, w: float, nid: int, clr: float):
        ny = self.ny
        cu_l = self.cu[li]
        ha_l = self.halo[li]
        r_cu = w * 0.5
        r_tot = r_cu + clr
        min_x, max_x = min(x1, x2) - r_tot, max(x1, x2) + r_tot
        min_y, max_y = min(y1, y2) - r_tot, max(y1, y2) + r_tot
        vx, vy = x2 - x1, y2 - y1
        seg_l2 = vx * vx + vy * vy
        for ix in range(self._gx(min_x), self._gx(max_x) + 1):
            px = ix * self.res
            base = ix * ny
            for iy in range(self._gy(min_y), self._gy(max_y) + 1):
                py = iy * self.res
                if seg_l2 < 1e-9:
                    d = math.hypot(px - x1, py - y1)
                else:
                    t = max(0.0, min(1.0, ((px - x1) * vx + (py - y1) * vy) / seg_l2))
                    d = math.hypot(px - (x1 + t * vx), py - (y1 + t * vy))
                idx = base + iy
                if d <= r_cu + 0.015:
                    cu_l[idx] = nid
                elif d <= r_tot:
                    cur_h = ha_l[idx]
                    if cur_h == 0:
                        ha_l[idx] = nid
                    elif cur_h != nid:
                        ha_l[idx] = -1

    def _paint_via(self, x: float, y: float, nid: int, clr: float = 0.16):
        ny = self.ny
        r_cu = 0.275
        r_tot = r_cu + clr
        ix1, ix2 = self._gx(x - r_tot), self._gx(x + r_tot)
        iy1, iy2 = self._gy(y - r_tot), self._gy(y + r_tot)
        for li in range(2):
            cu_l = self.cu[li]
            ha_l = self.halo[li]
            for ix in range(ix1, ix2 + 1):
                px = ix * self.res
                base = ix * ny
                for iy in range(iy1, iy2 + 1):
                    py = iy * self.res
                    d = math.hypot(px - x, py - y)
                    idx = base + iy
                    if d <= r_cu + 0.015:
                        cu_l[idx] = nid
                    elif d <= r_tot:
                        cur_h = ha_l[idx]
                        if cur_h == 0:
                            ha_l[idx] = nid
                        elif cur_h != nid:
                            ha_l[idx] = -1

    def _mark_static_obstacles(self):
        m = 0.42
        for li in range(2):
            self._paint_copper_box(li, 0, 0, BOARD_W, m, -1, 0.0)
            self._paint_copper_box(li, 0, BOARD_H - m, BOARD_W, BOARD_H, -1, 0.0)
            self._paint_copper_box(li, 0, 0, m, BOARD_H, -1, 0.0)
            self._paint_copper_box(li, BOARD_W - m, 0, BOARD_W, BOARD_H, -1, 0.0)
            self._paint_copper_box(li, 32.08, 28.18, 37.92, BOARD_H, -1, 0.0)
            # J1 NPTH drill holes (0.65mm drill -> radius 0.325 + 0.25 hole_clr + 0.10 margin = 0.68mm box)
            for npx in (37.0 - 2.89, 37.0 + 2.89):
                self._paint_copper_box(li, npx - 0.68, 5.00 - 0.68, npx + 0.68, 5.00 + 0.68, -1, 0.0)
            # ANT1 Keepout: strictly block non-RF routing across (58.6..65.0, 0..8.6)
            self._paint_copper_box(li, 58.6, 0.0, BOARD_W, 8.6, -1, 0.0)
            # EPD-FPC + J_BAT side PCB cutout slot keepout (keep 0.42mm copper clearance)
            if self.variant == "zif":
                self._paint_copper_box(li, 0.0, 5.38, 3.62, BOARD_H, -1, 0.0)
            else:
                self._paint_copper_box(li, 0.0, 4.38, 5.22, 24.30, -1, 0.0)
                self._paint_copper_box(li, 0.0, 23.80, 3.62, BOARD_H, -1, 0.0)
        # Keep traces out of U10 package interior on F.Cu so GND/signals don't pinch pins 4 or 7
        self._paint_copper_box(0, 52.5, 20.4, 54.3, 22.3, -1, 0.0)

        # Paint every component pad with conservative clearance (0.175mm general, 0.145mm inside 0.5mm pitch pins, 0.20mm for NC)
        dense_refs = {"U1", "J_EPD_B", "J_EPD_A", "U4", "U6", "U10", "U9", "U8", "U7", "J_NFC", "J1"}
        med_refs = {"U8", "U7", "J_NFC"}
        for p in self.pads_info:
            li = 0 if p["layer"] == "F.Cu" else 1
            nid = NET_MAP.get(p["net"], 0) if p["net"] else -1
            if nid == 0:
                nid = -1
            if p["ref"] in med_refs and p["pad_type"] == "smd" and p["net"]:
                pad_clr = 0.155
            elif p["ref"] in dense_refs and p["pad_type"] == "smd" and p["net"] and p["pad"] != "9":
                pad_clr = 0.145
            else:
                pad_clr = 0.19 if nid == -1 else 0.165
            self._paint_copper_box(li, p["x"] - p["w"]/2, p["y"] - p["h"]/2,
                                   p["x"] + p["w"]/2, p["y"] + p["h"]/2, nid, pad_clr)

        # Pre-place U1 EP 3x3 thermal GND vias BEFORE signal routing so B.Cu traces never cross through them!
        nid_gnd = NET_MAP["GND"]
        for p in self.pads_info:
            if p["ref"] == "U1" and p["pad"] == "33":
                for dx in (-0.85, 0.0, 0.85):
                    for dy in (-0.85, 0.0, 0.85):
                        vx, vy = p["x"] + dx, p["y"] + dy
                        self.vias_pos.append((vx, vy, "GND"))
                        self._paint_via(vx, vy, nid_gnd, 0.175)

    def _emit_explicit_rf_and_fanout(self):
        # RF_ANT enters C_M1.1 (54.0, 8.35) cleanly from the LEFT without touching C_M1.2 GND (54.0, 9.25)!
        rf_segs = [
            ("F.Cu", "RF_ANT", 0.25, 52.55, 11.15, 52.55, 8.35),
            ("F.Cu", "RF_ANT", 0.25, 52.55, 8.35, 54.00, 8.35),
            ("F.Cu", "RF_ANT", 0.25, 54.00, 8.35, 54.00, 6.80),
            ("F.Cu", "RF_ANT", 0.25, 54.00, 6.80, 55.15, 6.80),
            ("F.Cu", "RF_NODE1", 0.28, 56.05, 6.80, 57.20, 6.80),
            ("F.Cu", "RF_NODE1", 0.25, 57.20, 6.80, 57.20, 8.35),
            ("F.Cu", "RF_NODE1", 0.28, 57.20, 6.80, 59.00, 5.00),
            ("F.Cu", "RF_NODE1", 0.28, 59.00, 5.00, 60.15, 4.00),
            ("F.Cu", "ANT_TERM", 0.28, 63.05, 4.00, 63.05, 9.15),
        ]
        for lyr, net, w, x1, y1, x2, y2 in rf_segs:
            self.segments.append((lyr, net, w, x1, y1, x2, y2))
            self._paint_copper_seg(0, x1, y1, x2, y2, w, NET_MAP[net], 0.175)

        for p in self.pads_info:
            if p["fanout_len"] <= 0.0 or not p["net"] or p["net"] in ("RF_ANT", "RF_NODE1", "ANT_TERM", "GND", "VCC_3V3"):
                continue
            if p["ref"] == "U1" and p["pad"] == "33":
                continue
            if p["w"] > p["h"] + 1e-3:
                dx = p["x"] - p["body_cx"]
                ux, uy = (1.0 if dx >= 0 else -1.0), 0.0
            else:
                dy = p["y"] - p["body_cy"]
                ux, uy = 0.0, (1.0 if dy >= 0 else -1.0)
            # Dual-row escape for 24/32-pin U1, J_EPD_B (0.5mm), J_EPD_A (0.8mm):
            if p["ref"] in ("U1", "J_EPD_B", "J_EPD_A") and p["pad"].isdigit():
                pnum_i = int(p["pad"])
                if pnum_i % 2 == 1:
                    v_off = 2.00 if p["ref"] == "J_EPD_A" else (1.25 if p["ref"] == "J_EPD_B" else 0.95)
                    vx = round((p["x"] + ux * v_off) / self.res) * self.res
                    vy = round((p["y"] + uy * v_off) / self.res) * self.res
                    nid = NET_MAP[p["net"]]
                    self.segments.append((p["layer"], p["net"], 0.14, p["x"], p["y"], vx, vy))
                    self._paint_copper_seg(0, p["x"], p["y"], vx, vy, 0.14, nid, 0.14)
                    if self._can_via(self._gx(vx), self._gy(vy), nid, strict_r2=68):
                        self.vias_pos.append((vx, vy, p["net"]))
                        self._paint_via(vx, vy, nid, 0.15)
                        ex_b = max(0.75, min(BOARD_W - 0.75, round((vx + ux * 0.90) / self.res) * self.res))
                        ey_b = max(0.75, min(BOARD_H - 0.75, round((vy + uy * 0.90) / self.res) * self.res))
                        self.segments.append(("B.Cu", p["net"], 0.14, vx, vy, ex_b, ey_b))
                        self._paint_copper_seg(1, vx, vy, ex_b, ey_b, 0.14, nid, 0.155)
                        self.pad_exits[(p["ref"], p["pad"])] = (ex_b, ey_b)
                        self.pad_exit_layers[(p["ref"], p["pad"])] = 1
                    else:
                        self.pad_exits[(p["ref"], p["pad"])] = (vx, vy)
                    continue
                else:
                    stub = 2.60 if p["ref"] == "J_EPD_A" else (1.75 if p["ref"] == "J_EPD_B" else 1.45)
            else:
                half_ext = (p["w"] * 0.5) if abs(ux) > 0 else (p["h"] * 0.5)
                stub = max(0.35, half_ext + p["fanout_len"] - 0.35)
            ex = round((p["x"] + ux * stub) / self.res) * self.res
            ey = round((p["y"] + uy * stub) / self.res) * self.res
            ex = max(0.65, min(BOARD_W - 0.65, ex))
            ey = max(0.65, min(BOARD_H - 0.65, ey))
            if abs(ex - p["x"]) > 0.04 or abs(ey - p["y"]) > 0.04:
                w = 0.14
                li = 0 if p["layer"] == "F.Cu" else 1
                self.segments.append((p["layer"], p["net"], w, p["x"], p["y"], ex, ey))
                self._paint_copper_seg(li, p["x"], p["y"], ex, ey, w, NET_MAP[p["net"]], 0.145)
                self.pad_exits[(p["ref"], p["pad"])] = (ex, ey)

        # Lift congested U10.7 / U10.6 and U1.12 signal pins cleanly onto B.Cu so F.Cu stays free under U1 & around U10
        sig_lifts = [
            ("U10", "7", "NFC_GPO", 55.90, 20.95, 56.80, 20.55),
            ("U10", "6", "I2C_SCL", 56.25, 21.75, 57.00, 21.75),
            ("U1",  "12", "NFC_GPO", 45.70, 13.35, 45.00, 13.35),
        ]
        for ref, pno, net, vx, vy, bx, by in sig_lifts:
            if (ref, pno) not in self.pad_exits:
                continue
            nid = NET_MAP[net]
            ex, ey = self.pad_exits[(ref, pno)]
            if self._can_via(self._gx(vx), self._gy(vy), nid, strict_r2=68):
                self.segments.append(("F.Cu", net, 0.14, ex, ey, vx, vy))
                self._paint_copper_seg(0, ex, ey, vx, vy, 0.14, nid, 0.15)
                self.vias_pos.append((vx, vy, net))
                self._paint_via(vx, vy, nid, 0.155)
                self.segments.append(("B.Cu", net, 0.14, vx, vy, bx, by))
                self._paint_copper_seg(1, vx, vy, bx, by, 0.14, nid, 0.155)
                self.pad_exits[(ref, pno)] = (bx, by)
                self.pad_exit_layers[(ref, pno)] = 1

        # Tie local shared rail pairs and keep U1.20 / U10.4 connected to planes without shifting signal lanes
        pk = {(p["ref"], p["pad"]): p for p in self.pads_info}
        for r1, p1, r2, p2, net in [
            ("R2", "1", "R3", "1", "VCC_3V3"),
            ("C_32K1", "2", "C_32K2", "2", "GND"),
            ("U6", "4", "U6", "5", "VCC_3V3"),
            ("U6", "8", "U6", "9", "GND"),
        ]:
            if (r1, p1) in pk and (r2, p2) in pk:
                a, b = pk[(r1, p1)], pk[(r2, p2)]
                self.segments.append(("F.Cu", net, 0.14, a["x"], a["y"], b["x"], b["y"]))
                self._paint_copper_seg(0, a["x"], a["y"], b["x"], b["y"], 0.14, NET_MAP[net], 0.155)
                self.pad_exits[(r2, p2)] = (a["x"], a["y"])
        # Connect U6 GND pins (8, 9, 13) inside U6's pad-free center belly onto a single GND via
        if ("U6", "9") in pk and ("U6", "13") in pk and self._can_via(self._gx(45.40), self._gy(21.20), NET_MAP["GND"], strict_r2=82):
            gid = NET_MAP["GND"]
            for sx, sy, ex, ey in [
                (46.45, 22.20, 45.40, 22.20),
                (45.40, 22.20, 45.40, 21.20),
                (46.45, 20.20, 45.40, 20.20),
                (45.40, 20.20, 45.40, 21.20),
            ]:
                self.segments.append(("F.Cu", "GND", 0.14, sx, sy, ex, ey))
                self._paint_copper_seg(0, sx, sy, ex, ey, 0.14, gid, 0.155)
            self.vias_pos.append((45.40, 21.20, "GND"))
            self._paint_via(45.40, 21.20, gid, 0.195)
            for pno in ("8", "9", "13"):
                self.pad_exits[("U6", pno)] = (45.40, 21.20)
        p_u20 = pk.get(("U1", "20"))
        if p_u20:
            self.segments.append(("F.Cu", "VCC_3V3", 0.14, p_u20["x"], p_u20["y"], 50.55, 17.40))
            self._paint_copper_seg(0, p_u20["x"], p_u20["y"], 50.55, 17.40, 0.14, NET_MAP["VCC_3V3"], 0.145)
            self.pad_exits[("U1", "20")] = (50.55, 17.40)
        for ref, pno, net, vx, vy in [
            ("U10", "4", "GND", 52.00, 23.00),
            ("C28", "1", "GND", 48.00, 22.05),
            ("C_BAT", "2", "GND", 26.75, 14.225),
            ("C15", "2", "GND", 47.15, 10.80),
            ("U9", "8", "VCC_3V3", 47.20, 26.625),
        ]:
            pr = pk.get((ref, pno))
            sx, sy = self.pad_exits.get((ref, pno), (pr["x"], pr["y"])) if pr else (vx, vy)
            nid = NET_MAP[net]
            if pr and self._can_via(self._gx(vx), self._gy(vy), nid, strict_r2=82):
                if math.hypot(sx - vx, sy - vy) > 0.02:
                    self.segments.append(("F.Cu", net, 0.14, sx, sy, vx, vy))
                    self._paint_copper_seg(0, sx, sy, vx, vy, 0.14, nid, 0.165)
                self.vias_pos.append((vx, vy, net))
                self._paint_via(vx, vy, nid, 0.195)
                self.pad_exits[(ref, pno)] = (vx, vy)
            elif pr:
                print(f"  [WARN] Pre-plane via skipped for {net} ({ref}.{pno}) @ ({vx:.2f},{vy:.2f})")

        # Verified pin-exit / via escapes keeping crowded U1 south, U10, and R2/R3 alleys deadlock-free
        def _pre_seg(li: int, net: str, x1: float, y1: float, x2: float, y2: float, w: float = 0.14) -> None:
            lyr = "F.Cu" if li == 0 else "B.Cu"
            self.segments.append((lyr, net, w, x1, y1, x2, y2))
            self._paint_copper_seg(li, x1, y1, x2, y2, w, NET_MAP[net], max(0.165, w + 0.02))

        def _pre_via(net: str, vx: float, vy: float) -> None:
            self.vias_pos.append((vx, vy, net))
            self._paint_via(vx, vy, NET_MAP[net], 0.175)

        if ("J_BAT", "1") in pk:
            # Feed bottom-left JST SH1.0 BAT_RAW (10.60, 27.20) east past pin 2 before dropping onto B.Cu bottom edge
            _pre_seg(0, "BAT_RAW", 10.60, 27.20, 12.00, 27.20, 0.22)
            _pre_via("BAT_RAW", 12.00, 27.20)
            _pre_seg(1, "BAT_RAW", 12.00, 27.20, 12.00, 29.20, 0.22)
            _pre_seg(1, "BAT_RAW", 12.00, 29.20, 30.60, 29.20, 0.22)
            _pre_seg(1, "BAT_RAW", 30.60, 29.20, 30.60, 28.40, 0.22)
            _pre_via("BAT_RAW", 30.60, 28.40)
            self.pad_exits[("J_BAT", "1")] = (30.60, 28.40)
            self.pad_exit_layers[("J_BAT", "1")] = 0

        _pre_seg(0, "EPD_SCK", 52.55, 17.50, 54.00, 17.50)
        self.pad_exits[("U1", "24")] = (54.00, 17.50)
        self.pad_exit_layers[("U1", "24")] = 0

        _pre_seg(0, "I2C_SCL", 49.55, 17.50, 49.55, 18.30)
        _pre_seg(0, "I2C_SCL", 49.55, 18.30, 50.40, 19.15)
        self.pad_exits[("U1", "18")] = (50.40, 19.15)
        self.pad_exit_layers[("U1", "18")] = 0

        _pre_seg(0, "NFC_VEH", 50.75, 20.65, 51.35, 20.05)
        _pre_seg(0, "NFC_VEH", 51.35, 20.05, 52.80, 20.05)
        self.pad_exits[("U10", "1")] = (52.80, 20.05)
        self.pad_exit_layers[("U10", "1")] = 0

        _pre_seg(0, "NFC_AC0", 51.40, 21.15, 50.10, 21.15)
        _pre_via("NFC_AC0", 50.10, 21.15)
        _pre_seg(1, "NFC_AC0", 50.10, 21.15, 49.30, 21.95)
        _pre_seg(1, "NFC_AC0", 49.30, 21.95, 49.30, 23.60)
        self.pad_exits[("U10", "2")] = (49.30, 23.60)
        self.pad_exit_layers[("U10", "2")] = 1

        _pre_seg(0, "NFC_AC1", 50.75, 21.65, 50.10, 22.25)
        _pre_via("NFC_AC1", 50.10, 22.25)
        _pre_seg(1, "NFC_AC1", 50.10, 22.25, 50.10, 24.20)
        self.pad_exits[("U10", "3")] = (50.10, 24.20)
        self.pad_exit_layers[("U10", "3")] = 1

        _pre_seg(0, "I2C_SDA", 49.00, 19.15, 48.20, 19.15)
        _pre_via("I2C_SDA", 48.20, 19.15)
        _pre_seg(1, "I2C_SDA", 48.20, 19.15, 47.00, 17.95)
        _pre_seg(1, "I2C_SDA", 47.00, 17.95, 43.50, 17.95)
        self.pad_exits[("R2", "2")] = (43.50, 17.95)
        self.pad_exit_layers[("R2", "2")] = 1

    def _can_step(self, li: int, ix: int, iy: int, nid: int, track_r: int = 1) -> bool:
        nx_max, ny = self.nx, self.ny
        cu_l = self.cu[li]
        ha_l = self.halo[li]
        # Track center cell must be clear of foreign copper & halo; adjacent track_r cells clear of foreign copper
        for dx in range(-track_r, track_r + 1):
            nx = ix + dx
            if nx < 0 or nx >= nx_max:
                return False
            base = nx * ny
            for dy in range(-track_r, track_r + 1):
                nyy = iy + dy
                if nyy < 0 or nyy >= ny:
                    return False
                idx = base + nyy
                c = cu_l[idx]
                if c != 0 and c != nid:
                    return False
                h = ha_l[idx]
                if h != 0 and h != nid:
                    return False
        return True

    def _can_via(self, ix: int, iy: int, nid: int, strict_r2: int = 82) -> bool:
        vx, vy = ix * self.res, iy * self.res
        if vx < 0.7 or vy < 0.7 or vx > BOARD_W - 0.7 or vy > BOARD_H - 0.7:
            return False
        if vx >= 58.0 and vy <= 9.0:
            return False
        if 32.0 <= vx <= 38.0 and vy >= 27.5:
            return False
        for ox, oy, _ in self.vias_pos:
            if math.hypot(vx - ox, vy - oy) < 0.75:
                return False
        # Strict runtime via clearance: via drill r=0.15 + 0.25 hole_clr + margin = 0.45mm (d2 <= 82)
        ny = self.ny
        r = 9
        for li in range(2):
            cu_l = self.cu[li]
            for dx in range(-r, r + 1):
                nx = ix + dx
                if nx < 0 or nx >= self.nx:
                    return False
                base = nx * ny
                for dy in range(-r, r + 1):
                    if dx * dx + dy * dy > strict_r2:
                        continue
                    nyy = iy + dy
                    if nyy < 0 or nyy >= ny:
                        return False
                    c = cu_l[base + nyy]
                    if c != 0 and c != nid:
                        return False
        return True

    def _commit_path(self, pts: list[tuple[int, int, int]], net: str, width: float):
        if not pts:
            return
        nid = NET_MAP[net]
        seg_runs = []
        cur_run = [pts[0]]
        for k in range(1, len(pts)):
            if pts[k][0] != pts[k-1][0]:
                seg_runs.append(cur_run)
                vx, vy = pts[k][1] * self.res, pts[k][2] * self.res
                self.vias_pos.append((vx, vy, net))
                self._paint_via(vx, vy, nid, 0.175)
                cur_run = [pts[k]]
            else:
                cur_run.append(pts[k])
        seg_runs.append(cur_run)

        for run in seg_runs:
            if len(run) < 2:
                continue
            li = run[0][0]
            lname = self.layers[li]
            comp = [run[0]]
            for m in range(1, len(run) - 1):
                dx1 = run[m][1] - comp[-1][1]
                dy1 = run[m][2] - comp[-1][2]
                dx2 = run[m+1][1] - run[m][1]
                dy2 = run[m+1][2] - run[m][2]
                if dx1 * dy2 != dy1 * dx2 or (dx1 == 0 and dy1 == 0):
                    comp.append(run[m])
            comp.append(run[-1])
            for m in range(len(comp) - 1):
                x1, y1 = comp[m][1] * self.res, comp[m][2] * self.res
                x2, y2 = comp[m+1][1] * self.res, comp[m+1][2] * self.res
                if abs(x1 - x2) > 1e-4 or abs(y1 - y2) > 1e-4:
                    self.segments.append((lname, net, width, x1, y1, x2, y2))
                    self._paint_copper_seg(li, x1, y1, x2, y2, width, nid, 0.165)

    def _astar(self, start: tuple[int, int, int], targets: set[tuple[int, int, int]], net: str, width: float = 0.16, via_pen=20.0, w_h: float = 1.30, max_iters: int = 350000):
        nid = NET_MAP[net]
        track_r = 2 if width >= 0.17 else 1
        t_list = list(targets)
        def h(node):
            li, x, y = node
            best = 1e9
            for tli, tx, ty in t_list[:16]:
                d = abs(x - tx) + abs(y - ty) + (12 if li != tli else 0)
                if d < best:
                    best = d
            return best

        pq = [(w_h * h(start), 0.0, start, None)]
        g_cost = {start: 0.0}
        came = {}
        closed = set()
        dirs = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
                (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
        iters = 0
        while pq and iters < max_iters:
            iters += 1
            _, gc, cur, prev_dir = heapq.heappop(pq)
            if cur in closed:
                continue
            closed.add(cur)
            if cur in targets:
                path = [cur]
                while cur in came:
                    cur = came[cur]
                    path.append(cur)
                path.reverse()
                return path
            li, cx, cy = cur
            for dx, dy, step_c in dirs:
                nx, ny = cx + dx, cy + dy
                nxt = (li, nx, ny)
                if 0 <= nx < self.nx and 0 <= ny < self.ny and nxt not in closed:
                    if nxt in targets or self._can_step(li, nx, ny, nid, track_r=track_r):
                        turn_pen = 0.25 if (prev_dir is not None and prev_dir != (dx, dy)) else 0.0
                        lay_pen = 0.06 if li == 1 else 0.0
                        ng = gc + step_c + turn_pen + lay_pen
                        if ng < g_cost.get(nxt, 1e12):
                            g_cost[nxt] = ng
                            came[nxt] = cur
                            heapq.heappush(pq, (ng + w_h * h(nxt), ng, nxt, (dx, dy)))
            oli = 1 - li
            nxt_v = (oli, cx, cy)
            if nxt_v not in closed and self._can_via(cx, cy, nid):
                ng = gc + via_pen
                if ng < g_cost.get(nxt_v, 1e12):
                    g_cost[nxt_v] = ng
                    came[nxt_v] = cur
                    heapq.heappush(pq, (ng + w_h * h(nxt_v), ng, nxt_v, None))
        return None

    def _route_net_mst(self, net: str, width: float):
        pads = [p for p in self.pads_info if p["net"] == net and p["pad_type"] != "npth"]
        if len(pads) < 2:
            return
        # Always anchor MST at dense QFN / B.Cu-via escaped pad first so narrow chip exits route before outer jumps
        pads.sort(key=lambda p: (0 if p["ref"] == "U1" else (1 if p["fanout_len"] > 0 else 2)))
        def pnode(p):
            li = self.pad_exit_layers.get((p["ref"], p["pad"]), 0 if p["layer"] == "F.Cu" else 1)
            ex, ey = self.pad_exits.get((p["ref"], p["pad"]), (p["x"], p["y"]))
            return (li, self._gx(ex), self._gy(ey))

        connected = [pads[0]]
        remaining = pads[1:]
        connected_nodes = {pnode(pads[0])}

        while remaining:
            best_rp = None
            best_d = 1e9
            for rp in remaining:
                rx, ry = self.pad_exits.get((rp["ref"], rp["pad"]), (rp["x"], rp["y"]))
                for cp in connected:
                    cx, cy = self.pad_exits.get((cp["ref"], cp["pad"]), (cp["x"], cp["y"]))
                    d = math.hypot(rx - cx, ry - cy)
                    if d < best_d:
                        best_d = d
                        best_rp = rp
            remaining.remove(best_rp)
            start = pnode(best_rp)
            if start in connected_nodes:
                connected.append(best_rp)
                continue
            path = self._astar(start, connected_nodes, net, width=width)
            if path is None:
                # Try reverse search from each connected pad's exit (escapes narrow pin alleys at both ends!)
                for cp in sorted(connected, key=lambda c: math.hypot(best_rp["x"] - c["x"], best_rp["y"] - c["y"])):
                    path = self._astar(pnode(cp), {start}, net, width=width, via_pen=12.0, w_h=1.55, max_iters=350000)
                    if path is not None:
                        break
            if path is None:
                # Deep low-heuristic search for long multi-chip detours around U1 before raw_start
                path = self._astar(start, connected_nodes, net, width=width, via_pen=8.0, w_h=1.10, max_iters=1500000)
            if path is None and best_rp["ref"] not in ("J1", "U1", "J_EPD_B", "J_EPD_A", "U10", "U6", "U4"):
                # Final greedy retry from raw pad coordinate (strip orphan fanout stub if used so no track_dangling)
                li0 = 0 if best_rp["layer"] == "F.Cu" else 1
                raw_start = (li0, self._gx(best_rp["x"]), self._gy(best_rp["y"]))
                path = self._astar(raw_start, connected_nodes, net, width=0.14, via_pen=8.0, w_h=1.75, max_iters=450000)
                if path is not None:
                    ex_tup = self.pad_exits.get((best_rp["ref"], best_rp["pad"]))
                    if ex_tup:
                        self.segments = [
                            s for s in self.segments
                            if not (s[1] == net and abs(s[3] - best_rp["x"]) < 0.02 and abs(s[4] - best_rp["y"]) < 0.02
                                    and abs(s[5] - ex_tup[0]) < 0.02 and abs(s[6] - ex_tup[1]) < 0.02)
                        ]
            if path is None:
                raise RuntimeError(f"Routing FAILED for net={net} at {best_rp['ref']}.{best_rp['pad']} ({best_rp['x']:.2f},{best_rp['y']:.2f})")
            self._commit_path(path, net, width)
            for node in path:
                connected_nodes.add(node)
            connected.append(best_rp)

    def route_plane_drop(self, net: str):
        nid = NET_MAP[net]
        pads = [p for p in self.pads_info if p["net"] == net]
        routed_vias: list[tuple[float, float]] = [(vx, vy) for vx, vy, onet in self.vias_pos if onet == net]
        for p in pads:
            if p["pad_type"] == "th":
                routed_vias.append((p["x"], p["y"]))

        tied_slave_pads: set[tuple[str, str]] = {("R3", "1"), ("C_32K2", "2"), ("U6", "5"), ("U6", "9")}
        for p in pads:
            if (p["ref"], p["pad"]) in tied_slave_pads:
                continue
            if p["ref"] == "U1" and p["pad"] == "33":
                continue
            if p["pad_type"] == "th":
                continue
            px, py = self.pad_exits.get((p["ref"], p["pad"]), (p["x"], p["y"]))
            if any(math.hypot(px - vx, py - vy) < 0.05 for vx, vy in routed_vias):
                continue
            li = 0 if p["layer"] == "F.Cu" else 1

            close_vias = [(vx, vy) for vx, vy in routed_vias if math.hypot(px - vx, py - vy) <= 8.5]
            reused = False
            for vx, vy in sorted(close_vias, key=lambda v: math.hypot(px - v[0], py - v[1]))[:10]:
                path = self._astar((li, self._gx(px), self._gy(py)), {(li, self._gx(vx), self._gy(vy))}, net, width=0.14, via_pen=9999.0, max_iters=250000)
                if path:
                    self._commit_path(path, net, 0.14)
                    reused = True
                    break
            if not reused:
                for vx, vy in sorted(close_vias, key=lambda v: math.hypot(px - v[0], py - v[1]))[:10]:
                    path = self._astar((li, self._gx(px), self._gy(py)), {(li, self._gx(vx), self._gy(vy)), (1 - li, self._gx(vx), self._gy(vy))}, net, width=0.14, via_pen=12.0, max_iters=250000)
                    if path:
                        self._commit_path(path, net, 0.14)
                        reused = True
                        break
            if reused:
                continue

            gx0, gy0 = self._gx(px), self._gy(py)
            found_path = None
            best_v = None
            candidates = []
            for rad in range(4, 130, 1):
                step = 1 if rad <= 32 else 2
                if rad > 32 and rad % 2 != 0:
                    continue
                for dx in range(-rad, rad + 1, step):
                    for dy in range(-rad, rad + 1, step):
                        if max(abs(dx), abs(dy)) != rad:
                            continue
                        ix, iy = gx0 + dx, gy0 + dy
                        if self._can_via(ix, iy, nid, strict_r2=86):
                            candidates.append((math.hypot(dx, dy), ix, iy))
                if len(candidates) >= 120:
                    break
            candidates.sort()
            for _, ix, iy in candidates[:60]:
                # Allow layer switches if needed to escape dense outer corners cleanly!
                path = self._astar((li, gx0, gy0), {(li, ix, iy), (1 - li, ix, iy)}, net, width=0.14, via_pen=12.0, w_h=1.40, max_iters=220000)
                if path:
                    found_path = path
                    best_v = (ix, iy)
                    break
            if found_path and best_v:
                ix, iy = best_v
                vx, vy = ix * self.res, iy * self.res
                self._commit_path(found_path, net, 0.14)
                self.vias_pos.append((vx, vy, net))
                self._paint_via(vx, vy, nid, 0.175)
                routed_vias.append((vx, vy))
            else:
                print(f"  [WARN] Plane drop via failed for {net} ({p['ref']}.{p['pad']}) @ ({px:.2f},{py:.2f})")

    def route_all(self):
        ordered = [
            ("XTAL_P_RAW", 0.14), ("XTAL_P", 0.14), ("XTAL_N", 0.14),
            ("XTAL_32K_P", 0.14), ("XTAL_32K_N", 0.14), ("RTC_OSCI", 0.14), ("RTC_OSCO", 0.14),
            ("USB_D+", 0.14), ("USB_D-", 0.14), ("VBUS", 0.20), ("CC1", 0.14), ("CC2", 0.14),
            ("VCC_SYS_IN", 0.22), ("VCC_SYS", 0.22), ("BAT_RAW", 0.20),
            ("EPD_SW", 0.20), ("PREVGH", 0.18), ("PREVGL", 0.18), ("EPD_CP", 0.18),
            ("EPD_VGH", 0.14), ("EPD_VGL", 0.14), ("EPD_VDD", 0.14), ("EPD_VPP", 0.14),
            ("EPD_VSH1", 0.14), ("EPD_VSL", 0.14), ("EPD_VCOM", 0.14),
            ("EPD_GDR", 0.14), ("EPD_RESE", 0.18),
            # Route point-to-point QFN/sensor escapes BEFORE 7-node multi-drop I2C buses,
            # then march parallel EPD bus strictly monotonic top-to-bottom (BUSY -> RST -> DC -> CS -> DIN -> SCK)!
            ("RGB_PWR_EN", 0.14), ("RGB_DIN", 0.14), ("RGB_VDD", 0.14), ("SW2_BOOT", 0.14), ("SW2_WAKE", 0.14), ("SW3_BTN", 0.14),
            ("FG_ALRT", 0.14),
            ("EPD_BUSY", 0.14), ("EPD_RST", 0.14), ("EPD_DC", 0.14), ("EPD_CS", 0.14), ("EPD_DIN", 0.14), ("EPD_SCK", 0.14),
            ("RTC_INT", 0.14), ("IMU_INT", 0.14), ("VBAT_ADC", 0.14), ("NFC_GPO", 0.14),
            ("NFC_VEH", 0.14), ("I2C_SCL", 0.14), ("I2C_SDA", 0.14),
            ("NFC_AC0", 0.14), ("NFC_AC1", 0.14),
        ]
        done = {n for n, _ in ordered} | {"", "GND", "VCC_3V3", "RF_ANT", "RF_NODE1", "ANT_TERM"}
        for n, w in ordered:
            self._route_net_mst(n, width=w)
        rem_nets = [n for n in {p["net"] for p in self.pads_info if p["net"] not in done}]
        # Standard EDA best practice: route short local pin-escape nets BEFORE long cross-board buses!
        def net_span(n_name):
            pts = [p for p in self.pads_info if p["net"] == n_name and p["pad_type"] != "npth"]
            if len(pts) < 2:
                return 0.0
            xs = [p["x"] for p in pts]
            ys = [p["y"] for p in pts]
            return (max(xs) - min(xs)) + (max(ys) - min(ys))

        for n in sorted(rem_nets, key=net_span):
            self._route_net_mst(n, width=0.14)
        self.route_plane_drop("VCC_3V3")
        self.route_plane_drop("GND")
        self._prune_dangling_signal_stubs()

    def _prune_dangling_signal_stubs(self) -> None:
        """Split T-junctions and trim non-pad, non-via degree-1 stubs left when A* rejoins pre-exits mid-segment."""
        def qpt(x: float, y: float) -> tuple[int, int]:
            return (int(round(x * 1000)), int(round(y * 1000)))

        skip_nets = {"RF_ANT", "RF_NODE1", "ANT_TERM", ""}
        via_pts: dict[str, set[tuple[int, int]]] = {}
        for vx, vy, net in self.vias_pos:
            via_pts.setdefault(net, set()).add(qpt(vx, vy))

        pad_boxes: dict[tuple[str, str], list[tuple[float, float, float, float]]] = {}
        for p in self.pads_info:
            net = p.get("net", "")
            if net in skip_nets:
                continue
            lyrs = ("F.Cu", "B.Cu") if p["pad_type"] == "th" else (p["layer"],)
            for lyr in lyrs:
                pad_boxes.setdefault((lyr, net), []).append((p["x"], p["y"], p["w"], p["h"]))

        def is_protected(lyr: str, net: str, pt: tuple[int, int]) -> bool:
            if pt in via_pts.get(net, ()):
                return True
            px, py = pt[0] / 1000.0, pt[1] / 1000.0
            for bx, by, bw, bh in pad_boxes.get((lyr, net), ()):
                if abs(px - bx) <= bw * 0.5 + 0.03 and abs(py - by) <= bh * 0.5 + 0.03:
                    return True
            return False

        # Group segments by (layer, net) so power/RF segments stay untouched
        kept: list[tuple[str, str, float, float, float, float, float]] = []
        groups: dict[tuple[str, str], list[tuple[float, float, float, float, float]]] = {}
        for lyr, net, w, x1, y1, x2, y2 in self.segments:
            if net in skip_nets:
                kept.append((lyr, net, w, x1, y1, x2, y2))
            elif qpt(x1, y1) != qpt(x2, y2):
                groups.setdefault((lyr, net), []).append((w, x1, y1, x2, y2))

        for (lyr, net), segs in groups.items():
            # Collect candidate split points (all segment endpoints + same-net vias)
            pts: set[tuple[int, int]] = set(via_pts.get(net, ()))
            for _, x1, y1, x2, y2 in segs:
                pts.add(qpt(x1, y1))
                pts.add(qpt(x2, y2))

            # Split segments at strictly interior collinear points and deduplicate undirected edges
            edge_map: dict[tuple[tuple[int, int], tuple[int, int]], float] = {}
            for w, x1, y1, x2, y2 in segs:
                vx, vy = x2 - x1, y2 - y1
                l2 = vx * vx + vy * vy
                splits = [(0.0, qpt(x1, y1)), (1.0, qpt(x2, y2))]
                for qp in pts:
                    if qp == qpt(x1, y1) or qp == qpt(x2, y2):
                        continue
                    px, py = qp[0] / 1000.0, qp[1] / 1000.0
                    t = ((px - x1) * vx + (py - y1) * vy) / l2
                    if 0.001 < t < 0.999:
                        dist = math.hypot(px - (x1 + t * vx), py - (y1 + t * vy))
                        if dist < 0.015:
                            splits.append((t, qp))
                splits.sort(key=lambda item: item[0])
                for (_, a), (_, b) in zip(splits, splits[1:]):
                    if a == b:
                        continue
                    key = (a, b) if a < b else (b, a)
                    edge_map[key] = max(edge_map.get(key, 0.0), w)

            # Peel degree-1 non-protected leaf edges iteratively
            adj: dict[tuple[int, int], set[tuple[int, int]]] = {}
            for a, b in edge_map:
                adj.setdefault(a, set()).add(b)
                adj.setdefault(b, set()).add(a)
            changed = True
            while changed:
                changed = False
                for pt in list(adj.keys()):
                    nbrs = adj.get(pt)
                    if nbrs and len(nbrs) == 1 and not is_protected(lyr, net, pt):
                        nb = next(iter(nbrs))
                        adj[nb].discard(pt)
                        del adj[pt]
                        key = (pt, nb) if pt < nb else (nb, pt)
                        edge_map.pop(key, None)
                        changed = True

            for (a, b), w in edge_map.items():
                kept.append((lyr, net, w, a[0] / 1000.0, a[1] / 1000.0, b[0] / 1000.0, b[1] / 1000.0))

        self.segments = kept


# ---------------------------------------------------------------------------
# KiCad Project, Schematic, PCB & Production Export Generators
# ---------------------------------------------------------------------------
def write_kicad_pro(pro_path: str, sch_name: str):
    proj = {
        "board": {
            "design_settings": {
                "defaults": {
                    "zones": {"min_clearance": 0.2}
                },
                "rule_severities": {
                    "clearance": "error",
                    "copper_edge_clearance": "error",
                    "hole_clearance": "error",
                    "hole_to_hole": "error",
                    "holes_co_located": "error",
                    "shorting_items": "error",
                    "tracks_crossing": "error",
                    "unconnected_items": "error",
                    "via_dangling": "error",
                    "track_dangling": "error",
                    "solder_mask_bridge": "warning",
                    "lib_footprint_mismatch": "ignore",
                    "lib_footprint_issues": "ignore",
                    "silk_over_copper": "warning",
                    "silk_overlap": "warning",
                    "text_height": "warning"
                },
                "rules": {
                    "min_clearance": 0.127,
                    "min_copper_edge_clearance": 0.30,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_resolved_spokes": 2,
                    "min_text_height": 0.70,
                    "min_text_thickness": 0.10,
                    "min_through_hole_diameter": 0.30,
                    "min_track_width": 0.127,
                    "min_via_annular_width": 0.10,
                    "min_via_diameter": 0.45
                }
            }
        },
        "meta": {"filename": os.path.basename(pro_path), "version": 3},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12,
                    "clearance": 0.127,
                    "diff_pair_gap": 0.20,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.18,
                    "line_style": 0,
                    "microvia_diameter": 0.3,
                    "microvia_drill": 0.1,
                    "name": "Default",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "priority": 2147483647,
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.14,
                    "tuning_profile": "",
                    "via_diameter": 0.50,
                    "via_drill": 0.30,
                    "wire_width": 6
                }
            ],
            "meta": {"version": 5}
        },
        "schematic": {
            "top_level_sheets": [{"filename": sch_name, "name": "Root", "uuid": u()}]
        }
    }
    with open(pro_path, "w", encoding="utf-8") as f:
        json.dump(proj, f, indent=2)


def write_kicad_sch(sch_path: str, variant: str, bom_rows: list[dict]):
    title = f"2.13 EPD ESP32-C6FH8 ({variant.upper()} Variant)"
    lines = [
        '(kicad_sch',
        '\t(version 20250610)',
        '\t(generator "eeschema")',
        '\t(generator_version "10.0")',
        f'\t(uuid "{u()}")',
        '\t(paper "A3")',
        '\t(title_block',
        f'\t\t(title "{title}")',
        '\t\t(date "2026-12-05")',
        '\t\t(rev "V1.0")',
        '\t\t(company "ZGQ Inc.")',
        '\t\t(comment (number 1) (value "ESP32-C6FH8 Bare SoC + RFANT3216120A5T + SSD1675A Boost + Pro/Lite BOM"))',
        '\t)',
        '\t(lib_symbols',
        '\t\t(symbol "Device:Generic_Part" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)',
        '\t\t\t(property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
        '\t\t\t(property "Value" "Part" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
        '\t\t\t(property "Footprint" "" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))',
        '\t\t\t(property "Datasheet" "~" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))',
        '\t\t\t(symbol "Generic_Part_0_1" (rectangle (start -5.08 1.27) (end 5.08 -1.27) (stroke (width 0.254) (type default)) (fill (type background))))',
        '\t\t)',
        '\t)',
    ]
    col, row = 0, 0
    for item in bom_rows:
        sx = 35.56 + col * 42.0
        sy = 30.48 + row * 12.70
        tag = "[PRO]" if (item["Pro"] and not item["Lite"]) else ("[LITE]" if (item["Lite"] and not item["Pro"]) else "[ALL]")
        lines.append(f'''\t(symbol (lib_id "Device:Generic_Part") (at {sx:.2f} {sy:.2f} 0) (unit 1)
\t\t(in_bom yes) (on_board yes) (dnp no) (uuid "{u()}")
\t\t(property "Reference" "{item["Ref"]}" (at {sx:.2f} {sy-2.0:.2f} 0) (effects (font (size 1.0 1.0))))
\t\t(property "Value" "{item["Value"]} {tag}" (at {sx:.2f} {sy+2.0:.2f} 0) (effects (font (size 0.9 0.9))))
\t\t(property "Footprint" "{item["Footprint"]}" (at {sx:.2f} {sy:.2f} 0) (hide yes) (effects (font (size 0.8 0.8))))
\t\t(property "LCSC" "{item["LCSC"]}" (at {sx:.2f} {sy+4.0:.2f} 0) (effects (font (size 0.8 0.8))))
\t\t(instances (project "" (path "/" (reference "{item["Ref"]}") (unit 1))))
\t)''')
        row += 1
        if row >= 18:
            row = 0
            col += 1
    lines.append('\t(sheet_instances (path "/" (page "1")))')
    lines.append(')')
    with open(sch_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def _silk_text_bbox(txt: str, cx: float, cy: float, sz: float, rot: float) -> tuple[float, float, float, float]:
    """Estimate conservative world-space bounding box for KiCad stroke silkscreen text.

    >>> b = _silk_text_bbox("U1", 10.0, 5.0, 0.72, 0)
    >>> b[0] < 10.0 < b[2] and b[1] < 5.0 < b[3]
    True
    """
    w = max(0.86, len(txt) * sz * 0.77 + 0.36)
    h = sz * 1.15 + 0.26
    if int(round(rot)) % 180 != 0:
        w, h = h, w
    return (cx - w * 0.5, cy - h * 0.5, cx + w * 0.5, cy + h * 0.5)


def _silk_boxes_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])


def _silk_in_board(box: tuple[float, float, float, float], variant: str = "zif", allow_ant: bool = False) -> bool:
    x1, y1, x2, y2 = box
    margin = 0.55
    if x1 < margin or x2 > BOARD_W - margin or y1 < margin or y2 > BOARD_H - margin:
        return False
    r = CORNER_R
    for kx, ky, cx0, cy0 in (
        (x1, y1, r, r),
        (x2, y1, BOARD_W - r, r),
        (x1, y2, r, BOARD_H - r),
        (x2, y2, BOARD_W - r, BOARD_H - r),
    ):
        dx = max(0.0, (cx0 - kx) if cx0 < BOARD_W * 0.5 else (kx - cx0))
        dy = max(0.0, (cy0 - ky) if cy0 < BOARD_H * 0.5 else (ky - cy0))
        if dx > 0.0 and dy > 0.0 and math.hypot(dx, dy) > r - margin:
            return False
    # EPD-FPC + J_BAT side recessed PCB slot clearance
    if variant == "zif":
        if _silk_boxes_overlap(box, (0.0, 5.25, 3.75, BOARD_H)):
            return False
    else:
        if _silk_boxes_overlap(box, (0.0, 4.25, 5.35, 25.80)) or _silk_boxes_overlap(box, (0.0, 24.80, 3.75, BOARD_H)):
            return False
    # J_NFC bottom edge notch clearance
    if _silk_boxes_overlap(box, (31.90, 28.00, 38.10, 31.0)):
        return False
    if not allow_ant and _silk_boxes_overlap(box, (58.6, 0.0, 65.0, 8.6)):
        return False
    return True


def _generate_silkscreen_entries(builder: BoardBuilder) -> list[str]:
    """Generate variant-specific legends, component directory, and collision-free reference designators."""
    var = builder.variant
    pad_obs: dict[str, list[tuple[float, float, float, float]]] = {"F.Cu": [], "B.Cu": []}
    comp_pads: dict[str, list[dict]] = defaultdict(list)
    for p in builder.pads_info:
        comp_pads[p["ref"]].append(p)
        pm = 0.42 if p["pad_type"] == "th" else 0.23
        box = (
            p["x"] - p["w"] * 0.5 - pm,
            p["y"] - p["h"] * 0.5 - pm,
            p["x"] + p["w"] * 0.5 + pm,
            p["y"] + p["h"] * 0.5 + pm,
        )
        if p["pad_type"] == "th":
            pad_obs["F.Cu"].append(box)
            pad_obs["B.Cu"].append(box)
        else:
            pad_obs[p["layer"]].append(box)
    for npx in (37.0 - 2.89, 37.0 + 2.89):
        for lyr in ("F.Cu", "B.Cu"):
            pad_obs[lyr].append((npx - 0.62, 5.00 - 0.62, npx + 0.62, 5.00 + 0.62))

    placed_boxes: dict[str, list[tuple[float, float, float, float]]] = {
        "F.Cu": list(builder.silk_boxes["F.Cu"]),
        "B.Cu": list(builder.silk_boxes["B.Cu"]),
    }

    static_texts: list[tuple[float, float, float, str, str, float, float]] = [
        (6.8, 1.8, 0, "F.SilkS", "Designed by ZGQ Inc.", 0.70, 0.12),
        (6.8, 3.5, 0, "F.SilkS", f"2.13-EPD C6 [{'ZIF' if var == 'zif' else 'SLD'}]", 0.72, 0.13),
        (23.5, 29.3, 0, "F.SilkS", f"{'ZIF 0.5mm (A07)' if var == 'zif' else 'SOLDER 0.8mm (A41)'}  V1.0", 0.72, 0.13),
        (14.6, 3.9, 0, "F.SilkS", "OFF/ON", 0.72, 0.13),
        (23.9, 2.0, 90, "F.SilkS", "SW2", 0.74, 0.13),
        (51.0, 2.0, 0, "F.SilkS", "SW3", 0.76, 0.13),
        (13.4, 27.0, 0, "F.SilkS", "B+", 0.78, 0.14),
        (13.4, 28.4, 0, "F.SilkS", "B-", 0.78, 0.14),
        (4.65, 27.7, 90, "F.SilkS", "J_BAT", 0.72, 0.13),
        (35.0, 24.7, 0, "F.SilkS", "J_NFC", 0.72, 0.13),
        (61.6, 1.4, 0, "F.SilkS", "ANT1", 0.78, 0.14),
    ]
    if var == "zif":
        static_texts.extend([
            (7.8, 5.5, 0, "F.SilkS", "PORT:24P ZIF", 0.72, 0.13),
            (11.8, 7.5, 0, "F.SilkS", "1", 0.72, 0.13),
            (11.8, 23.2, 0, "F.SilkS", "24", 0.72, 0.13),
        ])
    else:
        static_texts.extend([
            (7.6, 15.3, 90, "F.SilkS", "FPC FLAT ZONE (0.8mm)", 0.74, 0.13),
            (9.4, 6.1, 0, "F.SilkS", "1", 0.72, 0.13),
            (9.4, 24.5, 0, "F.SilkS", "24", 0.72, 0.13),
        ])

    # Back silkscreen: SlimBadge-style attribution, variant checkboxes, PRO/LITE BOM key, and full IC directory
    static_texts.extend([
        (18.4, 2.0, 0, "B.SilkS", "Project 2.13-EPD C6 | Designed by ZGQ Inc.", 0.74, 0.13),
        (18.4, 4.0, 0, "B.SilkS", f"[{'X' if var == 'zif' else ' '}] ZIF 0.5mm (A07)  [{'X' if var == 'solder' else ' '}] SOLDER 0.8mm (A41)", 0.70, 0.12),
        (18.4, 5.9, 0, "B.SilkS", "BOM: [ ] PRO (FULL SENSORS)   [ ] LITE (BASIC)", 0.70, 0.12),
        (50.8, 2.3, 0, "B.SilkS", "4L 0.8mm ENIG", 0.74, 0.13),
        (50.8, 4.3, 0, "B.SilkS", f"{var.upper()} EDITION", 0.74, 0.13),
        (44.2, 9.0, 0, "B.SilkS", "U1: ESP32-C6FH8 [BLE5.3/8MB]", 0.74, 0.13),
        (44.2, 11.2, 0, "B.SilkS", "U2: USBLC6-2SC6 [USB2 ESD]", 0.74, 0.13),
        (44.2, 13.4, 0, "B.SilkS", "U3: TP4054 [300mA CHG]", 0.74, 0.13),
        (44.2, 15.6, 0, "B.SilkS", "U4: MAX17048G [FG PRO]", 0.74, 0.13),
        (44.2, 17.8, 0, "B.SilkS", "U5: ME6211 [3.3V 500mA LDO]", 0.74, 0.13),
        (18.5, 9.0, 0, "B.SilkS", "U6: QMI8658C [6-AXIS IMU PRO]", 0.74, 0.13),
        (18.5, 11.2, 0, "B.SilkS", "U7: SHT40 [TEMP / RH PRO]", 0.74, 0.13),
        (18.5, 13.4, 0, "B.SilkS", "U8: OPT3001 [LUX SENSOR PRO]", 0.74, 0.13),
        (18.5, 15.6, 0, "B.SilkS", "U9: PCF8563T [EXT RTC PRO]", 0.74, 0.13),
        (18.5, 17.8, 0, "B.SilkS", "U10: ST25DV04KC [NFC PRO]", 0.74, 0.13),
        (30.6, 20.6, 0, "B.SilkS", "J1:USB-C | J_BAT:SH1.0 | J_NFC:4P | L1:68uH | Q1-3:MOS", 0.72, 0.13),
        (30.6, 22.9, 0, "B.SilkS", "LITE: R_ADC1/2 (1M) VBAT | DNP: U4,U6-U10,J_NFC,Y_RTC", 0.72, 0.13),
        (18.6, 25.5, 0, "B.SilkS", "USB-C J1 | 3.7V SH1.0 J_BAT | 4L ENIG ZERO-DRC", 0.72, 0.13),
        (4.8 if var == "zif" else 6.1, 15.3, 90, "B.SilkS", f"PORT EPD: 24P {'0.5mm ZIF' if var == 'zif' else '0.8mm SOLDER'}", 0.74, 0.13),
        (60.3, 10.1, 0, "B.SilkS", "LED1:SK6805", 0.72, 0.13),
        (60.5, 16.0, 0, "B.SilkS", "U8:OPT3001", 0.72, 0.13),
        (61.0, 26.0, 0, "B.SilkS", "U7:SHT40", 0.72, 0.13),
    ])

    out: list[str] = []
    for tx, ty, rot, lyr, txt, sz, th in static_texts:
        cu_l = "F.Cu" if lyr == "F.SilkS" else "B.Cu"
        placed_boxes[cu_l].append(_silk_text_bbox(txt, tx, ty, sz, rot))
        mir = " (justify mirror)" if lyr == "B.SilkS" else ""
        out.append(f'\t(gr_text "{txt}" (at {tx:.3f} {ty:.3f} {rot}) (layer "{lyr}") (uuid "{u()}") (effects (font (size {sz:.2f} {sz:.2f}) (thickness {th:.2f})){mir}))')

    def _ref_prio(item: tuple[str, str, float, float]) -> int:
        ref = item[0]
        if ref.startswith(("U", "J", "Y", "L", "Q", "SW")):
            return 0
        if ref.startswith("D"):
            return 1
        return 2

    skip_refs = {"SW2", "SW3", "ANT1", "J_BAT", "J_NFC", "J_EPD_B", "J_EPD_A", "LED1", "U8", "U7"}
    for ref, lyr, cx, cy in sorted(builder.components, key=_ref_prio):
        if ref in skip_refs:
            continue
        ps = comp_pads[ref]
        minx = min(p["x"] - p["w"] * 0.5 for p in ps) if ps else cx - 0.6
        maxx = max(p["x"] + p["w"] * 0.5 for p in ps) if ps else cx + 0.6
        miny = min(p["y"] - p["h"] * 0.5 for p in ps) if ps else cy - 0.6
        maxy = max(p["y"] + p["h"] * 0.5 for p in ps) if ps else cy + 0.6
        cands = [
            (cx, miny - 0.72, 0), (cx, maxy + 0.72, 0),
            (minx - 1.15, cy, 0), (maxx + 1.15, cy, 0),
            (cx, miny - 1.18, 0), (cx, maxy + 1.18, 0),
            (minx - 0.78, cy, 90), (maxx + 0.78, cy, 90),
            (minx - 1.50, miny - 0.75, 0), (maxx + 1.50, miny - 0.75, 0),
            (minx - 1.50, maxy + 0.75, 0), (maxx + 1.50, maxy + 0.75, 0),
            (cx, miny - 1.75, 0), (cx, maxy + 1.75, 0),
            (minx - 2.00, cy, 0), (maxx + 2.00, cy, 0),
            (minx - 1.40, cy, 90), (maxx + 1.40, cy, 90),
            (cx - 1.3, miny - 1.4, 0), (cx + 1.3, miny - 1.4, 0),
            (cx - 1.3, maxy + 1.4, 0), (cx + 1.3, maxy + 1.4, 0),
            (cx - 2.4, miny - 1.5, 0), (cx + 2.4, miny - 1.5, 0),
            (cx - 2.4, maxy + 1.5, 0), (cx + 2.4, maxy + 1.5, 0),
            (cx, miny - 2.5, 0), (cx, maxy + 2.5, 0),
            (minx - 2.8, cy, 0), (maxx + 2.8, cy, 0),
            (cx - 2.6, cy - 1.8, 90), (cx + 2.6, cy - 1.8, 90),
            (cx - 2.6, cy + 1.8, 90), (cx + 2.6, cy + 1.8, 90),
            (cx - 3.2, cy, 0), (cx + 3.2, cy, 0),
            (cx, cy - 3.2, 0), (cx, cy + 3.2, 0),
        ]
        sz_choices = (0.72,) if _ref_prio((ref, lyr, cx, cy)) < 2 else (0.72, 0.70)
        placed = None
        for sz in sz_choices:
            for tx, ty, rot in cands:
                box = _silk_text_bbox(ref, tx, ty, sz, rot)
                if not _silk_in_board(box, variant=var):
                    continue
                if any(_silk_boxes_overlap(box, po) for po in pad_obs[lyr]):
                    continue
                if any(_silk_boxes_overlap(box, pb) for pb in placed_boxes[lyr]):
                    continue
                placed = (tx, ty, rot, sz, box)
                break
            if placed is not None:
                break
        if placed is not None:
            tx, ty, rot, sz, box = placed
            placed_boxes[lyr].append(box)
            sl = "B.SilkS" if lyr == "B.Cu" else "F.SilkS"
            mir = " (justify mirror)" if lyr == "B.Cu" else ""
            out.append(f'\t(gr_text "{ref}" (at {tx:.3f} {ty:.3f} {rot}) (layer "{sl}") (uuid "{u()}") (effects (font (size {sz:.2f} {sz:.2f}) (thickness 0.13)){mir}))')
    return out


def write_kicad_pcb(pcb_path: str, builder: BoardBuilder, router: MultiLayerRouter):
    lines = [
        '(kicad_pcb',
        '\t(version 20240108)',
        '\t(generator "pcbnew")',
        '\t(generator_version "10.0")',
        '\t(general (thickness 0.8) (legacy_teardrops no))',
        '\t(paper "A4")',
        '\t(layers',
        '\t\t(0 "F.Cu" signal)',
        '\t\t(4 "In1.Cu" power "GND_Plane")',
        '\t\t(6 "In2.Cu" power "PWR_Plane")',
        '\t\t(2 "B.Cu" signal)',
        '\t\t(9 "F.Adhes" user "F.Adhesive")',
        '\t\t(11 "B.Adhes" user "B.Adhesive")',
        '\t\t(13 "F.Paste" user)',
        '\t\t(15 "B.Paste" user)',
        '\t\t(5 "F.SilkS" user "F.Silkscreen")',
        '\t\t(7 "B.SilkS" user "B.Silkscreen")',
        '\t\t(1 "F.Mask" user)',
        '\t\t(3 "B.Mask" user)',
        '\t\t(17 "Dwgs.User" user "User.Drawings")',
        '\t\t(19 "Cmts.User" user "User.Comments")',
        '\t\t(25 "Edge.Cuts" user)',
        '\t\t(31 "F.CrtYd" user "F.Courtyard")',
        '\t\t(29 "B.CrtYd" user "B.Courtyard")',
        '\t\t(35 "F.Fab" user)',
        '\t\t(33 "B.Fab" user)',
        '\t)',
        '\t(setup',
        '\t\t(pad_to_mask_clearance 0.05)',
        '\t\t(allow_soldermask_bridges_in_footprints yes)',
        '\t\t(stackup',
        '\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))',
        '\t\t\t(layer "F.Paste" (type "Top Solder Paste"))',
        '\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))',
        '\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))',
        '\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.4))',
        '\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.0152))',
        '\t\t\t(layer "dielectric 2" (type "core") (thickness 0.3) (material "FR4") (epsilon_r 4.6))',
        '\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.0152))',
        '\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.4))',
        '\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))',
        '\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))',
        '\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))',
        '\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))',
        '\t\t\t(copper_finish "ENIG")',
        '\t\t\t(dielectric_constraints yes)',
        '\t\t)',
        '\t\t(pcbplotparams (layerselection 0x00000000_00000000_55555555_5757f5ff) (usegerberextensions yes) (usegerberattributes yes) (usegerberadvancedattributes yes) (creategerberjobfile yes) (outputformat 1))',
        '\t)',
    ]

    for idx, name in enumerate(ALL_NETS):
        lines.append(f'\t(net {idx} "{name}")')

    lines.extend(builder.footprints)

    # Edge.Cuts: straight top for C165948 Type-C, rounded corners, bottom J_NFC notch, and EPD-FPC / J_BAT side cutout slot
    r = CORNER_R
    d45 = r * (1.0 - math.sin(math.pi / 4.0))
    r_in = 0.80
    d_in = r_in * (1.0 - math.sin(math.pi / 4.0))
    def eline(x1, y1, x2, y2):
        lines.append(f'\t(gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{u()}"))')
    def earc(sx, sy, mx, my, ex, ey):
        lines.append(f'\t(gr_arc (start {sx:.3f} {sy:.3f}) (mid {mx:.3f} {my:.3f}) (end {ex:.3f} {ey:.3f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{u()}"))')

    eline(r, 0.0, BOARD_W - r, 0.0)
    earc(BOARD_W - r, 0.0, BOARD_W - d45, d45, BOARD_W, r)
    eline(BOARD_W, r, BOARD_W, BOARD_H - r)
    earc(BOARD_W, BOARD_H - r, BOARD_W - d45, BOARD_H - d45, BOARD_W - r, BOARD_H)
    eline(BOARD_W - r, BOARD_H, 37.5, BOARD_H)
    eline(37.5, BOARD_H, 37.5, 28.6)
    eline(37.5, 28.6, 32.5, 28.6)
    eline(32.5, 28.6, 32.5, BOARD_H)
    eline(32.5, BOARD_H, 3.20 + r, BOARD_H)
    earc(3.20 + r, BOARD_H, 3.20 + d45, BOARD_H - d45, 3.20, BOARD_H - r)
    if builder.variant == "zif":
        eline(3.20, BOARD_H - r, 3.20, 5.80 + r_in)
        earc(3.20, 5.80 + r_in, 3.20 - d_in, 5.80 + d_in, 3.20 - r_in, 5.80)
        eline(3.20 - r_in, 5.80, 0.0, 5.80)
        eline(0.0, 5.80, 0.0, r)
    else:
        eline(3.20, BOARD_H - r, 3.20, 25.40)
        eline(3.20, 25.40, 4.80, 23.80)
        eline(4.80, 23.80, 4.80, 4.80 + r_in)
        earc(4.80, 4.80 + r_in, 4.80 - d_in, 4.80 + d_in, 4.80 - r_in, 4.80)
        eline(4.80 - r_in, 4.80, 0.0, 4.80)
        eline(0.0, 4.80, 0.0, r)
    earc(0.0, r, d45, d45, r, 0.0)

    # Silkscreen markings: attribution, edition differentiation, back IC directory, and collision-free refs
    lines.extend(_generate_silkscreen_entries(builder))

    # Split any T-junction segments at shared track/via points so KiCad DRC never flags track_dangling!
    pts_by_layer: dict[str, set[tuple[float, float]]] = defaultdict(set)
    for lname, net, w, x1, y1, x2, y2 in router.segments:
        pts_by_layer[lname].add((round(x1, 3), round(y1, 3)))
        pts_by_layer[lname].add((round(x2, 3), round(y2, 3)))
    for vx, vy, _ in router.vias_pos:
        pts_by_layer["F.Cu"].add((round(vx, 3), round(vy, 3)))
        pts_by_layer["B.Cu"].add((round(vx, 3), round(vy, 3)))

    split_segs = []
    for lname, net, w, x1, y1, x2, y2 in router.segments:
        vx, vy = x2 - x1, y2 - y1
        l2 = vx * vx + vy * vy
        if l2 < 1e-8:
            continue
        cuts = []
        minx, maxx = min(x1, x2) - 1e-3, max(x1, x2) + 1e-3
        miny, maxy = min(y1, y2) - 1e-3, max(y1, y2) + 1e-3
        for px, py in pts_by_layer[lname]:
            if px < minx or px > maxx or py < miny or py > maxy:
                continue
            t = ((px - x1) * vx + (py - y1) * vy) / l2
            if 1e-4 < t < 1.0 - 1e-4:
                dist = math.hypot(px - (x1 + t * vx), py - (y1 + t * vy))
                if dist < 1e-3:
                    cuts.append((t, px, py))
        if not cuts:
            split_segs.append((lname, net, w, x1, y1, x2, y2))
        else:
            cuts.sort()
            chain = [(x1, y1)] + [(cx, cy) for _, cx, cy in cuts] + [(x2, y2)]
            for k in range(len(chain) - 1):
                sx1, sy1 = chain[k]
                sx2, sy2 = chain[k+1]
                if math.hypot(sx2 - sx1, sy2 - sy1) > 1e-4:
                    split_segs.append((lname, net, w, sx1, sy1, sx2, sy2))

    # Tracks & Vias
    for lname, net, w, x1, y1, x2, y2 in split_segs:
        nid = NET_MAP.get(net, 0)
        lines.append(f'\t(segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (width {w:.3f}) (layer "{lname}") (net {nid}) (uuid "{u()}"))')

    for vx, vy, net in router.vias_pos:
        nid = NET_MAP.get(net, 0)
        lines.append(f'\t(via (at {vx:.3f} {vy:.3f}) (size 0.55) (drill 0.30) (layers "F.Cu" "B.Cu") (net {nid}) (uuid "{u()}"))')

    # 4-Layer Planes: Solid GND (In1.Cu) + Solid VCC_3V3 (In2.Cu), notched >=0.35mm inside EPD-side PCB slot
    if builder.variant == "zif":
        zone_poly = (
            "(xy 0.35 0.35) (xy 58.3 0.35) (xy 58.3 8.8) (xy 64.65 8.8) "
            "(xy 64.65 30.25) (xy 37.85 30.25) (xy 37.85 28.25) (xy 32.15 28.25) "
            "(xy 32.15 30.25) (xy 3.55 30.25) (xy 3.55 5.45) (xy 0.35 5.45) (xy 0.35 0.35)"
        )
    else:
        zone_poly = (
            "(xy 0.35 0.35) (xy 58.3 0.35) (xy 58.3 8.8) (xy 64.65 8.8) "
            "(xy 64.65 30.25) (xy 37.85 30.25) (xy 37.85 28.25) (xy 32.15 28.25) "
            "(xy 32.15 30.25) (xy 3.55 30.25) (xy 3.55 25.60) (xy 5.15 24.00) "
            "(xy 5.15 4.45) (xy 0.35 4.45) (xy 0.35 0.35)"
        )
    nid_gnd = NET_MAP["GND"]
    nid_3v3 = NET_MAP["VCC_3V3"]

    lines.append(f'''\t(zone (net {nid_gnd}) (net_name "GND") (layer "In1.Cu") (uuid "{u()}")
\t\t(priority 2) (connect_pads yes (clearance 0.16)) (min_thickness 0.14)
\t\t(fill yes (thermal_gap 0.30) (thermal_bridge_width 0.30) (island_removal_mode 1))
\t\t(polygon (pts {zone_poly}))
\t)''')
    lines.append(f'''\t(zone (net {nid_3v3}) (net_name "VCC_3V3") (layer "In2.Cu") (uuid "{u()}")
\t\t(priority 2) (connect_pads yes (clearance 0.16)) (min_thickness 0.14)
\t\t(fill yes (thermal_gap 0.30) (thermal_bridge_width 0.30) (island_removal_mode 1))
\t\t(polygon (pts {zone_poly}))
\t)''')

    lines.append(f'''\t(zone (net 0) (net_name "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu") (uuid "{u()}")
\t\t(keepout (tracks allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) (footprints not_allowed))
\t\t(polygon (pts (xy 58.6 0.0) (xy 65.0 0.0) (xy 65.0 8.5) (xy 58.6 8.5) (xy 58.6 0.0)))
\t)''')

    lines.append(')')
    with open(pcb_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def export_boms_and_cpl(out_dir: str, builder: BoardBuilder):
    for tier, key in [("Pro", "Pro"), ("Lite", "Lite")]:
        grouped = defaultdict(list)
        for r in builder.bom_rows:
            if not r[key]:
                continue
            grouped[(r["Value"], r["Footprint"], r["LCSC"])].append(r["Ref"])
        bom_path = os.path.join(out_dir, f"BOM_JLCSMT_{tier}.csv")
        with open(bom_path, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
            for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda kv: kv[1][0]):
                w.writerow([val, ",".join(refs), fp, lcsc])

    cpl_path = os.path.join(out_dir, "CPL_JLCSMT.csv")
    with open(cpl_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in builder.cpl_rows:
            w.writerow([c["Designator"], c["Mid X"], c["Mid Y"], c["Layer"], c["Rotation"]])


def run_drc_and_production(out_dir: str, variant: str, pcb_path: str):
    env = os.environ.copy()
    env["WX_SUPPRESS_ASSERT_DIALOG"] = "1"
    drc_json = os.path.join(out_dir, f"drc_{variant}.json")

    # 1. Refill zones, run DRC, and save filled copper back into .kicad_pcb
    cmd_drc = [
        KICAD_CLI, "pcb", "drc",
        "--refill-zones", "--save-board",
        "--output", drc_json, "--format", "json", "--severity-all",
        pcb_path
    ]
    subprocess.run(cmd_drc, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)

    with open(drc_json, encoding="utf-8") as f:
        d = json.load(f)
    viols = d.get("violations", [])
    unconn = d.get("unconnected_items", [])
    vc = Counter(v.get("type") for v in viols)
    errs = [v for v in viols if v.get("severity") == "error"]
    print(f"\n=== [{variant.upper()}] DRC SUMMARY ===")
    print(f"  Unconnected: {len(unconn)} | Errors: {len(errs)} | Total Violations/Warnings: {len(viols)} -> {dict(vc)}")
    for u_item in unconn[:10]:
        print("   UNCONN:", u_item.get("description"))
    for v in errs[:12]:
        print("   ERR:", v.get("type"), "-", v.get("description"))

    # 2. Export production Gerbers + Drill + Zip
    gerb_dir = os.path.join(out_dir, "gerber")
    os.makedirs(gerb_dir, exist_ok=True)
    layers_arg = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
    subprocess.run(
        [KICAD_CLI, "pcb", "export", "gerbers", "--layers", layers_arg, "--output", gerb_dir + os.sep, pcb_path],
        env=env, capture_output=True, text=True, check=True
    )
    subprocess.run(
        [KICAD_CLI, "pcb", "export", "drill", "--format", "excellon", "--drill-origin", "absolute", "--output", gerb_dir + os.sep, pcb_path],
        env=env, capture_output=True, text=True, check=True
    )
    zip_path = os.path.join(out_dir, f"Gerber_PCB_{variant}.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fn in sorted(os.listdir(gerb_dir)):
            zf.write(os.path.join(gerb_dir, fn), arcname=fn)

    # 3. Export Top/Bottom/Isometric Populated + Bare PCB Renders for visual inspection
    render_dir = os.path.join(REPO_ROOT, "hardware", "renders")
    os.makedirs(render_dir, exist_ok=True)
    common_flags = ["--preset", "follow_pcb_editor", "--background", "opaque", "--quality", "high"]
    render_jobs = [
        (f"pcb_{variant}_top.png", pcb_path, ["--side", "top", *common_flags]),
        (f"pcb_{variant}_bottom.png", pcb_path, ["--side", "bottom", *common_flags]),
        (f"pcb_{variant}_iso.png", pcb_path, ["--side", "top", "--perspective", "--rotate", "-38,0,22",
                                              "--floor", *common_flags]),
    ]

    def _strip_models(pcb_src: str) -> str:
        out: list[str] = []
        i = 0
        n = len(pcb_src)
        while i < n:
            if pcb_src.startswith("(model ", i):
                depth = 0
                j = i
                while j < n:
                    if pcb_src[j] == "(":
                        depth += 1
                    elif pcb_src[j] == ")":
                        depth -= 1
                        if depth == 0:
                            j += 1
                            break
                    j += 1
                i = j
                continue
            out.append(pcb_src[i])
            i += 1
        return "".join(out)

    bare_pcb_path = os.path.join(out_dir, f"_bare_{variant}.kicad_pcb")
    try:
        with open(pcb_path, "r", encoding="utf-8") as fh:
            raw_pcb = fh.read()
        with open(bare_pcb_path, "w", encoding="utf-8") as fh:
            fh.write(_strip_models(raw_pcb))
        render_jobs.extend([
            (f"pcb_{variant}_bare_top.png", bare_pcb_path, ["--side", "top", *common_flags]),
            (f"pcb_{variant}_bare_bottom.png", bare_pcb_path, ["--side", "bottom", *common_flags]),
        ])
        for fn, target_pcb, rargs in render_jobs:
            out_png = os.path.join(render_dir, fn)
            subprocess.run(
                [KICAD_CLI, "pcb", "render", "--width", "1600", "--height", "900", *rargs, "--output", out_png, target_pcb],
                env=env, capture_output=True, text=True
            )
    finally:
        for tmp_p in (bare_pcb_path, os.path.join(out_dir, f"_bare_{variant}.kicad_prl")):
            if os.path.exists(tmp_p):
                os.remove(tmp_p)
    return len(unconn), len(errs), vc


def _build_and_route_variant(variant: str) -> tuple[str, str, str, int, int]:
    """Build, route, and emit KiCad/JLCSMT files for a single PCB variant."""
    out_dir = os.path.join(REPO_ROOT, "hardware", f"pcb_{variant}")
    os.makedirs(out_dir, exist_ok=True)
    pro_path = os.path.join(out_dir, f"epd213_c6_{variant}.kicad_pro")
    sch_path = os.path.join(out_dir, f"epd213_c6_{variant}.kicad_sch")
    pcb_path = os.path.join(out_dir, f"epd213_c6_{variant}.kicad_pcb")

    builder = BoardBuilder(variant)
    builder.populate()
    print(f"\nRouting {variant.upper()} board ({len(builder.pads_info)} pads)...", flush=True)
    router = MultiLayerRouter(builder.pads_info, variant)
    router.route_all()
    print(f"  [{variant.upper()}] Routed {len(router.segments)} segments, {len(router.vias_pos)} vias.", flush=True)

    write_kicad_pro(pro_path, os.path.basename(sch_path))
    write_kicad_sch(sch_path, variant, builder.bom_rows)
    write_kicad_pcb(pcb_path, builder, router)
    export_boms_and_cpl(out_dir, builder)
    return variant, out_dir, pcb_path, len(router.segments), len(router.vias_pos)


def _build_full_variant(variant: str) -> tuple[str, int, int]:
    """Build, route, DRC-check, and export production/render outputs for one variant."""
    _, out_dir, pcb_path, _, _ = _build_and_route_variant(variant)
    unconn, errs, _ = run_drc_and_production(out_dir, variant, pcb_path)
    return variant, unconn, errs


def main():
    from concurrent.futures import ProcessPoolExecutor

    variants = ("zif", "solder")
    with ProcessPoolExecutor(max_workers=len(variants)) as ex:
        results = list(ex.map(_build_full_variant, variants))

    for variant, unconn, errs in results:
        print(f"  [{variant.upper()}] Production files + renders generated. Unconn={unconn}, Errors={errs}")


if __name__ == "__main__":
    main()
