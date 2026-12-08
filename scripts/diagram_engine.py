"""
UML Diagram Rendering Engine (Pillow + Windows Unicode TTF).
Renders crisp Vietnamese-supported PNG diagrams for:
- Swimlane Activity Diagrams (NV01-NV17 & extended workflows)
- Use Case Diagrams
- Sequence Diagrams (Boundary - Control - Entity)
- Class Diagrams
- State Machine Diagrams & Mindmaps
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont


FONT_REGULAR = r"C:\Windows\Fonts\arial.ttf"
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_ITALIC = r"C:\Windows\Fonts\ariali.ttf"


def load_font(size: int, bold: bool = False, italic: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else (FONT_ITALIC if italic else FONT_REGULAR)
    if not os.path.exists(path):
        path = FONT_REGULAR
    return ImageFont.truetype(path, size)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> List[str]:
    if not text:
        return []
    paragraphs = text.split("\n")
    lines: List[str] = []
    for para in paragraphs:
        words = para.split(" ")
        current = ""
        for word in words:
            candidate = word if not current else f"{current} {word}"
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if bbox[2] - bbox[0] <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
    return lines


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
    fill: str = "#111827",
    line_spacing: int = 4,
) -> Tuple[int, int]:
    lines = wrap_text(draw, text, font, max_width)
    if not lines:
        return 0, 0
    heights = []
    widths = []
    for ln in lines:
        bb = draw.textbbox((0, 0), ln, font=font)
        widths.append(bb[2] - bb[0])
        heights.append(bb[3] - bb[1])
    total_h = sum(heights) + line_spacing * (len(lines) - 1)
    y = cy - total_h / 2
    for ln, w, h in zip(lines, widths, heights):
        draw.text((cx - w / 2, y), ln, font=font, fill=fill)
        y += h + line_spacing
    return max(widths), total_h


def draw_arrowhead(draw: ImageDraw.ImageDraw, x1: float, y1: float, x2: float, y2: float, color: str = "#1F2937", size: int = 10, open_head: bool = False):
    angle = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2 - size * math.cos(angle - math.pi / 6), y2 - size * math.sin(angle - math.pi / 6))
    p2 = (x2 - size * math.cos(angle + math.pi / 6), y2 - size * math.sin(angle + math.pi / 6))
    if open_head:
        draw.line([(x2, y2), p1], fill=color, width=2)
        draw.line([(x2, y2), p2], fill=color, width=2)
    else:
        draw.polygon([(x2, y2), p1, p2], fill=color)


def draw_dashed_line(draw: ImageDraw.ImageDraw, p1: Tuple[float, float], p2: Tuple[float, float], color: str = "#374151", width: int = 2, dash: int = 8, gap: int = 6):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    cur = 0.0
    while cur < dist:
        nxt = min(cur + dash, dist)
        draw.line([(x1 + ux * cur, y1 + uy * cur), (x1 + ux * nxt, y1 + uy * nxt)], fill=color, width=width)
        cur += dash + gap


def draw_ortho_arrow(
    draw: ImageDraw.ImageDraw,
    points: List[Tuple[float, float]],
    color: str = "#1F2937",
    width: int = 2,
    dashed: bool = False,
    open_head: bool = False,
):
    for i in range(len(points) - 1):
        if dashed:
            draw_dashed_line(draw, points[i], points[i + 1], color=color, width=width)
        else:
            draw.line([points[i], points[i + 1]], fill=color, width=width)
    if len(points) >= 2:
        x1, y1 = points[-2]
        x2, y2 = points[-1]
        draw_arrowhead(draw, x1, y1, x2, y2, color=color, size=9, open_head=open_head)


def draw_actor(draw: ImageDraw.ImageDraw, cx: float, cy: float, label: str, font: ImageFont.FreeTypeFont, color: str = "#1E293B"):
    r = 11
    draw.ellipse([cx - r, cy - 30 - r, cx + r, cy - 30 + r], outline=color, width=2, fill="#FFFFFF")
    draw.line([(cx, cy - 30 + r), (cx, cy + 4)], fill=color, width=2)
    draw.line([(cx - 16, cy - 10), (cx + 16, cy - 10)], fill=color, width=2)
    draw.line([(cx, cy + 4), (cx - 14, cy + 26)], fill=color, width=2)
    draw.line([(cx, cy + 4), (cx + 14, cy + 26)], fill=color, width=2)
    if label:
        draw_centered_text(draw, cx, cy + 44, label, font, max_width=155, fill=color)


def draw_label_pill(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    text: str,
    font: ImageFont.FreeTypeFont,
    text_color: str = "#111827",
    bg_color: str = "#FFFFFF",
    border_color: Optional[str] = "#E2E8F0",
    pad_x: int = 7,
    pad_y: int = 4,
    max_width: int = 240,
) -> Tuple[int, int]:
    lines = wrap_text(draw, text, font, max_width)
    if not lines:
        return 0, 0
    widths, heights = [], []
    for ln in lines:
        bb = draw.textbbox((0, 0), ln, font=font)
        widths.append(bb[2] - bb[0])
        heights.append(bb[3] - bb[1])
    ls = 3
    tw = max(widths)
    th = sum(heights) + ls * (len(lines) - 1)
    rx1, ry1 = cx - tw / 2 - pad_x, cy - th / 2 - pad_y
    rx2, ry2 = cx + tw / 2 + pad_x, cy + th / 2 + pad_y
    draw.rounded_rectangle([rx1, ry1, rx2, ry2], radius=6, fill=bg_color, outline=border_color, width=1 if border_color else 0)
    y = cy - th / 2
    for ln, w, h in zip(lines, widths, heights):
        draw.text((cx - w / 2, y), ln, font=font, fill=text_color)
        y += h + ls
    return tw + pad_x * 2, th + pad_y * 2


# ==============================================================================
# 1. SWIMLANE ACTIVITY DIAGRAM RENDERER
# ==============================================================================
LANE_PALETTE = [
    ("#DBEAFE", "#1E3A8A"),  # Blue (Khach hang)
    ("#FEF3C7", "#78350F"),  # Amber (Nhan vien / Phuc vu)
    ("#DCFCE7", "#14532D"),  # Green (He thong POS)
    ("#FCE7F3", "#831843"),  # Pink (Bep / Quay bia)
    ("#EDE9FE", "#4C1D95"),  # Violet (Quan ly / Thu ngan)
]


@dataclass
class ActivityNode:
    id: str
    lane: int
    kind: str  # "start", "end", "action", "decision"
    text: str = ""
    row: float = 0
    subcol: float = 0.0  # offset fraction within lane (-0.25 to +0.25)


@dataclass
class ActivityEdge:
    src: str
    dst: str
    label: str = ""
    exit_side: str = "auto"   # "bottom", "left", "right", "top", "auto"
    enter_side: str = "auto"  # "top", "left", "right", "auto"
    route_offset: float = 0.0 # horizontal detour offset for loops


def render_activity_diagram(
    out_path: str,
    title: str,
    lanes: List[str],
    nodes: List[ActivityNode],
    edges: List[ActivityEdge],
    lane_width: int = 340,
    row_height: int = 122,
):
    has_subcol = any(abs(n.subcol) > 0.01 for n in nodes)
    if has_subcol and lane_width < 460:
        lane_width = 460
    row_height = max(row_height, 122)
    n_lanes = len(lanes)
    margin_x = 44
    margin_top = 82
    header_h = 48
    max_row = max((n.row for n in nodes), default=1)
    width = margin_x * 2 + n_lanes * lane_width
    height = margin_top + header_h + int((max_row + 1.55) * row_height) + 46

    img = Image.new("RGB", (width, height), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    f_title = load_font(22, bold=True)
    f_lane = load_font(16, bold=True)
    f_node = load_font(14, bold=False)
    f_edge = load_font(12, bold=True)

    # Title
    draw_centered_text(draw, width / 2, 38, title, f_title, max_width=width - 80, fill="#0F172A")

    # Draw swimlanes
    top_y = margin_top
    bot_y = height - 30
    for idx, lane_name in enumerate(lanes):
        lx = margin_x + idx * lane_width
        bg, fg = LANE_PALETTE[idx % len(LANE_PALETTE)]
        draw.rectangle([lx, top_y, lx + lane_width, top_y + header_h], fill=bg, outline="#334155", width=2)
        draw.rectangle([lx, top_y + header_h, lx + lane_width, bot_y], fill="#FFFFFF", outline="#CBD5E1", width=1)
        draw_centered_text(draw, lx + lane_width / 2, top_y + header_h / 2, lane_name, f_lane, max_width=lane_width - 24, fill=fg)

    # Outer border
    draw.rectangle([margin_x, top_y, margin_x + n_lanes * lane_width, bot_y], outline="#334155", width=2)

    # Compute node geometries
    geom: Dict[str, Tuple[float, float, float, float]] = {}  # id -> (cx, cy, w, h)
    dummy_draw = draw
    for n in nodes:
        adj_sub = n.subcol
        if adj_sub < -0.05:
            adj_sub = -0.265
        elif adj_sub > 0.05:
            adj_sub = 0.265
        cx = margin_x + (n.lane + 0.5 + adj_sub) * lane_width
        cy = top_y + header_h + 58 + n.row * row_height
        if n.kind in ("start", "end"):
            w, h = 28, 28
        elif n.kind == "decision":
            lines = wrap_text(dummy_draw, n.text, f_node, int(lane_width * 0.34))
            max_lw = max((dummy_draw.textbbox((0, 0), ln, font=f_node)[2] - dummy_draw.textbbox((0, 0), ln, font=f_node)[0] for ln in lines), default=80)
            text_h = max(1, len(lines)) * 18
            w = max(186, min(int(lane_width * 0.74), int(max_lw * 1.9 + 34)))
            h = max(84, int((text_h + 18) * 1.9))
        else:
            is_sub = abs(n.subcol) > 0.05
            max_tw = int(lane_width * (0.31 if is_sub else 0.72))
            lines = wrap_text(dummy_draw, n.text, f_node, max_tw)
            text_h = max(1, len(lines)) * 18
            w = max(124, min(int(lane_width * (0.40 if is_sub else 0.86)), max_tw + 24))
            h = max(48, text_h + 22)
        geom[n.id] = (cx, cy, w, h)

    node_map = {n.id: n for n in nodes}

    def port(nid: str, side: str) -> Tuple[float, float]:
        cx, cy, w, h = geom[nid]
        if side == "top":
            return cx, cy - h / 2
        if side == "bottom":
            return cx, cy + h / 2
        if side == "left":
            return cx - w / 2, cy
        if side == "right":
            return cx + w / 2, cy
        return cx, cy

    # Draw nodes first (with soft drop shadow)
    for n in nodes:
        cx, cy, w, h = geom[n.id]
        fill_soft = {
            0: "#EFF6FF",
            1: "#FFFBEB",
            2: "#F0FDF4",
            3: "#FDF2F8",
            4: "#F5F3FF",
        }.get(n.lane % 5, "#F9FAFB")

        if n.kind == "start":
            draw.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], fill="#0F172A")
        elif n.kind == "end":
            draw.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill="#FFFFFF", outline="#0F172A", width=2)
            draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill="#0F172A")
        elif n.kind == "decision":
            pts_sh = [(cx + 3, cy - h / 2 + 3), (cx + w / 2 + 3, cy + 3), (cx + 3, cy + h / 2 + 3), (cx - w / 2 + 3, cy + 3)]
            draw.polygon(pts_sh, fill="#E2E8F0")
            pts = [(cx, cy - h / 2), (cx + w / 2, cy), (cx, cy + h / 2), (cx - w / 2, cy)]
            draw.polygon(pts, fill=fill_soft, outline="#334155", width=2)
            draw_centered_text(draw, cx, cy, n.text, f_node, max_width=int(w * 0.56), fill="#0F172A")
        else:
            draw.rounded_rectangle([cx - w / 2 + 3, cy - h / 2 + 3, cx + w / 2 + 3, cy + h / 2 + 3], radius=12, fill="#E2E8F0")
            draw.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=12, fill=fill_soft, outline="#334155", width=2)
            draw_centered_text(draw, cx, cy, n.text, f_node, max_width=int(w - 20), fill="#0F172A")

    # Compute & draw connectors first, then draw edge label pills ON TOP so lines never cut labels
    pending_labels: List[Tuple[float, float, str]] = []
    for e in edges:
        scx, scy, sw, sh = geom[e.src]
        dcx, dcy, dw, dh = geom[e.dst]

        es = e.exit_side
        ins = e.enter_side
        if es == "auto":
            if abs(scy - dcy) < 15:
                es = "right" if dcx > scx else "left"
            elif dcy < scy - 20:
                es = "left" if dcx <= scx else "right"
            else:
                es = "bottom"
        if ins == "auto":
            if abs(scy - dcy) < 15:
                ins = "left" if dcx > scx else "right"
            elif dcy < scy - 20:
                ins = "left" if dcx <= scx else "right"
            else:
                ins = "top" if abs(dcx - scx) < 25 or dcy > scy + 25 else ("left" if dcx > scx else "right")

        p_start = port(e.src, es)
        p_end = port(e.dst, ins)

        if e.route_offset != 0:
            rx = scx + e.route_offset if es in ("left", "right") else p_start[0] + e.route_offset
            pts = [p_start, (rx, p_start[1]), (rx, p_end[1]), p_end]
        elif es == "bottom" and ins == "top":
            if abs(p_start[0] - p_end[0]) < 2:
                pts = [p_start, p_end]
            else:
                mid_y = (p_start[1] + p_end[1]) / 2
                pts = [p_start, (p_start[0], mid_y), (p_end[0], mid_y), p_end]
        elif es in ("left", "right") and ins == "top":
            pts = [p_start, (p_end[0], p_start[1]), p_end]
        elif es in ("left", "right") and ins in ("left", "right"):
            if abs(p_start[1] - p_end[1]) < 4 and es != ins:
                pts = [p_start, p_end]
            elif es != ins:
                mid_x = (p_start[0] + p_end[0]) / 2
                pts = [p_start, (mid_x, p_start[1]), (mid_x, p_end[1]), p_end]
            else:
                detour = -36 if es == "left" else 36
                rx = min(p_start[0], p_end[0]) + detour if es == "left" else max(p_start[0], p_end[0]) + detour
                pts = [p_start, (rx, p_start[1]), (rx, p_end[1]), p_end]
        elif es == "bottom" and ins in ("left", "right"):
            pts = [p_start, (p_start[0], p_end[1]), p_end]
        elif es == "top" and ins in ("left", "right"):
            pts = [p_start, (p_start[0], p_end[1]), p_end]
        elif es in ("left", "right") and ins == "bottom":
            pts = [p_start, (p_end[0], p_start[1]), p_end]
        else:
            mid_y = (p_start[1] + p_end[1]) / 2
            pts = [p_start, (p_start[0], mid_y), (p_end[0], mid_y), p_end]

        draw_ortho_arrow(draw, pts, color="#334155", width=2)

        if e.label and len(pts) >= 2:
            if e.route_offset != 0 and len(pts) >= 4:
                lx = pts[1][0]
                ly = (pts[1][1] + pts[2][1]) / 2
            elif abs(pts[0][0] - pts[1][0]) > 46:
                lx = (pts[0][0] + pts[1][0]) / 2
                ly = pts[0][1]
            elif es in ("left", "right"):
                lx = pts[0][0] + (30 if es == "right" else -30)
                ly = pts[0][1]
            else:
                seg_dy = pts[1][1] - pts[0][1]
                lx = pts[0][0]
                ly = pts[0][1] + (min(26.0, abs(seg_dy) * 0.45) * (1 if seg_dy >= 0 else -1))
            pending_labels.append((lx, ly, e.label))

    for lx, ly, ltxt in pending_labels:
        draw_label_pill(draw, lx, ly, ltxt, f_edge, text_color="#92400E", bg_color="#FFFBEB", border_color="#F59E0B", pad_x=7, pad_y=3, max_width=130)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, "PNG")


# ==============================================================================
# 2. USE CASE DIAGRAM RENDERER
# ==============================================================================
@dataclass
class UCActor:
    id: str
    label: str
    x: float
    y: float
    side: str = "left"  # "left" or "right"


@dataclass
class UCEllipse:
    id: str
    label: str
    x: float
    y: float
    w: int = 210
    h: int = 58


@dataclass
class UCLink:
    src: str
    dst: str
    kind: str = "assoc"  # "assoc", "include", "extend"


def render_usecase_diagram(
    out_path: str,
    title: str,
    system_name: str,
    actors: List[UCActor],
    usecases: List[UCEllipse],
    links: List[UCLink],
    width: int = 1240,
    height: int = 860,
):
    img = Image.new("RGB", (width, height), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    f_title = load_font(22, bold=True)
    f_sys = load_font(17, bold=True)
    f_uc = load_font(14, bold=False)
    f_actor = load_font(15, bold=True)
    f_stereo = load_font(12, italic=True)

    draw_centered_text(draw, width / 2, 34, title, f_title, max_width=width - 80, fill="#0F172A")

    box_l, box_t, box_r, box_b = 240, 74, width - 240, height - 32
    draw.rounded_rectangle([box_l + 4, box_t + 4, box_r + 4, box_b + 4], radius=12, fill="#E2E8F0")
    draw.rounded_rectangle([box_l, box_t, box_r, box_b], radius=12, fill="#F8FAFC")
    draw.rounded_rectangle([box_l, box_t, box_r, box_t + 44], radius=12, fill="#FEF3C7")
    draw.rectangle([box_l, box_t + 24, box_r, box_t + 44], fill="#FEF3C7")
    draw_centered_text(draw, (box_l + box_r) / 2, box_t + 22, system_name, f_sys, max_width=box_r - box_l - 40, fill="#78350F")
    draw.line([(box_l, box_t + 44), (box_r, box_t + 44)], fill="#D97706", width=2)
    draw.rounded_rectangle([box_l, box_t, box_r, box_b], radius=12, outline="#334155", width=2)

    actor_map = {a.id: a for a in actors}
    uc_map = {u.id: u for u in usecases}

    # Draw actor-usecase solid associations first
    for lk in links:
        if lk.kind == "assoc" and lk.src in actor_map and lk.dst in uc_map:
            a = actor_map[lk.src]
            u = uc_map[lk.dst]
            sx = a.x + (26 if a.side == "left" else -26)
            sy = a.y - 4
            dx = u.x - u.w / 2 if a.side == "left" else u.x + u.w / 2
            dy = u.y
            draw.line([(sx, sy), (dx, dy)], fill="#64748B", width=2)

    # Draw Use Case ellipses with soft shadows
    for u in usecases:
        draw.ellipse([u.x - u.w / 2 + 3, u.y - u.h / 2 + 3, u.x + u.w / 2 + 3, u.y + u.h / 2 + 3], fill="#E2E8F0")
        draw.ellipse([u.x - u.w / 2, u.y - u.h / 2, u.x + u.w / 2, u.y + u.h / 2], fill="#FFFFFF", outline="#334155", width=2)
        draw_centered_text(draw, u.x, u.y, u.label, f_uc, max_width=u.w - 28, fill="#0F172A")

    # Draw include/extend dashed arrows AFTER ellipses so arrowheads & pills never get clipped
    stereo_pills: List[Tuple[float, float, str]] = []
    for lk in links:
        if lk.kind != "assoc":
            u1 = uc_map[lk.src]
            u2 = uc_map[lk.dst]
            ang1 = math.atan2((u2.y - u1.y) / u1.h, (u2.x - u1.x) / u1.w)
            ang2 = math.atan2((u1.y - u2.y) / u2.h, (u1.x - u2.x) / u2.w)
            p1 = (u1.x + (u1.w / 2) * math.cos(ang1), u1.y + (u1.h / 2) * math.sin(ang1))
            p2 = (u2.x + (u2.w / 2) * math.cos(ang2), u2.y + (u2.h / 2) * math.sin(ang2))
            draw_dashed_line(draw, p1, p2, color="#B45309", width=2)
            draw_arrowhead(draw, p1[0], p1[1], p2[0], p2[1], color="#B45309", size=9, open_head=True)
            mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
            lbl = "<<include>>" if lk.kind == "include" else "<<extend>>"
            stereo_pills.append((mx, my, lbl))

    for mx, my, lbl in stereo_pills:
        draw_label_pill(draw, mx, my, lbl, f_stereo, text_color="#92400E", bg_color="#FFFBEB", border_color="#FCD34D", pad_x=6, pad_y=2)

    for a in actors:
        draw_actor(draw, a.x, a.y, a.label, f_actor)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, "PNG")


# ==============================================================================
# 3. SEQUENCE DIAGRAM RENDERER (Boundary - Control - Entity)
# ==============================================================================
@dataclass
class SeqParticipant:
    id: str
    label: str
    kind: str  # "actor", "boundary", "control", "entity", "database"


@dataclass
class SeqStep:
    kind: str  # "msg", "ret", "self", "divider", "alt_start", "alt_else", "alt_end", "opt_start", "opt_end"
    src: str = ""
    dst: str = ""
    text: str = ""
    num: int = 0


def render_sequence_diagram(
    out_path: str,
    title: str,
    participants: List[SeqParticipant],
    steps: List[SeqStep],
    col_width: int = 235,
):
    col_width = max(col_width, 235)
    n_p = len(participants)
    margin_x = 95
    width = margin_x * 2 + n_p * col_width
    top_header_y = 115
    life_top = top_header_y + 56

    f_title = load_font(21, bold=True)
    f_part = load_font(14, bold=True)
    f_msg = load_font(13, bold=False)
    f_kw = load_font(12, bold=True)

    xs = {p.id: margin_x + (i + 0.5) * col_width for i, p in enumerate(participants)}

    # Pass 1: exact dynamic Y layout measurement
    m_draw = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    cur_y = float(life_top + 30)
    step_num = 1
    block_stack: List[Tuple[str, float, str, List[Tuple[float, str]]]] = []
    frames_to_draw: List[Tuple[str, float, float, str, List[Tuple[float, str]]]] = []
    layout_items: List[Tuple] = []

    for st in steps:
        if st.kind == "divider":
            cur_y += 12
            layout_items.append(("divider", cur_y, st.text))
            cur_y += 42
        elif st.kind in ("alt_start", "opt_start"):
            kw = "alt" if st.kind == "alt_start" else "opt"
            block_stack.append((kw, cur_y - 6, st.text, []))
            cur_y += 46
        elif st.kind == "alt_else":
            cur_y += 8
            if block_stack:
                block_stack[-1][3].append((cur_y - 6, st.text))
            cur_y += 40
        elif st.kind in ("alt_end", "opt_end"):
            if block_stack:
                kw, sy0, cond, elses = block_stack.pop()
                frames_to_draw.append((kw, sy0, cur_y + 4, cond, elses))
            cur_y += 28
        elif st.kind == "self":
            lbl = f"{step_num}. {st.text}"
            step_num += 1
            lines = wrap_text(m_draw, lbl, f_msg, max(160, col_width - 35))
            layout_items.append(("self", cur_y, st.src, lines))
            cur_y += max(56, 32 + 16 * len(lines))
        else:
            x1, x2 = xs[st.src], xs[st.dst]
            lbl = f"{step_num}. {st.text}"
            step_num += 1
            max_w = max(145, int(abs(x2 - x1) - 24))
            lines = wrap_text(m_draw, lbl, f_msg, max_w)
            needed_above = 17 * len(lines) + 18
            cur_y = max(cur_y, life_top + 28) + max(0, needed_above - 34)
            layout_items.append((st.kind, cur_y, st.src, st.dst, lines))
            cur_y += 46

    life_bot = cur_y + 18
    height = int(life_bot + 108)

    img = Image.new("RGB", (width, height), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw_centered_text(draw, width / 2, 34, title, f_title, max_width=width - 80, fill="#0F172A")

    def draw_icon(p: SeqParticipant, y_center: float, show_label_below: bool = True):
        cx = xs[p.id]
        if p.kind == "actor":
            draw_actor(draw, cx, y_center, p.label if show_label_below else "", f_part)
        elif p.kind == "boundary":
            r = 16
            draw.ellipse([cx - r + 4, y_center - r, cx + r + 4, y_center + r], fill="#EFF6FF", outline="#1E293B", width=2)
            draw.line([(cx - r - 8, y_center), (cx - r + 4, y_center)], fill="#1E293B", width=2)
            draw.line([(cx - r - 8, y_center - 13), (cx - r - 8, y_center + 13)], fill="#1E293B", width=2)
            if show_label_below:
                draw_centered_text(draw, cx, y_center + 34, p.label, f_part, max_width=col_width - 20, fill="#0F172A")
        elif p.kind == "control":
            r = 16
            draw.ellipse([cx - r, y_center - r, cx + r, y_center + r], fill="#FEF3C7", outline="#1E293B", width=2)
            draw_arrowhead(draw, cx + 6, y_center - r, cx - 2, y_center - r, color="#1E293B", size=8)
            if show_label_below:
                draw_centered_text(draw, cx, y_center + 34, p.label, f_part, max_width=col_width - 20, fill="#0F172A")
        elif p.kind == "entity":
            r = 16
            draw.ellipse([cx - r, y_center - r, cx + r, y_center + r], fill="#DCFCE7", outline="#1E293B", width=2)
            draw.line([(cx - r, y_center + r), (cx + r, y_center + r)], fill="#1E293B", width=2)
            if show_label_below:
                draw_centered_text(draw, cx, y_center + 34, p.label, f_part, max_width=col_width - 20, fill="#0F172A")
        else:  # database
            draw.rectangle([cx - 18, y_center - 12, cx + 18, y_center + 14], fill="#F1F5F9", outline="#1E293B", width=2)
            draw.ellipse([cx - 18, y_center - 18, cx + 18, y_center - 6], fill="#E2E8F0", outline="#1E293B", width=2)
            draw.arc([cx - 18, y_center + 8, cx + 18, y_center + 20], start=0, end=180, fill="#1E293B", width=2)
            if show_label_below:
                draw_centered_text(draw, cx, y_center + 34, p.label, f_part, max_width=col_width - 20, fill="#0F172A")

    # 1. Lifelines & Header/Footer Icons
    for p in participants:
        draw_icon(p, top_header_y - 10, True)
        draw_dashed_line(draw, (xs[p.id], life_top), (xs[p.id], life_bot), color="#94A3B8", width=2, dash=6, gap=6)

    # 2. Frames (alt/opt) + guarded pills covering lifelines cleanly
    for kw, sy0, sy1, cond, elses in frames_to_draw:
        fl, fr = margin_x - 18, width - margin_x + 18
        draw.rectangle([fl, sy0, fr, sy1], outline="#475569", width=2)
        draw.polygon([(fl, sy0), (fl + 54, sy0), (fl + 54, sy0 + 22), (fl + 44, sy0 + 28), (fl, sy0 + 28)], fill="#E2E8F0", outline="#475569", width=2)
        draw.text((fl + 10, sy0 + 6), kw, font=f_kw, fill="#0F172A")
        if cond:
            c_txt = f"[{cond}]"
            bb = draw.textbbox((0, 0), c_txt, font=f_kw)
            cw = bb[2] - bb[0]
            draw_label_pill(draw, fl + 64 + cw / 2 + 6, sy0 + 13, c_txt, f_kw, text_color="#92400E", bg_color="#FFFBEB", border_color="#FCD34D", pad_x=7, pad_y=3, max_width=width - 200)
        for ey, econd in elses:
            draw_dashed_line(draw, (fl, ey), (fr, ey), color="#64748B", width=2)
            if econd:
                ec_txt = f"[{econd}]"
                bb = draw.textbbox((0, 0), ec_txt, font=f_kw)
                ecw = bb[2] - bb[0]
                draw_label_pill(draw, fl + 16 + ecw / 2 + 6, ey + 15, ec_txt, f_kw, text_color="#92400E", bg_color="#FFFBEB", border_color="#FCD34D", pad_x=7, pad_y=3, max_width=width - 200)

    # 3. Dividers & Arrows + White-pilled message text
    for item in layout_items:
        kind = item[0]
        if kind == "divider":
            _, cy, txt = item
            draw.line([(margin_x, cy), (width - margin_x, cy)], fill="#334155", width=2)
            draw.line([(margin_x, cy + 4), (width - margin_x, cy + 4)], fill="#334155", width=2)
            draw_label_pill(draw, width / 2, cy + 2, txt, f_part, text_color="#0F172A", bg_color="#F1F5F9", border_color="#475569", pad_x=14, pad_y=5, max_width=width - 180)
        elif kind == "self":
            _, cy, src, lines = item
            cx = xs[src]
            draw.line([(cx, cy), (cx + 42, cy), (cx + 42, cy + 24), (cx, cy + 24)], fill="#1E293B", width=2)
            draw_arrowhead(draw, cx + 10, cy + 24, cx, cy + 24, color="#1E293B", size=8)
            txt = "\n".join(lines)
            max_lw = max((draw.textbbox((0, 0), ln, font=f_msg)[2] - draw.textbbox((0, 0), ln, font=f_msg)[0] for ln in lines), default=80)
            draw_label_pill(draw, cx + 52 + max_lw / 2 + 6, cy + 12, txt, f_msg, text_color="#0F172A", bg_color="#FFFFFF", border_color="#E2E8F0", pad_x=6, pad_y=3, max_width=col_width)
        else:
            _, cy, src, dst, lines = item
            x1, x2 = xs[src], xs[dst]
            if kind == "ret":
                draw_dashed_line(draw, (x1, cy), (x2, cy), color="#475569", width=2)
                draw_arrowhead(draw, x1, cy, x2, cy, color="#475569", size=9, open_head=True)
            else:
                draw.line([(x1, cy), (x2, cy)], fill="#1E293B", width=2)
                draw_arrowhead(draw, x1, cy, x2, cy, color="#1E293B", size=9)
            mx = (x1 + x2) / 2
            txt = "\n".join(lines)
            pill_h = 16 * len(lines) + 6
            draw_label_pill(draw, mx, cy - pill_h / 2 - 5, txt, f_msg, text_color="#0F172A", bg_color="#FFFFFF", border_color="#E2E8F0", pad_x=6, pad_y=3, max_width=max(160, int(abs(x2 - x1) - 16)))

    for p in participants:
        draw_icon(p, life_bot + 30, True)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, "PNG")


# ==============================================================================
# 4. CLASS DIAGRAM RENDERER
# ==============================================================================
@dataclass
class UMLClassBox:
    id: str
    name: str
    attrs: List[str]
    methods: List[str]
    col: int
    row: int
    stereotype: str = ""


@dataclass
class UMLClassLink:
    src: str
    dst: str
    label: str = ""
    src_mult: str = ""
    dst_mult: str = ""
    kind: str = "assoc"  # "assoc", "comp", "aggr", "dep"


def render_class_diagram(
    out_path: str,
    title: str,
    classes: List[UMLClassBox],
    links: List[UMLClassLink],
    col_w: int = 440,
    row_h: int = 355,
):
    col_w = max(col_w, 480)
    row_h = max(row_h, 365)
    max_col = max(c.col for c in classes) + 1
    max_row = max(c.row for c in classes) + 1
    margin_x = 46
    margin_top = 82
    width = margin_x * 2 + max_col * col_w
    height = margin_top + max_row * row_h + 74

    img = Image.new("RGB", (width, height), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    f_title = load_font(22, bold=True)
    f_cls = load_font(15, bold=True)
    f_item = load_font(12, bold=False)
    f_item_bold = load_font(12, bold=True)
    f_badge = load_font(10, bold=True)
    f_mult = load_font(11, bold=True)
    f_lbl = load_font(12, bold=True)
    f_leg = load_font(12, bold=False)
    f_leg_b = load_font(12, bold=True)

    draw_centered_text(draw, width / 2, 34, title, f_title, max_width=width - 80, fill="#0F172A")

    boxes: Dict[str, Tuple[float, float, float, float]] = {}  # id -> (x1, y1, x2, y2)
    box_w = 295  # 295px card width, 185px generous corridor between columns
    for c in classes:
        cx = margin_x + (c.col + 0.5) * col_w
        top = margin_top + c.row * row_h + 12
        hdr_h = 34 if not c.stereotype else 48
        attr_h = max(24, len(c.attrs) * 17 + 14)
        meth_h = max(24, len(c.methods) * 17 + 14)
        total_h = min(row_h - 60, hdr_h + attr_h + meth_h)
        boxes[c.id] = (cx - box_w / 2, top, cx + box_w / 2, top + total_h)

    # 1. Draw class boxes FIRST (with soft drop shadow & distinct PK/FK colors)
    for c in classes:
        x1, y1, x2, y2 = boxes[c.id]
        draw.rectangle([x1 + 4, y1 + 4, x2 + 4, y2 + 4], fill="#E2E8F0")
        draw.rectangle([x1, y1, x2, y2], fill="#FFFFFF", outline="#1E293B", width=2)
        hdr_h = 34 if not c.stereotype else 46
        draw.rectangle([x1, y1, x2, y1 + hdr_h], fill="#FEF3C7", outline="#1E293B", width=2)
        draw.line([(x1 + 1, y1 + hdr_h), (x2 - 1, y1 + hdr_h)], fill="#D97706", width=2)
        if c.stereotype:
            draw_centered_text(draw, (x1 + x2) / 2, y1 + 13, c.stereotype, f_item, max_width=int(box_w - 14), fill="#78350F")
            draw_centered_text(draw, (x1 + x2) / 2, y1 + 32, c.name, f_cls, max_width=int(box_w - 14), fill="#0F172A")
        else:
            draw_centered_text(draw, (x1 + x2) / 2, y1 + hdr_h / 2, c.name, f_cls, max_width=int(box_w - 14), fill="#0F172A")

        cy = y1 + hdr_h + 7
        for a in c.attrs:
            if cy + 15 < y2 - 24:
                is_pk = "[PK]" in a
                is_fk = "[FK]" in a
                clean_text = a.replace("[PK]", "").replace("[FK]", "").strip()

                if is_pk:
                    # Khóa chính: chữ đỏ thẫm + badge PK đỏ nổi bật
                    draw.text((x1 + 11, cy), clean_text, font=f_item_bold, fill="#991B1B")
                    bw, bh = 24, 14
                    bx = x2 - bw - 8
                    by = cy + 1
                    draw.rounded_rectangle([bx, by, bx + bw, by + bh], radius=4, fill="#FEE2E2", outline="#EF4444", width=1)
                    draw_centered_text(draw, bx + bw / 2, by + bh / 2, "PK", f_badge, max_width=bw, fill="#B91C1C")
                elif is_fk:
                    # Khóa ngoại: chữ xanh dương + badge FK xanh nổi bật
                    draw.text((x1 + 11, cy), clean_text, font=f_item, fill="#1D4ED8")
                    bw, bh = 24, 14
                    bx = x2 - bw - 8
                    by = cy + 1
                    draw.rounded_rectangle([bx, by, bx + bw, by + bh], radius=4, fill="#DBEAFE", outline="#3B82F6", width=1)
                    draw_centered_text(draw, bx + bw / 2, by + bh / 2, "FK", f_badge, max_width=bw, fill="#1E40AF")
                else:
                    # Thuộc tính thường: chữ xám đen chuẩn
                    draw.text((x1 + 11, cy), clean_text, font=f_item, fill="#334155")
                cy += 17

        cy += 4
        draw.line([(x1, cy), (x2, cy)], fill="#CBD5E1", width=1)
        cy += 6
        for m in c.methods:
            if cy + 15 < y2 - 4:
                draw.text((x1 + 11, cy), m, font=f_item, fill="#0F766E")
                cy += 17

    # 2. Draw connectors AFTER boxes so arrowheads, diamonds, and pills are NEVER clipped by boxes
    link_pills: List[Tuple[float, float, str, str, Optional[str], str]] = []
    for lk in links:
        x1a, y1a, x2a, y2a = boxes[lk.src]
        x1b, y1b, x2b, y2b = boxes[lk.dst]
        cxa, cya = (x1a + x2a) / 2, (y1a + y2a) / 2
        cxb, cyb = (x1b + x2b) / 2, (y1b + y2b) / 2

        dx, dy = cxb - cxa, cyb - cya
        is_diag = abs(dx) > 100 and abs(dy) > 100
        if is_diag:
            # Exit near bottom-side port cleanly so horizontal row-center port stays clear
            start_y = y2a - 24
            end_y = y1b + 42
            p1 = (x1a, start_y) if dx < 0 else (x2a, start_y)
            p2 = (x2b, end_y) if dx < 0 else (x1b, end_y)
            mx = (p1[0] + p2[0]) / 2
            pts = [p1, (mx, start_y), (mx, end_y), p2]
        elif abs(dx) >= abs(dy):
            # Cùng hàng (đoạn ngang thẳng tắp): dùng chung độ cao connect_y
            connect_y = max(y1a, y1b) + 85.0
            p1 = (x2a, connect_y) if dx > 0 else (x1a, connect_y)
            p2 = (x1b, connect_y) if dx > 0 else (x2b, connect_y)
            pts = [p1, p2]
        else:
            # Cùng cột (đoạn dọc thẳng tắp): dùng chung trục đứng connect_x
            connect_x = (cxa + cxb) / 2
            p1 = (connect_x, y2a) if dy > 0 else (connect_x, y1a)
            p2 = (connect_x, y1b) if dy > 0 else (connect_x, y2b)
            pts = [p1, p2]

        for i in range(len(pts) - 1):
            if lk.kind == "dep":
                draw_dashed_line(draw, pts[i], pts[i + 1], color="#475569", width=2)
            else:
                draw.line([pts[i], pts[i + 1]], fill="#334155", width=2)

        if lk.kind == "dep":
            draw_arrowhead(draw, pts[-2][0], pts[-2][1], pts[-1][0], pts[-1][1], color="#475569", size=9, open_head=True)
        elif lk.kind in ("comp", "aggr"):
            px, py = pts[0]
            nx, ny = pts[1]
            ang = math.atan2(ny - py, nx - px)
            d = 10
            dp = [
                (px, py),
                (px + d * math.cos(ang - 0.5), py + d * math.sin(ang - 0.5)),
                (px + 2 * d * math.cos(ang), py + 2 * d * math.sin(ang)),
                (px + d * math.cos(ang + 0.5), py + d * math.sin(ang + 0.5)),
            ]
            draw.polygon(dp, fill="#1E293B" if lk.kind == "comp" else "#FFFFFF", outline="#1E293B", width=2)

        # Vector-aware placement of cardinalities strictly OUTSIDE box borders
        def _mult_pos(p_edge: Tuple[float, float], p_next: Tuple[float, float], has_diamond: bool) -> Tuple[float, float]:
            vx, vy = p_next[0] - p_edge[0], p_next[1] - p_edge[1]
            dist = max(1.0, math.hypot(vx, vy))
            ux, uy = vx / dist, vy / dist
            along = 48.0 if has_diamond else 36.0
            if abs(ux) >= abs(uy):
                return p_edge[0] + ux * along, p_edge[1] - 18.0
            return p_edge[0] + 38.0, p_edge[1] + uy * 26.0

        if lk.src_mult:
            sx, sy = _mult_pos(pts[0], pts[1], lk.kind in ("comp", "aggr"))
            link_pills.append((sx, sy, lk.src_mult, "#9A3412", "#F59E0B", "#FFFBEB"))
        if lk.dst_mult:
            ex, ey = _mult_pos(pts[-1], pts[-2], False)
            link_pills.append((ex, ey, lk.dst_mult, "#9A3412", "#F59E0B", "#FFFBEB"))
        if lk.label:
            if len(pts) >= 4:
                lx = (pts[1][0] + pts[2][0]) / 2
                ly = (pts[1][1] + pts[2][1]) / 2
            else:
                lx = (pts[0][0] + pts[1][0]) / 2
                if abs(pts[1][0] - pts[0][0]) >= abs(pts[1][1] - pts[0][1]):
                    # Đường ngang: đặt tên quan hệ ở DƯỚI đường kẻ (+18px), bản số ở TRÊN (-18px)
                    ly = (pts[0][1] + pts[1][1]) / 2 + 18.0
                else:
                    # Đường dọc: đặt tên quan hệ ở chính giữa khoảng trống
                    ly = (pts[0][1] + pts[1][1]) / 2
            link_pills.append((lx, ly, lk.label, "#0F172A", "#94A3B8", "#F8FAFC"))

    for px, py, txt, tc, bc, bg in link_pills:
        is_mult = "Một" in txt or "Nhiều" in txt
        draw_label_pill(
            draw, px, py, txt, f_mult if is_mult else f_lbl,
            text_color=tc, bg_color=bg, border_color=bc,
            pad_x=7, pad_y=3, max_width=210,
        )

    # 3. Legend bar at the bottom
    leg_y = height - 38
    draw.rounded_rectangle([margin_x, leg_y - 14, width - margin_x, leg_y + 18], radius=8, fill="#F8FAFC", outline="#CBD5E1", width=1)
    # Legend items
    cur_lx = margin_x + 18
    draw.text((cur_lx, leg_y - 8), "CHÚ THÍCH:", font=f_leg_b, fill="#0F172A")
    cur_lx += 90

    # PK badge
    draw.rounded_rectangle([cur_lx, leg_y - 8, cur_lx + 24, leg_y + 8], radius=4, fill="#FEE2E2", outline="#EF4444", width=1)
    draw_centered_text(draw, cur_lx + 12, leg_y, "PK", f_badge, max_width=24, fill="#B91C1C")
    cur_lx += 30
    draw.text((cur_lx, leg_y - 8), "Khóa chính (Primary Key - Đỏ)", font=f_leg, fill="#7F1D1D")
    cur_lx += 215

    # FK badge
    draw.rounded_rectangle([cur_lx, leg_y - 8, cur_lx + 24, leg_y + 8], radius=4, fill="#DBEAFE", outline="#3B82F6", width=1)
    draw_centered_text(draw, cur_lx + 12, leg_y, "FK", f_badge, max_width=24, fill="#1E40AF")
    cur_lx += 30
    draw.text((cur_lx, leg_y - 8), "Khóa ngoại (Foreign Key - Xanh)", font=f_leg, fill="#1E40AF")
    cur_lx += 225

    # Cardinality pill
    draw.rounded_rectangle([cur_lx, leg_y - 9, cur_lx + 60, leg_y + 9], radius=6, fill="#FFFBEB", outline="#F59E0B", width=1)
    draw_centered_text(draw, cur_lx + 30, leg_y, "1 (Một)", f_badge, max_width=60, fill="#9A3412")
    cur_lx += 66
    draw.rounded_rectangle([cur_lx, leg_y - 9, cur_lx + 68, leg_y + 9], radius=6, fill="#FFFBEB", outline="#F59E0B", width=1)
    draw_centered_text(draw, cur_lx + 34, leg_y, "N (Nhiều)", f_badge, max_width=68, fill="#9A3412")
    cur_lx += 76
    draw.text((cur_lx, leg_y - 8), "Bản số: Một - Nhiều (1 - N), Một - Một (1 - 1), Nhiều - Nhiều (N - N)", font=f_leg, fill="#9A3412")
    cur_lx += 430

    # Diamond symbol
    draw.polygon([(cur_lx + 8, leg_y), (cur_lx + 14, leg_y - 6), (cur_lx + 20, leg_y), (cur_lx + 14, leg_y + 6)], fill="#1E293B", outline="#1E293B")
    cur_lx += 26
    draw.text((cur_lx, leg_y - 8), "Hợp thành (Composition)", font=f_leg, fill="#334155")
    cur_lx += 170

    draw.polygon([(cur_lx + 8, leg_y), (cur_lx + 14, leg_y - 6), (cur_lx + 20, leg_y), (cur_lx + 14, leg_y + 6)], fill="#FFFFFF", outline="#1E293B")
    cur_lx += 26
    draw.text((cur_lx, leg_y - 8), "Thu nạp (Aggregation)", font=f_leg, fill="#334155")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, "PNG")


# ==============================================================================
# 5. STATE & MINDMAP RENDERERS
# ==============================================================================
def render_state_diagram(out_path: str, title: str):
    width, height = 1340, 790
    img = Image.new("RGB", (width, height), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    f_title = load_font(22, bold=True)
    f_sec = load_font(16, bold=True)
    f_box = load_font(14, bold=True)
    f_lbl = load_font(12, bold=True)

    draw_centered_text(draw, width / 2, 32, title, f_title, max_width=width - 80, fill="#0F172A")

    # Section 1: Trang thai Ban
    draw.rounded_rectangle([36, 66, width - 36, 396], radius=14, fill="#F8FAFC", outline="#CBD5E1", width=2)
    draw.text((58, 78), "A. Vòng đời Trạng thái Bàn (Ban - Table Lifecycle)", font=f_sec, fill="#92400E")

    t_states = {
        "AVAILABLE": (200, 238, "#DCFCE7", "Trống\n(Sẵn sàng)"),
        "RESERVED": (510, 162, "#E0E7FF", "Đã đặt trước\n(Reserved)"),
        "OCCUPIED": (590, 320, "#FEF3C7", "Có khách\n(Đang phục vụ)"),
        "PAYING": (910, 320, "#EDE9FE", "Chờ thanh toán\n(NV13)"),
        "CLEANING": (1150, 238, "#E0F2FE", "Chờ dọn\n(NV15-NV16)"),
    }
    bw, bh = 180, 68
    for k, (x, y, bg, lbl) in t_states.items():
        draw.rounded_rectangle([x - bw / 2 + 3, y - bh / 2 + 3, x + bw / 2 + 3, y + bh / 2 + 3], radius=16, fill="#E2E8F0")
        draw.rounded_rectangle([x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2], radius=16, fill=bg, outline="#334155", width=2)
        draw_centered_text(draw, x, y, lbl, f_box, max_width=bw - 18, fill="#0F172A")

    # Start dot + transitions
    draw.ellipse([66, 228, 86, 248], fill="#0F172A")
    draw_ortho_arrow(draw, [(86, 238), (110, 238)], color="#334155")
    draw_ortho_arrow(draw, [(200, 204), (200, 162), (420, 162)], color="#334155")
    draw_ortho_arrow(draw, [(600, 162), (600, 286)], color="#334155")
    draw_ortho_arrow(draw, [(200, 272), (200, 320), (500, 320)], color="#334155")
    draw_ortho_arrow(draw, [(680, 320), (820, 320)], color="#334155")
    draw_ortho_arrow(draw, [(1000, 320), (1150, 320), (1150, 272)], color="#334155")
    draw_ortho_arrow(draw, [(1150, 204), (1150, 118), (200, 118), (200, 204)], color="#15803D")

    draw_label_pill(draw, 305, 162, "Khách đặt bàn", f_lbl, "#1E293B", "#FFFFFF", "#CBD5E1", pad_x=7, pad_y=3)
    draw_label_pill(draw, 600, 224, "Khách đến nhận bàn", f_lbl, "#1E293B", "#FFFFFF", "#CBD5E1", pad_x=7, pad_y=3)
    draw_label_pill(draw, 345, 320, "NV02: Đón khách trực tiếp", f_lbl, "#1E293B", "#FFFFFF", "#CBD5E1", pad_x=7, pad_y=3)
    draw_label_pill(draw, 750, 320, "NV13: Xin TT", f_lbl, "#1E293B", "#FFFFFF", "#CBD5E1", pad_x=7, pad_y=3)
    draw_label_pill(draw, 1075, 320, "NV14-15: Đã TT", f_lbl, "#1E293B", "#FFFFFF", "#CBD5E1", pad_x=7, pad_y=3)
    draw_label_pill(draw, 680, 118, "NV16: Dọn xong -> Trống", f_lbl, "#14532D", "#F0FDF4", "#86EFAC", pad_x=9, pad_y=3)

    # Section 2: Trang thai Mon an / Do uong
    draw.rounded_rectangle([36, 414, width - 36, 754], radius=14, fill="#F8FAFC", outline="#CBD5E1", width=2)
    draw.text((58, 428), "B. Vòng đời Trạng thái Món ăn / Bia (ChiTietDonHang - Order Item Lifecycle)", font=f_sec, fill="#92400E")

    m_states = {
        "ORDERED": (220, 534, "#DBEAFE", "Đã đặt\n(NV04/NV09)"),
        "PREPARING": (540, 534, "#FEF3C7", "Đang chuẩn bị\n(Bếp/Quầy NV05)"),
        "READY": (860, 534, "#DCFCE7", "Sẵn sàng\n(Chờ bưng NV07)"),
        "SERVED": (1160, 534, "#D1FAE5", "Đã phục vụ\n(Hoàn tất)"),
        "UNAVAILABLE": (540, 682, "#FEE2E2", "Không thể phục vụ\n(Hết món NV06)"),
        "CANCELLED": (220, 682, "#F3F4F6", "Đã hủy\n(NV10)"),
    }
    for k, (x, y, bg, lbl) in m_states.items():
        draw.rounded_rectangle([x - bw / 2 + 3, y - bh / 2 + 3, x + bw / 2 + 3, y + bh / 2 + 3], radius=16, fill="#E2E8F0")
        draw.rounded_rectangle([x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2], radius=16, fill=bg, outline="#334155", width=2)
        draw_centered_text(draw, x, y, lbl, f_box, max_width=bw - 18, fill="#0F172A")

    draw.ellipse([74, 524, 94, 544], fill="#0F172A")
    draw_ortho_arrow(draw, [(94, 534), (130, 534)], color="#334155")
    draw_ortho_arrow(draw, [(310, 534), (450, 534)], color="#334155")
    draw_ortho_arrow(draw, [(630, 534), (770, 534)], color="#334155")
    draw_ortho_arrow(draw, [(950, 534), (1070, 534)], color="#334155")
    draw_ortho_arrow(draw, [(220, 568), (220, 648)], color="#334155")
    draw_ortho_arrow(draw, [(540, 568), (540, 648)], color="#B91C1C")
    draw_ortho_arrow(draw, [(450, 682), (310, 682)], color="#334155")

    draw_label_pill(draw, 380, 534, "Bếp/Quầy nhận", f_lbl, "#1E293B", "#FFFFFF", "#CBD5E1", pad_x=7, pad_y=3)
    draw_label_pill(draw, 700, 534, "Chế biến xong", f_lbl, "#1E293B", "#FFFFFF", "#CBD5E1", pad_x=7, pad_y=3)
    draw_label_pill(draw, 1010, 534, "Mang lên bàn", f_lbl, "#1E293B", "#FFFFFF", "#CBD5E1", pad_x=7, pad_y=3)
    draw_label_pill(draw, 220, 608, "Khách/PV hủy (NV10)", f_lbl, "#1E293B", "#FFFFFF", "#CBD5E1", pad_x=7, pad_y=3)
    draw_label_pill(draw, 540, 608, "Báo hết NL (NV06)", f_lbl, "#991B1B", "#FEF2F2", "#FCA5A5", pad_x=7, pad_y=3)
    draw_label_pill(draw, 380, 682, "Xác nhận hủy", f_lbl, "#1E293B", "#FFFFFF", "#CBD5E1", pad_x=7, pad_y=3)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, "PNG")


def render_mindmap(out_path: str, title: str):
    width, height = 1200, 740
    img = Image.new("RGB", (width, height), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    f_title = load_font(22, bold=True)
    f_center = load_font(17, bold=True)
    f_branch = load_font(15, bold=True)
    f_leaf = load_font(13, bold=False)

    draw_centered_text(draw, width / 2, 32, title, f_title, max_width=width - 80, fill="#111827")

    cx, cy = width / 2, height / 2 + 18
    branches = [
        ("1. Sai sót & Nhầm lẫn", 230, 232, "#FEE2E2", ["Ghi giấy rách/mất, sót món giờ cao điểm", "Tính tiền nhẩm/Excel dễ sai lệch hóa đơn", "Khó kiểm soát hủy/đổi món (NV10)"]),
        ("2. Chậm trễ phục vụ", 970, 232, "#FEF3C7", ["Chạy bàn chạy đi chạy lại báo bếp/quầy", "Không biết món nào Sẵn sàng (NV07)", "Quá tải khi 1 nhân viên giữ nhiều bàn (NV12)"]),
        ("3. Thiếu kiểm soát kho", 230, 538, "#E0E7FF", ["Không biết bom bia hơi sắp hết theo lít", "Khách gọi xong mới báo hết món (NV06)", "Khó kiểm kê thất thoát đầu/cuối ca"]),
        ("4. Bàn giao & Báo cáo", 970, 538, "#DCFCE7", ["Bàn giao ca miệng dễ quên bàn nợ (NV17)", "Chủ/Quản lý không xem doanh thu realtime", "Trải nghiệm khách kém, chờ thanh toán lâu"]),
    ]

    for btitle, bx, by, bg, leaves in branches:
        sign_y = -1 if by < cy else 1
        outer_y = by + sign_y * (54 + (len(leaves) - 1) * 42)
        draw.line([(cx, cy), (bx, by)], fill="#6B7280", width=3)
        draw.line([(bx, by + sign_y * 26), (bx, outer_y)], fill="#9CA3AF", width=2)
        draw.rounded_rectangle([bx - 165, by - 26, bx + 165, by + 26], radius=14, fill=bg, outline="#1F2937", width=2)
        draw_centered_text(draw, bx, by, btitle, f_branch, max_width=300)
        for i, lf in enumerate(leaves):
            ly = by + sign_y * (54 + i * 42)
            draw.rounded_rectangle([bx - 195, ly - 17, bx + 195, ly + 17], radius=8, fill="#FFFFFF", outline="#9CA3AF", width=1)
            draw_centered_text(draw, bx, ly, lf, f_leaf, max_width=370)

    draw.rounded_rectangle([cx - 150, cy - 42, cx + 150, cy + 42], radius=22, fill="#FEF3C7", outline="#B45309", width=3)
    draw_centered_text(draw, cx, cy, "Nhược điểm quy trình\nthủ công quán Bia hơi", f_center, max_width=280, fill="#78350F")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, "PNG")
