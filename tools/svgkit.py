"""极简 SVG 绘图工具，用于生成报告中的 UML 图 / 架构图 / 流程图。

只服务于本项目：矩形、椭圆、菱形、折线箭头、多行文本，中文字体走微软雅黑。
"""
import math
import os

FONT = "'Microsoft YaHei','PingFang SC','Noto Sans SC',sans-serif"
TEXT_SCALE = 1.2   # 图中字号整体放大，保证插入 Word 后仍可阅读
INK = "#1b1b33"
SUB = "#5b5b7a"
LINE = "#c9cbe0"
FILL = "#ffffff"
TINT = "#f2f3fb"
BRAND = "#5c5ce0"
BRAND_SOFT = "#ecebff"
AMBER = "#d97706"
AMBER_SOFT = "#fff4e2"
MINT = "#0f9d76"
MINT_SOFT = "#e8faf3"
ROSE = "#d92b47"
ROSE_SOFT = "#ffecef"
SKY = "#0284c7"
SKY_SOFT = "#e7f6fe"


def esc(s):
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def text_w(s, size):
    """粗略估算文本宽度：中文按 1em，英文数字按 0.55em"""
    w = 0.0
    for ch in str(s):
        if ord(ch) > 0x2E80:
            w += size * 1.0
        elif ch in "ilj.,:;'|!":
            w += size * 0.3
        elif ch.isupper():
            w += size * 0.66
        else:
            w += size * 0.55
    return w


def wrap(s, max_w, size):
    lines, cur = [], ""
    for ch in str(s):
        if text_w(cur + ch, size) > max_w and cur:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


class SVG:
    def __init__(self, w, h, bg="#ffffff"):
        self.w, self.h, self.bg = w, h, bg
        self.parts = []

    # ------------------------------------------------------------ 基础图元
    def add(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill=FILL, stroke=LINE, r=12, sw=1.4, dash=None, opacity=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        o = f' opacity="{opacity}"' if opacity is not None else ""
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" ry="{r}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}{o}/>'
        )

    def ellipse(self, cx, cy, rx, ry, fill=FILL, stroke=LINE, sw=1.4, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"{d}/>'
        )

    def diamond(self, cx, cy, w, h, fill=AMBER_SOFT, stroke=AMBER, sw=1.4):
        pts = f"{cx},{cy - h/2} {cx + w/2},{cy} {cx},{cy + h/2} {cx - w/2},{cy}"
        self.add(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def line(self, x1, y1, x2, y2, stroke=LINE, sw=1.4, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" '
            f'stroke-width="{sw}"{d} stroke-linecap="round"/>'
        )

    def poly(self, pts, stroke=LINE, sw=1.4, dash=None, fill="none"):
        p = " ".join(f"{x},{y}" for x, y in pts)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            f'<polyline points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d} '
            f'stroke-linejoin="round" stroke-linecap="round"/>'
        )

    def arrow_head(self, x, y, angle, color=LINE, size=9):
        a = math.radians(angle)
        p1 = (x, y)
        p2 = (x - size * math.cos(a - 0.42), y - size * math.sin(a - 0.42))
        p3 = (x - size * math.cos(a + 0.42), y - size * math.sin(a + 0.42))
        self.add(
            f'<polygon points="{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} '
            f'{p3[0]:.1f},{p3[1]:.1f}" fill="{color}" stroke="{color}" stroke-width="0.6"/>'
        )

    def arrow(self, x1, y1, x2, y2, color=LINE, sw=1.4, dash=None, head=True, both=False):
        self.line(x1, y1, x2, y2, color, sw, dash)
        if head:
            self.arrow_head(x2, y2, math.degrees(math.atan2(y2 - y1, x2 - x1)), color)
        if both:
            self.arrow_head(x1, y1, math.degrees(math.atan2(y1 - y2, x1 - x2)), color)

    def arrow_path(self, pts, color=LINE, sw=1.4, dash=None, head=True):
        self.poly(pts, color, sw, dash)
        if head:
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            self.arrow_head(x2, y2, math.degrees(math.atan2(y2 - y1, x2 - x1)), color)

    def text(self, x, y, s, size=14, fill=INK, anchor="start", weight="400",
             family=FONT, opacity=None, baseline="middle"):
        o = f' opacity="{opacity}"' if opacity is not None else ""
        size = round(size * TEXT_SCALE, 1)
        self.add(
            f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}" dominant-baseline="{baseline}"{o}>'
            f"{esc(s)}</text>"
        )

    def block(self, x, y, lines, size=14, lh=None, fill=INK, anchor="middle", weight="400", opacity=None):
        """多行文本，y 为首行基线"""
        lh = lh or size * 1.5
        for i, ln in enumerate(lines):
            self.text(x, y + i * lh, ln, size, fill, anchor, weight, opacity=opacity)

    def badge(self, x, y, s, fill=BRAND_SOFT, color=BRAND, size=12, padx=10, h=22):
        w = text_w(s, size) + padx * 2
        self.rect(x, y - h / 2, w, h, fill, fill, h / 2, 0)
        self.text(x + padx, y + 1, s, size, color, weight="600")
        return w

    # ------------------------------------------------------------ 组合图元
    def card(self, x, y, w, h, title, lines, fill=TINT, stroke=LINE, r=14, title_size=15,
             line_size=12.5, title_color=INK, align="middle"):
        self.rect(x, y, w, h, fill, stroke, r)
        cx = x + w / 2 if align == "middle" else x + 16
        anchor = "middle" if align == "middle" else "start"
        self.text(cx, y + 22, title, title_size, title_color, anchor, "600")
        if lines:
            for i, ln in enumerate(lines):
                self.text(cx, y + 44 + i * (line_size * 1.55), ln, line_size, SUB, anchor)

    def render(self):
        head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}">'
        )
        bg = f'<rect width="{self.w}" height="{self.h}" fill="{self.bg}"/>'
        return head + bg + "".join(self.parts) + "</svg>"


def save_html(svg, path, w=None, h=None):
    """把 SVG 以 2 倍尺寸铺满页面，方便 Chrome 截图得到高清 PNG"""
    scale = 2
    w = w or svg.w
    h = h or svg.h
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<style>html,body{{margin:0;padding:0;background:#fff;}}
svg{{display:block;width:{w * scale}px;height:{h * scale}px;}}</style></head>
<body>{svg.render()}</body></html>"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return w * scale, h * scale
