"""LAB6 slides: history of computing -> AI, then the lab (dataset, train/test, epoch/loss, augmentation,
Grad-CAM). Build: python lab6_slides.py LAB6_slides.pptx (needs python-pptx; the font TH Sarabun New)
Pictures in assets/ come from a real training run (make_pictures.py). Click animations are written
straight into each slide's <p:timing>: a shape with anim step n fades in on the n-th click."""
import json
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).parent
A = HERE / "assets"
W = A / "web"          # pictures from Wikimedia Commons, credits in web/credits.json
FONT = "TH Sarabun New"

# the camp look (SIITec Hackathon): bright grid paper, ink type, one orange, grey cards with a hairline
DARK = RGBColor(0x1F, 0x23, 0x28)     # ink: titles and the dark banners
GREEN = RGBColor(0xE8, 0x65, 0x0A)    # the accent (orange); name kept from the first look
LIME = GREEN
AMBER = RGBColor(0xF5, 0x9E, 0x42)    # orange light enough for text on ink
GOLD = RGBColor(0xC2, 0x41, 0x0C)     # orange dark enough for text on the light grid
INK = RGBColor(0x1F, 0x23, 0x28)
MUTED = RGBColor(0x5F, 0x66, 0x70)
TINT = RGBColor(0xF3, 0xF4, 0xF6)
LINE = RGBColor(0xD6, 0xD9, 0xDE)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xD7, 0x33, 0x3A)
OKGREEN = RGBColor(0x18, 0x93, 0x5A)
BLUE = RGBColor(0x1F, 0x7A, 0xD1)
FEATURE_PANEL = RGBColor(0x1C, 0x4A, 0x3C)
BOTTLE, CAN, PAPER = BLUE, RGBColor(0xC8, 0x55, 0x3D), RGBColor(0x9A, 0x74, 0x48)
FEATURE = [False]                     # the slide being built is a title / section slide (brackets, no footer)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
ANIMS = {}          # slide -> [(step, shape_id)]
COUNT = [0]


def new_slide(dark=False, footer=True):
    s = prs.slides.add_slide(BLANK)
    COUNT[0] += 1
    FEATURE[0] = dark
    s.shapes.add_picture(str(A / ("bg_grid_brackets.png" if dark else "bg_grid.png")), 0, 0, prs.slide_width, prs.slide_height)
    ANIMS[s.slide_id] = []
    if footer and not dark:
        text(s, 0.6, 7.0, 8, 0.35, "Manufacturing Lab 2 · LAB6 สอน AI คัดแยกขยะรีไซเคิล", 14, color=MUTED)
        text(s, 11.7, 7.0, 1.0, 0.35, str(COUNT[0]), 14, color=MUTED, align=PP_ALIGN.RIGHT)
    return s


def anim(s, shape, step, out=None):
    if step:
        ANIMS[s.slide_id].append((step, shape.shape_id, "in"))
    if out:
        ANIMS[s.slide_id].append((out, shape.shape_id, "out"))
    return shape


def eq(s, name, x, y, k=3.2, step=None, out=None):
    """A LaTeX equation picture (make_figures.py, 1500 dpi); k = how many times the 10 pt type size."""
    from PIL import Image
    w, h = Image.open(A / f"eq_{name}.png").size
    p = s.shapes.add_picture(str(A / f"eq_{name}.png"), Inches(x), Inches(y), Inches(w / 1500 * k), Inches(h / 1500 * k))
    return anim(s, p, step, out)


def text(s, x, y, w, h, content, size=22, bold=False, color=INK, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, step=None, spacing=None):
    """content: str, or list of paragraphs; a paragraph is a str or a list of (text, {bold,color,size})."""
    if FEATURE[0]:                    # the first look's dark slides, now on the bright grid
        color = {WHITE: INK, AMBER: GOLD}.get(color, color)
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    paras = content if isinstance(content, list) else [content]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        if spacing:
            para.space_after = Pt(spacing)
        runs = p if isinstance(p, list) else [(p, {})]
        for t, o in runs:
            r = para.add_run()
            r.text = t
            f = r.font
            f.name = FONT
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            c = o.get("color", color)
            f.color.rgb = {WHITE: INK, AMBER: GOLD}.get(c, c) if FEATURE[0] else c
            rpr = r._r.get_or_add_rPr()
            for tag in ("a:cs", "a:ea"):
                el = rpr.find(qn(tag))
                if el is None:
                    el = etree.SubElement(rpr, qn(tag))
                el.set("typeface", FONT)
    return anim(s, tb, step)


def box(s, x, y, w, h, fill=TINT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, step=None, radius=0.06):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill == FEATURE_PANEL:
        fill = WHITE
    if fill in (TINT, WHITE) and line is None and shape != MSO_SHAPE.OVAL:
        line = LINE
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(1)
    sh.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    return anim(s, sh, step)


def bubble(s, x, y, d, label, fill=GREEN, color=WHITE, size=20, step=None):
    c = box(s, x, y, d, d, fill=fill, shape=MSO_SHAPE.OVAL, step=step)
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(size), True, color
    return c


def pic(s, path, x, y, w=None, h=None, step=None, border=None):
    p = s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    if border is not None:
        p.line.color.rgb = border
        p.line.width = Pt(3)
    return anim(s, p, step)


def arrow(s, x1, y1, x2, y2, color=MUTED, step=None, width=2.5):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn("a:tailEnd"))
    tail.set("type", "triangle")
    tail.set("w", "med")
    tail.set("h", "med")
    return anim(s, c, step)


def title(s, t, sub=None, dark=False):
    text(s, 0.6, 0.35, 12.1, 0.8, t, 40, bold=True, color=WHITE if dark else DARK)
    if sub:
        text(s, 0.6, 1.1, 12.1, 0.5, sub, 22, color=LIME if dark else MUTED)


def notes(s, t):
    s.notes_slide.notes_text_frame.text = t


def card(s, x, y, w, h, year, who, what, img=None, step=None):
    """A person: portrait left, year + name + one line of what they did."""
    box(s, x, y, w, h, fill=TINT, step=step)
    d = h - 0.4
    pic(s, W / f"{img}.jpg", x + 0.2, y + 0.2, d, d, step=step)
    tx = x + 0.4 + d
    text(s, tx, y + 0.15, w - d - 0.55, 0.45, year, 22, bold=True, color=GOLD, step=step)
    text(s, tx, y + 0.55, w - d - 0.55, 0.5, who, 24, bold=True, color=DARK, step=step)
    text(s, tx, y + 1.05, w - d - 0.55, h - 1.1, what, 20, color=INK, step=step)


def csfont(font, size=None, bold=None):
    """Chart text: Thai and digits in the same face (otherwise Thai falls back to another font and size)."""
    font.name = FONT
    if size:
        font.size = Pt(size)
    if bold is not None:
        font.bold = bold
    rpr = font._rPr
    for tag in ("a:ea", "a:cs"):
        el = rpr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rpr, qn(tag))
        el.set("typeface", FONT)


def chart_title(ch, t, size=20):
    ch.has_title = True
    ch.chart_title.text_frame.text = t
    csfont(ch.chart_title.text_frame.paragraphs[0].runs[0].font, size, True)


# ====================================================================== 1 title
s = new_slide(dark=True)
pic(s, A / "siitec.png", 0.8, 0.75, None, 0.75)
text(s, 0.8, 1.6, 7.0, 0.5, "Manufacturing Lab 2 · ภาคเรียนที่ 2/2569", 24, color=LIME)
text(s, 0.8, 2.2, 7.0, 1.9, ["LAB6", "สอน AI คัดแยกขยะรีไซเคิล"], 54, bold=True, color=WHITE)
text(s, 0.8, 4.4, 6.8, 1.0, "dataset · train / test · epoch กับ loss · augmentation · AI ดูตรงไหน", 24, color=WHITE)
text(s, 0.8, 5.35, 7.6, 0.6, "ธีรวัฒน์ ทองลอย", 30, bold=True, color=WHITE)
text(s, 0.8, 5.95, 7.6, 0.9, ["วิศวกร คณะเทคโนโลยีนวัตกรรมบูรณาการ (SIITec)", "สถาบันเทคโนโลยีพระจอมเกล้าเจ้าคุณทหารลาดกระบัง"], 20, color=MUTED)
for i, (c, col) in enumerate((("bottle", BOTTLE), ("can", CAN), ("paper", PAPER))):
    y = 0.9 + i * 1.95
    pic(s, A / f"ds_{c}_0.jpg", 9.3, y, 1.7, 1.7, border=col)
    text(s, 11.15, y + 0.6, 1.8, 0.5, c, 28, bold=True, color=WHITE)
notes(s, "วันนี้เราจะสอนคอมพิวเตอร์ให้แยกขยะรีไซเคิล 3 อย่าง: ขวด กระป๋อง กระดาษ โดยไม่เขียนกฎเองเลยสักบรรทัด "
         "ก่อนลงมือ มาดูกันว่ามนุษย์เดินทางจากเครื่องคิดเลขมาถึงเครื่องที่เรียนรู้เองได้อย่างไร")

# ====================================================================== 2 section: history
s = new_slide(dark=True)
text(s, 0.8, 2.3, 7.5, 1.0, "ก่อนเริ่ม", 28, color=LIME)
text(s, 0.8, 2.9, 7.6, 1.8, "จากเครื่องคิดเลข ถึงเครื่องที่เรียนรู้เองได้", 48, bold=True, color=WHITE)
text(s, 0.8, 4.75, 7.5, 0.8, "380 ปี ของนักคณิตศาสตร์ นักวิทยาศาสตร์ และวิศวกร", 26, color=WHITE)
for i, k in enumerate(("pascal", "lovelace", "turing", "hinton")):
    pic(s, W / f"{k}.jpg", 8.9 + (i % 2) * 2.0, 1.4 + (i // 2) * 2.4, 1.85, 1.85)
notes(s, "เรื่องที่อยากให้เห็น: AI ไม่ได้เกิดขึ้นเมื่อวาน แต่ต่อยอดกันมาเป็นทอด ๆ "
         "แต่ละคนแก้คำถามหนึ่งข้อ แล้วส่งต่อคำถามข้อใหม่ให้คนถัดไป "
         "สี่คนในภาพ: Pascal (1642), Ada Lovelace (1843), Alan Turing (1936, 1950), Geoffrey Hinton (1986 ถึงวันนี้)")

# ====================================================================== 3 machines that compute
s = new_slide()
title(s, "เครื่องที่คิดเลขแทนคน", "คำถาม: งานคิดที่น่าเบื่อ ให้เครื่องทำแทนได้ไหม")
cards = [("1642", "Blaise Pascal", "อายุ 19 สร้างเครื่องบวกลบด้วยเฟือง ช่วยพ่อที่ต้องคิดภาษีทั้งวัน", "pascal"),
         ("1673", "Gottfried Leibniz", "เครื่องคูณหารได้ และต่อมา (1703) เสนอเลขฐานสอง ใช้แค่ 0 กับ 1", "leibniz"),
         ("1837", "Charles Babbage", "ออกแบบ Analytical Engine เครื่องที่ทำตามคำสั่งบนบัตรเจาะรู", "babbage"),
         ("1843", "Ada Lovelace", "เขียนโปรแกรมแรกที่ตีพิมพ์ ให้เครื่องของ Babbage", "lovelace")]
for i, (yr, who, what, img) in enumerate(cards):
    card(s, 0.6 + (i % 2) * 6.15, 1.85 + (i // 2) * 2.45, 5.95, 2.2, yr, who, what, img, step=i + 1)
notes(s, "Pascal ทำเครื่องบวกเลขให้พ่อที่ต้องคิดภาษีทั้งวัน Leibniz ทำเครื่องคูณได้ (1673) และราวยี่สิบปีต่อมาตีพิมพ์เรื่องเลขฐานสอง (1703) "
         "Babbage ออกแบบเครื่องที่เปลี่ยนงานได้ด้วยบัตรเจาะรู (ยืมความคิดจากเครื่องทอผ้า Jacquard) แต่สร้างไม่เสร็จ "
         "Ada Lovelace เขียนขั้นตอนคำนวณเลข Bernoulli ให้เครื่องนี้ในบันทึกปี 1843 ถือเป็นโปรแกรมแรกที่ตีพิมพ์ "
         "(Babbage เองก็เคยเขียนตัวอย่างไว้ก่อน แต่ไม่ได้ตีพิมพ์) "
         "Ada เขียนไว้ด้วยว่า เครื่องทำได้แค่สิ่งที่เราสั่งให้ทำ ไม่ได้คิดอะไรขึ้นมาเอง จำประโยคนี้ไว้ เราจะกลับมาท้ายคาบ")

# ====================================================================== 4 the real machines
s = new_slide()
title(s, "ของจริง: เฟืองที่คิดเลขได้")
pic(s, W / "pascaline.jpg", 0.6, 1.5, 6.0, None, step=1)
text(s, 0.6, 5.65, 6.0, 1.0, [[("Pascaline (1642)", {"bold": True, "color": DARK})], "หมุนวงล้อใส่ตัวเลข เฟืองทดเลขให้เอง"], 22, step=1, spacing=2)
pic(s, W / "engine.jpg", 7.0, 1.5, 5.75, None, step=2)
text(s, 7.0, 5.65, 5.75, 1.0, [[("Analytical Engine (บางส่วน)", {"bold": True, "color": DARK})], "Babbage สร้างได้แค่ส่วนเดียว ก่อนเสียชีวิตปี 1871"], 22, step=2, spacing=2)
notes(s, "ภาพซ้ายคือ Pascaline ของจริงที่พิพิธภัณฑ์ Musée des Arts et Métiers ปารีส "
         "ภาพขวาคือชิ้นส่วนทดลองของ Analytical Engine ที่ Science Museum ลอนดอน "
         "ชวนสังเกต: ทุกอย่างเป็นเฟือง ไม่มีไฟฟ้าเลย ความคิดเรื่อง ‘โปรแกรม’ มาก่อนไฟฟ้า")

# ====================================================================== 5 logic and electricity
s = new_slide()
title(s, "ตรรกะ กลายเป็นไฟฟ้า", "คำถาม: ความคิดแบบมีเหตุผล เขียนเป็นคณิตศาสตร์ได้ไหม")
cards = [("1854", "George Boole", "เขียนตรรกะเป็นพีชคณิต จริง = 1 เท็จ = 0 พร้อม AND OR NOT", "boole"),
         ("1936", "Alan Turing", "เครื่องจักรทัวริง: การคำนวณ คือกฎง่าย ๆ ที่ทำซ้ำไปเรื่อย ๆ", "turing"),
         ("1937", "Claude Shannon", "สวิตช์ไฟฟ้าทำตรรกะของ Boole ได้ ต่อมาวางทฤษฎีสารสนเทศ หน่วย bit", "shannon"),
         ("1945", "John von Neumann", "เก็บโปรแกรมไว้ในหน่วยความจำเดียวกับข้อมูล แบบคอมทุกเครื่องวันนี้", "neumann")]
for i, (yr, who, what, img) in enumerate(cards):
    card(s, 0.6 + (i % 2) * 6.15, 1.85 + (i // 2) * 2.45, 5.95, 2.2, yr, who, what, img, step=i + 1)
notes(s, "Boole ทำให้ ‘เหตุผล’ กลายเป็นการคำนวณ Turing เสนอว่าเครื่องง่าย ๆ ที่อ่านเขียนเทปทีละช่อง คำนวณได้ทุกอย่างที่คำนวณได้ "
         "(เป็นข้อเสนอที่เรียกว่า Church–Turing thesis ไม่ใช่ทฤษฎีบทที่พิสูจน์แล้ว) "
         "Shannon ทำวิทยานิพนธ์ปริญญาโท (1937) ว่าวงจรรีเลย์ทำพีชคณิตของ Boole ได้ เป็นต้นกำเนิดวงจรดิจิทัล "
         "ปี 1948 วางทฤษฎีสารสนเทศ ใช้หน่วย bit (คำนี้ John Tukey เป็นคนตั้ง) "
         "von Neumann วางสถาปัตยกรรมที่โปรแกรมกับข้อมูลอยู่ในหน่วยความจำเดียวกัน ตอนนี้เรามีคอมพิวเตอร์แล้ว คำถามถัดไปคือ มันคิดได้ไหม")

# ====================================================================== 5b logic becomes circuits
s = new_slide()
title(s, "Boole + Shannon: ตรรกะกลายเป็นวงจร", "จริง = 1 เท็จ = 0 แล้วคิดเหตุผลด้วยเลข")
head = ["A", "B", "A AND B", "A OR B"]
rows = [(0, 0, 0, 0), (0, 1, 0, 1), (1, 0, 0, 1), (1, 1, 1, 1)]
for j, hname in enumerate(head):
    box(s, 0.8 + j * 1.35, 1.9, 1.3, 0.6, fill=DARK, shape=MSO_SHAPE.RECTANGLE, step=1)
    text(s, 0.8 + j * 1.35, 1.9, 1.3, 0.6, hname, 22, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, step=1)
    for i, r in enumerate(rows):
        box(s, 0.8 + j * 1.35, 2.55 + i * 0.55, 1.3, 0.5, fill=TINT, shape=MSO_SHAPE.RECTANGLE, step=1)
        text(s, 0.8 + j * 1.35, 2.55 + i * 0.55, 1.3, 0.5, str(r[j]), 24, bold=(j > 1), color=GOLD if (j > 1 and r[j]) else INK,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, step=1)
text(s, 0.8, 4.85, 5.4, 0.9, ["A AND B = A·B   ·   A OR B = A + B − A·B", "Boole 1854: เหตุผล = พีชคณิตของ 0 กับ 1"], 20, color=MUTED, step=1, spacing=2)


def wire(x1, y1, x2, y2, step):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = INK
    c.line.width = Pt(2.5)
    anim(s, c, step)


def switch(x, y, label, step):
    box(s, x, y, 0.8, 0.55, fill=WHITE, line=INK, step=step)
    text(s, x, y, 0.8, 0.55, label, 24, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, step=step)


def lamp(x, y, step):
    bubble(s, x, y, 0.7, "ไฟ", fill=AMBER, color=INK, size=18, step=step)


# series: A then B
wire(7.2, 2.45, 8.3, 2.45, 2); switch(8.3, 2.18, "A", 2); wire(9.1, 2.45, 9.7, 2.45, 2); switch(9.7, 2.18, "B", 2)
wire(10.5, 2.45, 11.3, 2.45, 2); lamp(11.3, 2.1, 2)
text(s, 7.2, 3.0, 5.5, 0.5, [[("ต่ออนุกรม", {"bold": True, "color": DARK}), (": ไฟติดเมื่อ A และ B ปิดทั้งคู่ = AND", {})]], 20, step=2)
# parallel: A over B
wire(7.2, 4.55, 8.0, 4.55, 3); wire(8.0, 4.1, 8.0, 5.0, 3); wire(8.0, 4.1, 8.5, 4.1, 3); wire(8.0, 5.0, 8.5, 5.0, 3)
switch(8.5, 3.83, "A", 3); switch(8.5, 4.73, "B", 3)
wire(9.3, 4.1, 9.8, 4.1, 3); wire(9.3, 5.0, 9.8, 5.0, 3); wire(9.8, 4.1, 9.8, 5.0, 3); wire(9.8, 4.55, 11.3, 4.55, 3); lamp(11.3, 4.2, 3)
text(s, 7.2, 5.4, 5.5, 0.5, [[("ต่อขนาน", {"bold": True, "color": DARK}), (": ไฟติดเมื่อ A หรือ B ปิด = OR", {})]], 20, step=3)
text(s, 7.2, 1.75, 5.5, 0.4, "Shannon 1937: สวิตช์ทำตรรกะของ Boole ได้", 20, bold=True, color=GOLD, step=2)
eq(s, "binary", 0.8, 6.15, 2.4, step=4)
text(s, 7.0, 6.08, 5.75, 0.6, "Leibniz: เลขทุกตัวเขียนด้วย 0 กับ 1 ได้ = สวิตช์ปิด/เปิด", 20, color=INK, step=4)
notes(s, "ตารางซ้ายคือตารางความจริง ใส่ 1 = จริง 0 = เท็จ AND เป็นการคูณ OR เป็นการบวกที่ไม่ให้เกิน 1 "
         "Shannon สังเกตว่าวงจรสวิตช์ทำแบบเดียวกัน: ต่ออนุกรม ไฟติดเมื่อปิดทั้งสองตัว (AND) ต่อขนาน ไฟติดเมื่อตัวไหนปิดก็ได้ (OR) "
         "รวมกับเลขฐานสองของ Leibniz ทุกอย่างในคอมพิวเตอร์ก็กลายเป็นสวิตช์เปิดปิดนับพันล้านตัว "
         "ชวนถาม: 13 ฐานสองคืออะไร แล้วเฉลยบรรทัดล่าง")

# ====================================================================== 5c turing machine
s = new_slide()
title(s, "เครื่องจักรทัวริง (1936)", "เทปยาว · หัวอ่านทีละช่อง · ทำตามตารางกฎ แล้วเลื่อนไปช่องถัดไป")
tape = ["", "1", "0", "1", "1", "", "", ""]
flip = {"1": "0", "0": "1"}
cx = lambda i: 1.3 + i * 1.3
for i, v in enumerate(tape):
    box(s, cx(i), 2.95, 1.2, 1.2, fill=WHITE, line=INK, shape=MSO_SHAPE.RECTANGLE)
    text(s, cx(i), 2.95, 1.2, 1.2, v, 44, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.5, 3.25, 0.7, 0.6, "…", 36, color=MUTED, align=PP_ALIGN.CENTER)
text(s, 11.75, 3.25, 0.8, 0.6, "…", 36, color=MUTED, align=PP_ALIGN.CENTER)
heads = []
for i in range(1, 6):
    h = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(cx(i) + 0.3), Inches(2.0), Inches(0.6), Inches(0.8))
    h.fill.solid(); h.fill.fore_color.rgb = GREEN; h.line.fill.background(); h.shadow.inherit = False
    heads.append(h)
for i, h in enumerate(heads):          # head i+1 is shown from click i (the first from the start) until click i+1
    anim(s, h, i if i else None, out=i + 1 if i < 4 else None)
for k in range(1, 5):
    box(s, cx(k) + 0.04, 2.99, 1.12, 1.12, fill=RGBColor(0xFD, 0xE8, 0xD7), shape=MSO_SHAPE.RECTANGLE, step=k)
    text(s, cx(k), 2.95, 1.2, 1.2, flip[tape[k]], 44, bold=True, color=GOLD, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, step=k)
text(s, cx(5) - 0.4, 4.25, 2.0, 0.5, "ว่าง → หยุด", 24, bold=True, color=RED, align=PP_ALIGN.CENTER, step=5)
box(s, 1.3, 4.95, 6.3, 1.75, fill=TINT)
text(s, 1.55, 5.0, 5.9, 1.7, [[("ตารางกฎ", {"bold": True, "color": DARK})], "อ่าน 0 → เขียน 1 แล้วเลื่อนขวา", "อ่าน 1 → เขียน 0 แล้วเลื่อนขวา",
                             "อ่านช่องว่าง → หยุด"], 20, spacing=1)
box(s, 7.9, 4.95, 4.85, 1.75, fill=DARK, step=5)
text(s, 8.15, 5.0, 4.4, 1.7, [[("กฎไม่กี่ข้อ ทำซ้ำเร็ว ๆ", {"bold": True, "color": AMBER})],
                             "Turing พิสูจน์ว่าเครื่องง่าย ๆ แบบนี้ คำนวณได้ทุกอย่างที่คอมพิวเตอร์ทำได้"], 21, color=WHITE, step=5, spacing=4)
notes(s, "เครื่องนี้ไม่ได้สร้างจริง เป็นเครื่องในกระดาษที่ Turing คิดเพื่อตอบว่า ‘การคำนวณ’ คืออะไร "
         "ตัวอย่างนี้กลับบิต: กดคลิกทีละครั้ง หัวอ่านเขียนเลขใหม่แล้วเลื่อน จนเจอช่องว่างก็หยุด "
         "เปลี่ยนตารางกฎ ก็ได้โปรแกรมใหม่ เครื่องที่อ่านตารางกฎจากเทปเองได้ (universal machine) คือความคิดของคอมพิวเตอร์ที่เก็บโปรแกรมไว้ในหน่วยความจำ "
         "ซึ่ง von Neumann เอาไปสร้างจริง")

# ====================================================================== 6 can machines think
s = new_slide(dark=True)
text(s, 0.8, 0.9, 9.0, 0.6, "1950 · Alan Turing", 28, color=LIME)
text(s, 0.8, 1.6, 9.0, 1.2, "“Can machines think?”", 60, bold=True, color=WHITE)
text(s, 0.8, 2.9, 9.0, 0.6, "เครื่องจักรคิดได้ไหม", 30, color=WHITE)
pic(s, W / "turing.jpg", 10.6, 0.8, 1.9, 1.9)
box(s, 0.8, 4.0, 5.6, 2.6, fill=RGBColor(0x1C, 0x4A, 0x3C), step=1)
text(s, 1.1, 4.2, 5.1, 0.6, "ทาง 1: เขียนกฎให้ครบ", 28, bold=True, color=AMBER, step=1)
text(s, 1.1, 4.85, 5.1, 1.7, "คนคิดกฎทุกข้อแล้วสั่งเครื่อง แบบที่ Ada บอก: เครื่องทำได้แค่สิ่งที่เราสั่ง", 22, color=WHITE, step=1)
box(s, 6.9, 4.0, 5.6, 2.6, fill=RGBColor(0x1C, 0x4A, 0x3C), step=2)
text(s, 7.2, 4.2, 5.1, 0.6, "ทาง 2: ให้เครื่องเรียนเอง", 28, bold=True, color=LIME, step=2)
text(s, 7.2, 4.85, 5.1, 1.7, "Turing เสนอว่า สร้างเครื่องแบบ ‘เด็ก’ แล้วสอนมันด้วยตัวอย่าง ดีกว่าเขียนสมองผู้ใหญ่ทั้งก้อน", 22, color=WHITE, step=2)
notes(s, "บทความ Computing Machinery and Intelligence (1950) เปิดด้วยคำถามนี้ และเสนอเกมเลียนแบบ (Turing test) "
         "ส่วนท้ายบทความ Turing เขียนเรื่อง Learning Machines: แทนที่จะเขียนโปรแกรมเลียนสมองผู้ใหญ่ ให้สร้างสมองเด็กแล้วสอนเอา "
         "ปี 1956 John McCarthy ตั้งชื่อสาขานี้ว่า Artificial Intelligence ที่การประชุม Dartmouth "
         "ช่วงแรกคนเดินทาง 1 (เขียนกฎ) เป็นหลัก วันนี้เราเดินทาง 2")

# ====================================================================== 7 artificial neuron
s = new_slide()
title(s, "เซลล์ประสาทเทียม", "1943 McCulloch & Pitts วาดเซลล์ประสาทเป็นคณิตศาสตร์ · 1958 Rosenblatt ทำให้มันเรียนได้ (perceptron)")
for i in range(3):
    y = 2.3 + i * 1.3
    bubble(s, 0.9, y, 0.9, "x" + "₁₂₃"[i], fill=BOTTLE, size=24, step=1)
    arrow(s, 1.8, y + 0.45, 4.6, 3.75, step=1)
    text(s, 1.95, y + (-0.05 if i < 2 else 0.75), 1.3, 0.5, "× w" + "₁₂₃"[i], 24, bold=True, color=GOLD, step=1)
bubble(s, 4.6, 3.05, 1.4, "Σ", fill=DARK, size=40, step=2)
text(s, 4.6, 4.5, 1.4, 0.5, "รวม", 22, bold=True, color=DARK, align=PP_ALIGN.CENTER, step=2)
arrow(s, 6.0, 3.75, 6.9, 3.75, step=2)
eq(s, "neuron", 4.4, 5.0, 2.3, step=2)
box(s, 6.9, 3.0, 2.5, 1.5, fill=GREEN, step=2)
text(s, 6.9, 3.0, 2.5, 1.5, [[("เกินเกณฑ์?", {"size": 22})], [("→ ตอบ", {"size": 28, "bold": True})]], 24, color=WHITE,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, step=2)
text(s, 0.6, 6.25, 8.8, 0.5, "x = สิ่งที่เห็น (เช่น ความสว่างของจุดในภาพ) · w = น้ำหนัก ว่าแต่ละอย่างสำคัญแค่ไหน", 20, color=MUTED, step=1)
box(s, 9.8, 1.75, 2.95, 4.9, fill=TINT, step=3)
pic(s, W / "rosenblatt.jpg", 9.95, 1.9, 1.15, 1.15, step=3)
text(s, 11.15, 1.95, 1.55, 1.1, ["Frank", "Rosenblatt"], 20, bold=True, color=DARK, step=3)
text(s, 10.0, 3.2, 2.6, 0.6, "ตอบผิด?", 28, bold=True, color=RED, step=3)
eq(s, "rule", 10.0, 3.85, 1.95, step=3)
text(s, 10.0, 4.4, 2.6, 2.2, ["t = คำตอบที่ถูก · η = ก้าวเล็ก ๆ", "ทำซ้ำกับตัวอย่างนับร้อย", "w ที่ได้ คือสิ่งที่เครื่อง ‘เรียนรู้’"],
     19, color=INK, step=3, spacing=6)
notes(s, "McCulloch (นักประสาทวิทยา) กับ Pitts (นักตรรกะวัย 20) เสนอว่าเซลล์ประสาทคือ รวมสัญญาณขาเข้า ถ้าเกินเกณฑ์ก็ส่งต่อ "
         "Rosenblatt สร้าง Mark I Perceptron ที่มีกล้อง 20x20 จุด ต่อสายกับตัวต้านทานปรับค่าได้ด้วยมอเตอร์ "
         "มันเรียนแยกรูปร่างง่าย ๆ ได้เองจากตัวอย่าง ด้วยกฎ: ตอบผิดเมื่อไรก็ขยับ w เข้าหาคำตอบที่ถูก "
         "วันนี้โมเดลของเรามี w ประมาณ 1.5 ล้านตัว แต่หลักการเดียวกัน")

# ====================================================================== 8 winter and backprop
s = new_slide()
title(s, "ฤดูหนาว แล้วก็ทางออก", "คำถาม: ถ้าเซลล์ชั้นเดียวไม่พอ จะสอนหลายชั้นอย่างไร")
cols = [("1969", "Minsky & Papert", "พิสูจน์ว่า perceptron ชั้นเดียวแก้ XOR (จริงเมื่อสองอย่างต่างกัน) ไม่ได้ งานโครงข่ายประสาทซบเซาไปเกือบ 15 ปี", ("minsky", "papert")),
        ("1986", "Rumelhart, Hinton, Williams", "backpropagation: ส่งความผิดย้อนกลับไปทีละชั้น เพื่อปรับ w ได้ทุกชั้น", ("rumelhart", "hinton")),
        ("1989", "Yann LeCun", "convolutional network (ส่องหาลวดลายเล็ก ๆ ทั่วภาพ) อ่านรหัสไปรษณีย์ลายมือได้", ("lecun",))]
for i, (yr, who, what, imgs) in enumerate(cols):
    x = 0.6 + i * 4.1
    box(s, x, 1.75, 3.9, 4.95, fill=TINT, step=i + 1)
    n = len(imgs)
    for j, k in enumerate(imgs):
        pic(s, W / f"{k}.jpg", x + (3.9 - n * 1.45 - (n - 1) * 0.1) / 2 + j * 1.55, 1.95, 1.45, 1.45, step=i + 1)
    text(s, x + 0.2, 3.5, 3.5, 0.45, yr, 22, bold=True, color=GOLD, step=i + 1)
    text(s, x + 0.2, 3.9, 3.5, 0.55, who, 24, bold=True, color=DARK, step=i + 1)
    text(s, x + 0.2, 4.45, 3.5, 2.2, what, 20, step=i + 1)
notes(s, "หนังสือ Perceptrons (1969) ชี้ว่าชั้นเดียวแยก XOR ไม่ได้ คนเลยเลิกสนใจโครงข่ายประสาทไปนาน "
         "(ส่วน ‘AI winter’ ของทั้งวงการราวปี 1974 มาจากรายงาน Lighthill และการตัดทุนของ DARPA) "
         "ทางออกคือหลายชั้น แต่ต้องรู้ว่า w ในชั้นลึก ๆ ควรขยับไปทางไหน backpropagation ใช้กฎลูกโซ่ของแคลคูลัสตอบคำถามนั้น "
         "LeCun เอาความคิดว่า ‘ภาพมีลวดลายเล็ก ๆ ซ้ำกันทั้งภาพ’ มาทำ convolution ต่อมาธนาคารในอเมริกาใช้อ่านเช็ค "
         "ทุกวันนี้โมเดลภาพเกือบทั้งหมดยังใช้แนวนี้ รวมถึง MobileNetV3 ที่เราจะใช้วันนี้")

# ====================================================================== 8b xor and backprop
s = new_slide()
title(s, "ทำไมต้องหลายชั้น: XOR กับ backpropagation")
box(s, 0.9, 1.85, 3.7, 3.7, fill=WHITE, step=1)
pts = [(0, 0, 0), (1, 1, 0), (0, 1, 1), (1, 0, 1)]
for a, b, v in pts:
    bubble(s, 1.25 + a * 2.4, 4.6 - b * 2.4, 0.65, str(v), fill=GREEN if v else MUTED, size=22, step=1)
text(s, 0.9, 5.55, 3.7, 0.4, "x₁ →", 18, color=MUTED, align=PP_ALIGN.RIGHT, step=1)
text(s, 0.35, 1.9, 0.55, 0.4, "x₂ ↑", 18, color=MUTED, step=1)
text(s, 0.6, 5.95, 5.0, 0.45, "XOR: ตอบ 1 เมื่อ x₁ กับ x₂ ไม่เหมือนกัน", 20, step=1)
c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(0.9), Inches(4.0), Inches(3.4), Inches(5.55))
c.line.color.rgb = RED; c.line.width = Pt(3); c.line.dash_style = 4
anim(s, c, 2)
text(s, 0.6, 6.35, 5.3, 0.45, "เส้นตรงเส้นเดียว แยกส้มออกจากเทาไม่ได้", 20, bold=True, color=RED, step=2)
L = {"x₁": (6.2, 2.0), "x₂": (6.2, 3.9), "h₁": (8.6, 2.0), "h₂": (8.6, 3.9), "y": (11.0, 2.95)}
for k, (x, y) in L.items():
    bubble(s, x, y, 0.85, k, fill=BOTTLE if k[0] == "x" else (DARK if k[0] == "h" else GREEN), size=24, step=3)
d = 0.425
for a in ("x₁", "x₂"):
    for b in ("h₁", "h₂"):
        (x1, y1), (x2, y2) = L[a], L[b]
        arrow(s, x1 + 0.85, y1 + d, x2, y2 + d, step=3)
for a in ("h₁", "h₂"):
    (x1, y1), (x2, y2) = L[a], L["y"]
    arrow(s, x1 + 0.85, y1 + d, x2, y2 + d, step=3)
for a, b in (("y", "h₁"), ("y", "h₂"), ("h₁", "x₁"), ("h₂", "x₂"), ("h₁", "x₂"), ("h₂", "x₁")):
    (x1, y1), (x2, y2) = L[a], L[b]
    arrow(s, x1, y1 + d + 0.22, x2 + 0.85, y2 + d + 0.22, color=RED, step=4, width=2)
text(s, 6.0, 1.45, 6.0, 0.45, "ซ่อนชั้นกลางไว้ แล้ว XOR ก็ทำได้", 20, bold=True, color=DARK, step=3)
eq(s, "chain", 6.3, 5.05, 2.5, step=4)
text(s, 9.0, 5.15, 3.75, 1.4, [[("ความผิด L ไหลย้อนกลับ", {"bold": True, "color": RED})], "กฎลูกโซ่บอกว่า w ทุกชั้นควรขยับไปทางไหน"],
     20, step=4, spacing=2)
notes(s, "จุดสีส้มคือคำตอบ 1 สีเทาคือ 0 ลองหาเส้นตรงเส้นเดียวที่แยกสองสี จะหาไม่ได้ นี่คือที่ Minsky กับ Papert ชี้ "
         "ถ้ามีชั้นกลาง (hidden) ชั้นแรกตัดสองเส้น ชั้นถัดไปรวมผล ก็แยกได้ "
         "ปัญหาคือสอนชั้นกลางอย่างไร คำตอบคือ backpropagation: คำนวณ loss ที่ปลาย แล้วใช้กฎลูกโซ่ของแคลคูลัส "
         "ส่งอนุพันธ์ย้อนกลับทีละชั้น (ลูกศรแดง) ได้ว่า w แต่ละตัวทำให้ loss เพิ่มหรือลด PyTorch ทำส่วนนี้ให้อัตโนมัติ")

# ====================================================================== 8c convolution
s = new_slide()
title(s, "Convolution: ตัวกรองเล็ก ๆ ส่องไปทั่วภาพ", "LeCun 1989 · ตัวกรอง 3×3 วางทับภาพ คูณทีละช่องแล้วรวม จากนั้นเลื่อนไปทีละช่อง")
img = [[0, 0, 0, 9, 9, 9] for _ in range(6)]
ker = [[-1, 0, 1] for _ in range(3)]
out = [[sum(ker[m][n] * img[i + m][j + n] for m in range(3) for n in range(3)) for j in range(4)] for i in range(4)]
CS = 0.5
text(s, 0.6, 1.75, 3.0, 0.4, "ภาพ x (ความสว่าง)", 18, bold=True, color=DARK)
for i in range(6):
    for j in range(6):
        v = img[i][j]
        box(s, 0.6 + j * CS, 2.2 + i * CS, CS, CS, fill=RGBColor(0x3A, 0x3F, 0x46) if v == 0 else RGBColor(0xE9, 0xEB, 0xEE),
            line=LINE, shape=MSO_SHAPE.RECTANGLE)
        text(s, 0.6 + j * CS, 2.2 + i * CS, CS, CS, str(v), 18, color=WHITE if v == 0 else INK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 3.65, 3.3, 0.6, 0.7, "×", 36, bold=True, color=MUTED, align=PP_ALIGN.CENTER)
text(s, 4.3, 2.5, 2.0, 0.4, "ตัวกรอง k", 18, bold=True, color=DARK)
for m in range(3):
    for n in range(3):
        box(s, 4.3 + n * CS, 2.95 + m * CS, CS, CS, fill=RGBColor(0xFD, 0xE8, 0xD7), line=GREEN, shape=MSO_SHAPE.RECTANGLE)
        text(s, 4.3 + n * CS, 2.95 + m * CS, CS, CS, str(ker[m][n]), 18, bold=True, color=GOLD, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 5.95, 3.3, 0.6, 0.7, "=", 36, bold=True, color=MUTED, align=PP_ALIGN.CENTER)
text(s, 6.6, 2.25, 2.4, 0.4, "ผลลัพธ์ o", 18, bold=True, color=DARK)
order = [(0, 0), (0, 1), (0, 2)]
for i in range(4):
    for j in range(4):
        box(s, 6.6 + j * CS, 2.7 + i * CS, CS, CS, fill=TINT, shape=MSO_SHAPE.RECTANGLE)
        st = order.index((i, j)) + 1 if (i, j) in order else 4
        text(s, 6.6 + j * CS, 2.7 + i * CS, CS, CS, str(out[i][j]), 17, bold=True, color=GOLD if out[i][j] else MUTED,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, step=st)
for k, (i, j) in enumerate(order):
    for x, y, sz in ((0.6 + j * CS, 2.2 + i * CS, 3 * CS), (6.6 + j * CS, 2.7 + i * CS, CS)):
        w = box(s, x, y, sz, sz, fill=None, line=GREEN, shape=MSO_SHAPE.RECTANGLE)
        w.line.width = Pt(4.5)
        anim(s, w, k + 1, out=k + 2)
eq(s, "conv", 9.35, 1.8, 1.75, step=1)
text(s, 9.35, 2.85, 3.4, 0.75, "ช่องแรก: (0·−1 + 0·0 + 0·1) × 3 แถว = 0", 19, step=1)
text(s, 9.35, 3.6, 3.4, 0.75, "เลื่อนหนึ่งช่อง: (0·−1 + 0·0 + 9·1) × 3 = 27", 19, step=2)
text(s, 9.35, 4.35, 3.4, 0.75, "ครบทุกช่อง: 27 อยู่ตรงรอยต่อมืดกับสว่าง", 19, bold=True, color=GOLD, step=4)
box(s, 0.6, 5.55, 12.15, 1.15, fill=DARK, step=5)
text(s, 0.9, 5.55, 11.6, 1.15, [[("ตัวกรองนี้ ‘เจอขอบแนวตั้ง’", {"bold": True, "color": AMBER}),
                                ("   ·   ค่าใน k ก็คือ w ที่ AI เรียนเอง   ·   MobileNetV3 มีตัวกรองแบบนี้นับพันตัว", {})]],
     22, color=WHITE, anchor=MSO_ANCHOR.MIDDLE, step=5)
notes(s, "ภาพซ้ายคือภาพขนาด 6x6 ช่อง ครึ่งซ้ายมืด (0) ครึ่งขวาสว่าง (9) "
         "ตัวกรองวางทับ 3x3 ช่อง คูณเลขที่ตรงกันแล้วบวกทั้งหมด ได้ตัวเลขหนึ่งตัว จากนั้นเลื่อนไปทีละช่อง (คลิกดูทีละตำแหน่ง) "
         "ตรงที่ภาพเรียบ ผลเป็น 0 ตรงรอยต่อมืดกับสว่าง ผลเป็น 27 แปลว่าตัวกรองนี้ ‘หาขอบแนวตั้ง’ "
         "ในโครงข่ายจริง เราไม่ได้ตั้งค่าตัวกรองเอง ค่าใน k คือ w ที่ backpropagation ปรับให้ "
         "LeCun ใช้ความคิดนี้อ่านรหัสไปรษณีย์ เพราะลวดลายเดียวกันอยู่ตรงไหนของภาพก็หาเจอด้วยตัวกรองเดียวกัน")

# ====================================================================== 9 2012
s = new_slide()
title(s, "2012: วันที่ทุกอย่างเปลี่ยน", "การแข่งขัน ImageNet: ให้คอมดูภาพแล้วบอกว่าเป็นอะไร จาก 1,000 ประเภท")
box(s, 0.6, 1.75, 3.9, 4.95, fill=TINT, step=1)
pic(s, W / "feifei.jpg", 0.8, 1.95, 1.35, 1.35, step=1)
text(s, 2.3, 2.0, 2.1, 1.3, [[("2009", {"color": GOLD})], "Fei-Fei Li"], 24, bold=True, color=DARK, step=1)
text(s, 0.8, 3.4, 3.5, 1.1, "14 ล้านภาพ", 50, bold=True, color=GREEN, step=1)
text(s, 0.8, 4.5, 3.5, 2.1, "มีคนติดคำตอบไว้ทุกภาพ (ImageNet วันนี้) · ใช้แข่ง 1.2 ล้านภาพ", 20, step=1)
cd = CategoryChartData()
cd.categories = ["2011 วิธีเดิม", "2012 AlexNet"]
cd.add_series("ทายผิด %", (25.8, 15.3))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(4.9), Inches(1.75), Inches(4.4), Inches(4.35), cd)
anim(s, gf, 2)
ch = gf.chart
ch.has_legend = False
chart_title(ch, "ทายผิด % (ยิ่งน้อยยิ่งดี)")
pl = ch.plots[0]
pl.gap_width = 60
pl.has_data_labels = True
pl.data_labels.number_format = '0.0"%"'
pl.data_labels.number_format_is_linked = False
csfont(pl.data_labels.font, 24, True)
for i, col in enumerate((MUTED, GREEN)):
    pt = pl.series[0].points[i]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = col
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
ch.value_axis.maximum_scale = 30
csfont(ch.category_axis.tick_labels.font, 20)
text(s, 4.9, 6.15, 4.4, 0.55, "ทายผิด = คำตอบจริงไม่อยู่ใน 5 อันดับแรกที่ AI ทาย", 17, color=MUTED, align=PP_ALIGN.CENTER, step=2)
box(s, 9.7, 1.75, 3.05, 4.95, fill=TINT, step=3)
text(s, 9.9, 1.9, 2.7, 0.5, "AlexNet", 26, bold=True, color=DARK, step=3)
text(s, 9.9, 2.5, 2.7, 4.1, ["Krizhevsky, Sutskever, Hinton", "โครงข่าย 8 ชั้น เทรนบนการ์ดจอเล่นเกม 2 ใบ", "หลังจากนี้ทุกทีมหันมาใช้ deep learning"],
     20, step=3, spacing=10)
notes(s, "Fei-Fei Li เชื่อว่าปัญหาไม่ใช่อัลกอริทึมอย่างเดียว แต่คือข้อมูลน้อยเกินไป จึงใช้คนทั่วโลกช่วยติดคำตอบภาพ "
         "ตอนเปิดตัวปี 2009 มีราว 3 ล้านภาพ วันนี้ราว 14 ล้านภาพ การแข่งขันใช้ภาพเทรน 1.2 ล้านภาพ 1,000 ประเภท "
         "ปี 2012 ทีม AlexNet ทายผิด 15.3% ขณะที่อันดับสองผิด 26.2% ห่างกันมากจนวงการเปลี่ยนทิศ "
         "แท่งซ้ายคือผู้ชนะปี 2011 ประมาณ 25.8% "
         "ทายผิดแบบ top-5: AI ตอบได้ 5 คำ ถ้าคำตอบจริงไม่อยู่ในนั้นถือว่าผิด")

# ====================================================================== 10 three ingredients
s = new_slide()
title(s, "สามอย่างที่ทำให้ deep learning เกิด", "และวันนี้เรามีครบทั้งสามอย่าง ฟรี บน Google Colab")
items = [("ข้อมูล", "ImageNet 14 ล้านภาพ", "dataset ขยะ 180 ภาพ", BOTTLE),
         ("พลังคำนวณ", "การ์ดจอ (GPU)", "GPU T4 ของ Colab", CAN),
         ("วิธีเรียน", "backpropagation", "PyTorch ทำให้อัตโนมัติ", PAPER)]
for i, (k, then, now, col) in enumerate(items):
    x = 0.6 + i * 4.15
    bubble(s, x + 1.35, 1.9, 1.2, str(i + 1), fill=col, size=36, step=i + 1)
    text(s, x, 3.2, 3.9, 0.6, k, 32, bold=True, color=DARK, align=PP_ALIGN.CENTER, step=i + 1)
    text(s, x, 3.85, 3.9, 0.5, "ตอนนั้น: " + then, 21, color=MUTED, align=PP_ALIGN.CENTER, step=i + 1)
    box(s, x + 0.2, 4.6, 3.5, 1.3, fill=TINT, step=4)
    text(s, x + 0.2, 4.6, 3.5, 1.3, [[("วันนี้ในแลป", {"size": 20, "color": MUTED})], [(now, {"bold": True})]], 24,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, step=4)
notes(s, "ความคิดเรื่องโครงข่ายประสาทมีมาตั้งแต่ 1958 แต่ใช้งานจริงไม่ได้จนมีข้อมูลมากพอ เครื่องเร็วพอ และวิธีเทรนที่ดีพอ "
         "ทั้งสามอย่างมาพร้อมกันราวปี 2012 วันนี้นักศึกษามีทั้งสามอย่างในเบราว์เซอร์")

# ====================================================================== 11 up to today
s = new_slide()
title(s, "จากวันนั้น ถึงวันนี้")
rows = [("2015", "ResNet · Kaiming He", "ลึก 152 ชั้น ทายผิด (top-5) 3.6% ต่ำกว่าคนที่ลองทำข้อสอบเดียวกัน", ()),
        ("2017", "Transformer · Google", "ต้นแบบของ ChatGPT (2022) และโมเดลภาษาทุกวันนี้", ()),
        ("2018", "Turing Award", "รางวัลสูงสุดของคอมพิวเตอร์: Hinton, LeCun, Bengio", ("hinton", "lecun", "bengio")),
        ("2019", "MobileNetV3 · Google", "เล็กพอรันบนมือถือ ← ตัวที่เราใช้วันนี้", ()),
        ("2024", "Nobel ฟิสิกส์", "John Hopfield และ Geoffrey Hinton", ("hopfield", "hinton"))]
for i, (yr, who, what, faces) in enumerate(rows):
    y = 1.4 + i * 1.1
    bubble(s, 0.7, y, 0.9, yr, fill=GREEN if i == 3 else DARK, size=19, step=i + 1)
    text(s, 1.85, y + 0.17, 3.9, 0.6, who, 26, bold=True, color=DARK, step=i + 1)
    text(s, 5.8, y + 0.2, 6.95 - len(faces) * 0.95, 0.9, what, 21, bold=(i == 3), color=INK, step=i + 1)
    for j, k in enumerate(faces):
        pic(s, W / f"{k}.jpg", 12.75 - (len(faces) - j) * 0.95, y - 0.02, 0.9, 0.9, step=i + 1)
notes(s, "ResNet แก้ปัญหาว่ายิ่งลึกยิ่งเทรนยาก ด้วยทางลัดข้ามชั้น ทายผิด top-5 3.6% ขณะที่คนที่ลองทำราว 5% "
         "Transformer มาจากบทความ Attention Is All You Need "
         "MobileNetV3 ออกแบบให้เล็กและเร็ว เหมาะกับงานในโรงงานที่ต้องรันบนเครื่องเล็ก ๆ ข้างสายพาน "
         "ปี 2024 รางวัลโนเบลฟิสิกส์ให้ Hopfield และ Hinton สำหรับงานพื้นฐานของโครงข่ายประสาทเทียม "
         "จาก Pascal ถึง Hinton คือ 380 ปี วันนี้เราจะใช้ของทั้งหมดนี้ใน 3 ชั่วโมง")

# ====================================================================== 12 section: the lab
s = new_slide(dark=True)
text(s, 0.8, 2.3, 11.5, 1.0, "LAB6", 28, color=LIME)
text(s, 0.8, 2.9, 11.5, 1.2, "สอน AI คัดแยกขยะรีไซเคิล", 48, bold=True, color=WHITE)
text(s, 0.8, 4.1, 11.5, 0.8, "ทางที่ 2 ของ Turing: ไม่เขียนกฎ แต่ให้ตัวอย่าง", 26, color=WHITE)

# ====================================================================== 13 the job
s = new_slide()
title(s, "งานของ AI วันนี้", "ดูภาพหนึ่งภาพ แล้วตอบว่าเป็นของรีไซเคิลคลาส (ประเภทคำตอบ) ไหน")
pic(s, A / "cam_31s_in.jpg", 0.8, 2.1, 3.3, 3.3)
arrow(s, 4.3, 3.75, 5.3, 3.75, step=1)
box(s, 5.4, 2.85, 2.6, 1.8, fill=DARK, step=1)
text(s, 5.4, 2.85, 2.6, 1.8, [[("AI", {"size": 36, "bold": True})], [("MobileNetV3", {"size": 20})]], 24, color=WHITE,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, step=1)
arrow(s, 8.2, 3.75, 9.2, 3.75, step=2)
for i, (nm, p, col) in enumerate((("bottle", 0.94, BOTTLE), ("can", 0.05, CAN), ("paper", 0.01, PAPER))):
    y = 2.35 + i * 0.95
    text(s, 9.35, y, 1.3, 0.5, nm, 24, bold=True, color=col, step=2)
    box(s, 10.7, y + 0.15, 1.6 * p + 0.03, 0.3, fill=col, shape=MSO_SHAPE.RECTANGLE, step=2)
    text(s, 12.35, y, 0.8, 0.5, f"{p:.2f}", 20, color=MUTED, step=2)
text(s, 9.35, 5.2, 3.8, 1.0, "AI ให้คะแนนความมั่นใจทุกคลาส รวมกันได้ 1 แล้วเลือกคลาสที่สูงสุด", 20, color=MUTED, step=2)
notes(s, "ตัวเลขทางขวาเป็นตัวอย่าง: โมเดลให้คะแนนทุกคลาส รวมกันได้ 1 แล้วเราเลือกคลาสที่คะแนนสูงสุดเป็นคำตอบ "
         "ในโค้ดของแลป ฟังก์ชัน my_decide เป็นคนตัดสินจากคะแนนนี้ ซึ่งนักศึกษาจะได้แก้เองในตอนที่ 5")

# ====================================================================== 14 rules vs examples
s = new_slide()
title(s, "เขียนกฎเอง หรือ ให้ตัวอย่าง")
box(s, 0.6, 1.5, 5.9, 5.0, fill=TINT, step=1)
text(s, 0.85, 1.65, 5.4, 0.6, "ทาง 1: เขียนกฎ", 28, bold=True, color=DARK, step=1)
code = s.shapes.add_textbox(Inches(0.85), Inches(2.35), Inches(5.4), Inches(1.7))
anim(s, code, 1)
tf = code.text_frame
tf.word_wrap = True
for i, ln in enumerate(["if is_silver and is_cylinder:", "    return 'can'", "if is_clear and has_cap:", "    return 'bottle'"]):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    r = p.add_run()
    r.text = ln
    r.font.name, r.font.size, r.font.color.rgb = "Courier New", Pt(18), INK
text(s, 0.85, 4.2, 5.4, 2.2, ["กระป๋องสีแดงล่ะ? ขวดขุ่นล่ะ? ถูกบีบจนแบนล่ะ?", "แสงเปลี่ยน มุมเปลี่ยน กฎก็พัง"], 22, color=RED, step=2, spacing=6)
box(s, 6.85, 1.5, 5.9, 5.0, fill=TINT, step=3)
text(s, 7.1, 1.65, 5.4, 0.6, "ทาง 2: ให้ตัวอย่าง", 28, bold=True, color=DARK, step=3)
for i, (c, col) in enumerate((("bottle", BOTTLE), ("can", CAN), ("paper", PAPER))):
    for j in range(3):
        pic(s, A / f"ds_{c}_{j}.jpg", 7.1 + j * 0.95, 2.35 + i * 0.95, 0.85, 0.85, step=3)
    text(s, 10.0, 2.5 + i * 0.95, 1.4, 0.5, c, 22, bold=True, color=col, step=3)
text(s, 7.1, 5.3, 5.4, 1.1, "ภาพ + คำตอบ 180 ภาพ (ใช้เรียน 144) แล้วให้คอมปรับ w เอง จนตอบตรงกับคำตอบ", 22, step=4)
notes(s, "ให้นักศึกษาลองคิดกฎแยกกระป๋องกับขวดสักหนึ่งนาที แล้วถามว่ากฎนี้ใช้กับกระป๋องบี้แบนได้ไหม "
         "ข้อดีของทาง 2 คือเราไม่ต้องรู้ว่ากฎคืออะไร แค่ต้องมีตัวอย่างดี ๆ มากพอ ข้อเสียคือเราไม่รู้ว่ามันเรียนอะไรไป "
         "(ท้ายคาบจะได้ใช้ Grad-CAM แอบดู) อีก 36 ภาพเก็บไว้สอบ (หน้า train / test)")

# ====================================================================== 15 dataset
s = new_slide()
title(s, "Dataset: ภาพ + คำตอบ", "คำตอบคือชื่อโฟลเดอร์ ภาพอยู่ในโฟลเดอร์ของคำตอบ")
text(s, 0.7, 1.85, 3.5, 0.5, "dataset/", 26, bold=True, color=DARK)
for i, (c, col) in enumerate((("bottle", BOTTLE), ("can", CAN), ("paper", PAPER))):
    y = 2.5 + i * 1.45
    text(s, 1.1, y + 0.35, 2.9, 0.6, [[(f"{c}/", {"bold": True, "color": col}), ("   60 ภาพ", {"color": MUTED})]], 24, step=i + 1)
    for j in range(3):
        pic(s, A / f"ds_{c}_{j}.jpg", 4.3 + j * 1.4, y, 1.25, 1.25, step=i + 1)
box(s, 8.9, 2.5, 3.85, 4.0, fill=TINT, step=4)
text(s, 9.1, 2.65, 3.5, 3.8, [[("dataset ที่ดี:", {"bold": True, "color": DARK})], "ภาพหลายแบบ หลายมุม หลายแสง", "จำนวนแต่ละคลาสใกล้กัน", "คำตอบถูกทุกภาพ"], 22, step=4, spacing=8)
notes(s, "ภาพชุดนี้ตัดมาจากคลิปฟรีของ Pexels คลาสละ 60 ภาพ ถ้าใครอยากถ่ายเองก็กดกล้องในแลปได้ "
         "ชวนสังเกต: กระป๋องหลายภาพเป็นกองกระป๋อง ไม่ใช่ใบเดียว กระดาษมีทั้งก้อนกระดาษและเรือกระดาษ "
         "สิ่งที่อยู่ใน dataset คือทั้งหมดที่ AI รู้จักโลก")

# ====================================================================== 16 train / test
s = new_slide()
title(s, "Train / Test: เก็บข้อสอบไว้", "AI ห้ามเห็นภาพชุด test ตอนเรียน ไม่งั้นคะแนนสอบหลอกเรา")
box(s, 0.6, 2.2, 9.6, 1.4, fill=GREEN, shape=MSO_SHAPE.RECTANGLE, step=1)
text(s, 0.6, 2.2, 9.6, 1.4, [[("train  80%", {"size": 32, "bold": True})], [("144 ภาพ ใช้เรียน", {"size": 22})]], 24, color=WHITE,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, step=1)
box(s, 10.2, 2.2, 2.55, 1.4, fill=AMBER, shape=MSO_SHAPE.RECTANGLE, step=2)
text(s, 10.2, 2.2, 2.55, 1.4, [[("test  20%", {"size": 30, "bold": True})], [("36 ภาพ ใช้สอบ", {"size": 22})]], 24, color=DARK,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, step=2)
box(s, 0.6, 4.0, 5.9, 1.6, fill=TINT, step=3)
text(s, 0.85, 4.1, 5.4, 1.4, [[("train acc", {"bold": True, "color": GREEN}), ("  (accuracy = % ที่ตอบถูก)", {"size": 20, "color": MUTED})],
                             "ทำการบ้านถูกกี่ % ข้อที่เคยเห็นแล้ว"], 24, step=3, spacing=4)
box(s, 6.85, 4.0, 5.9, 1.6, fill=TINT, step=4)
text(s, 7.1, 4.1, 5.4, 1.4, [[("test acc", {"bold": True, "color": GOLD})], "สอบถูกกี่ % ข้อที่ไม่เคยเห็น ตัวนี้บอกว่าเก่งจริงไหม"], 24, step=4, spacing=4)
box(s, 0.6, 5.85, 12.15, 0.85, fill=DARK, step=5)
text(s, 0.9, 5.85, 11.6, 0.85, [[("train สูง แต่ test ต่ำ = ", {}), ("overfit", {"bold": True, "color": AMBER}), ("  จำได้ แต่ไม่ได้เข้าใจ", {})]],
     24, color=WHITE, anchor=MSO_ANCHOR.MIDDLE, step=5)
notes(s, "เปรียบกับนักศึกษาที่ท่องเฉลยข้อสอบเก่า ทำการบ้านได้ 100% แต่เจอข้อใหม่ทำไม่ได้ "
         "ในแลป TEST_SPLIT = 0.2 แบ่งทุกคลาสเท่ากัน คลาสละ 12 ภาพ")

# ====================================================================== 16b inside mobilenetv3
s = new_slide()
title(s, "ข้างใน MobileNetV3: ภาพ → ลวดลาย → คำตอบ",
      "ภาพจาก dataset ผ่านโมเดลตั้งต้น (ImageNet) · แต่ละช่องเล็กคือสิ่งที่ตัวกรองหนึ่งตัว ‘เห็น’")
pic(s, A / "fm_input.jpg", 0.6, 2.0, 1.75, 1.75, step=1)
text(s, 0.5, 3.85, 1.95, 0.8, ["ภาพเข้า", "224×224 ×3 สี"], 18, color=INK, align=PP_ALIGN.CENTER, step=1)
stages = [("l0", "ชั้นแรก", "112×112 ×16", "เส้นขอบ สี", 0.25, 1.6), ("l3", "ชั้นที่ 3", "28×28 ×24", "ลวดลาย", 0.5, 1.0),
          ("l12", "ชั้นสุดท้าย", "7×7 ×576", "ชิ้นส่วนของวัตถุ", 1.0, 0.45)]
for k, (tag, name, size, what, sw, sh) in enumerate(stages):
    x0 = 2.75 + k * 2.2
    st = k + 2
    arrow(s, x0 - 0.3, 2.85, x0 - 0.05, 2.85, step=st, width=3)
    for j in range(3):
        box(s, x0 + 1.0 - sw / 2 + j * 0.12, 2.85 - sh / 2 - j * 0.12, sw, sh, fill=[BOTTLE, CAN, GREEN][k], line=WHITE,
            shape=MSO_SHAPE.RECTANGLE, step=st)
    text(s, x0, 3.75, 2.0, 0.85, [[(name + " ", {"bold": True, "color": DARK}), (size, {"color": MUTED})], what], 18,
         align=PP_ALIGN.CENTER, step=st)
    for j in range(4):
        pic(s, A / f"fm_{tag}_{j}.jpg", x0 + 0.12 + (j % 2) * 0.9, 4.65 + (j // 2) * 0.9, 0.86, 0.86, step=st)
arrow(s, 9.15, 2.85, 9.45, 2.85, step=5, width=3)
box(s, 9.45, 2.15, 1.55, 1.4, fill=DARK, step=5)
text(s, 9.45, 2.15, 1.55, 1.4, ["เฉลี่ยแต่ละแผนที่", "→ 576 ตัวเลข"], 16, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, step=5)
for j, (k, col) in enumerate((("bottle", BOTTLE), ("can", CAN), ("paper", PAPER))):
    arrow(s, 11.0, 2.85, 11.6, 2.25 + j * 0.8 - 0.2 + 0.2, step=5, width=2)
    box(s, 11.6, 1.9 + j * 0.8, 1.15, 0.65, fill=col, step=5)
    text(s, 11.6, 1.9 + j * 0.8, 1.15, 0.65, k, 18, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, step=5)
box(s, 9.45, 4.3, 3.3, 2.4, fill=TINT, step=5)
text(s, 9.65, 4.35, 2.95, 2.3, [[("ชั้นตอบ 3 คลาส", {"bold": True, "color": GOLD})], "เป็นของใหม่ที่เราใส่แทน 1,000 คลาสของ ImageNet",
                               "ทั้งโมเดลมี w ราว 1.5 ล้านตัว"], 18, step=5, spacing=4)
notes(s, "ภาพทุกช่องนี้คำนวณจริงจากภาพกระป๋องใน dataset ด้วย MobileNetV3 ที่เรียน ImageNet มาแล้ว (ก่อนเทรนกับข้อมูลเรา) "
         "ชั้นแรกภาพยังใหญ่ 112x112 ตัวกรองแต่ละตัวเห็นขอบและสี ชั้นกลางเล็กลงแต่มีหลายช่องขึ้น เห็นลวดลาย "
         "ชั้นสุดท้ายเหลือ 7x7 แต่มี 576 แผนที่ แต่ละแผนที่สว่างตรงที่เจอ ‘ชิ้นส่วน’ บางอย่าง "
         "สุดท้ายเฉลี่ยแต่ละแผนที่เป็นตัวเลข 576 ตัว แล้วชั้น Linear เปลี่ยนเป็นคะแนน 3 คลาส ชั้นนี้คือส่วนที่เราเปลี่ยน (transfer learning) "
         "แผนที่ 7x7 ชุดนี้ คือสิ่งที่ Grad-CAM เอาไปใช้ภายหลัง")

# ====================================================================== 17 the loop
s = new_slide()
title(s, "AI เรียนอย่างไร: ทาย → เทียบ → ปรับ", "เริ่มจาก MobileNetV3 ที่เรียน ImageNet มาแล้ว เราสอนต่อให้รู้จัก 3 คลาส (transfer learning)")
steps = [("1", "ทาย", "ดูภาพทีละ 16 ภาพ (BATCH_SIZE)\nเช่น ขวดใบนี้ ตอบ can 0.7", BOTTLE),
         ("2", "เทียบ", "คำตอบจริง bottle\nผิดมาก = loss สูง", CAN),
         ("3", "ปรับ", "ขยับ w ทุกตัวนิดหนึ่ง ทุก 16 ภาพ\nก้าวใหญ่แค่ไหน = learning rate", GREEN)]
for i, (n, k, d, col) in enumerate(steps):
    x = 0.6 + i * 4.2
    box(s, x, 1.85, 3.7, 3.0, fill=TINT, step=i + 1)
    bubble(s, x + 0.25, 2.05, 0.85, n, fill=col, size=30, step=i + 1)
    text(s, x + 1.3, 2.1, 2.3, 0.8, k, 34, bold=True, color=DARK, step=i + 1)
    text(s, x + 0.25, 3.15, 3.3, 1.6, d.split("\n"), 21, step=i + 1, spacing=4)
    if i < 2:
        arrow(s, x + 3.75, 3.35, x + 4.15, 3.35, step=i + 2, width=3)
box(s, 0.6, 5.2, 12.15, 1.45, fill=DARK, step=4)
text(s, 0.9, 5.2, 11.6, 1.45, [[("ทำครบทุกภาพใน train 1 รอบ = ", {}), ("1 epoch", {"bold": True, "color": AMBER}),
                               ("    ·    EPOCHS = 10 คือดูครบ 10 รอบ", {})]], 26, color=WHITE, anchor=MSO_ANCHOR.MIDDLE, step=4)
notes(s, "MobileNetV3 ที่เราใช้เคยเรียนภาพ ImageNet มาแล้ว (หน้า 2012) จึงรู้จักขอบ สี ลวดลายอยู่แล้ว "
         "เราเปลี่ยนชั้นสุดท้ายให้ตอบ 3 คลาส แล้วสอนต่อ เรียกว่า transfer learning นี่คือเหตุผลที่ 144 ภาพก็พอ "
         "loss คือตัวเลขบอกว่าทายผิดมากแค่ไหน ถ้ามั่นใจว่าเป็นของที่ถูกก็ loss ต่ำ ถ้ามั่นใจผิดทาง loss สูงมาก "
         "การปรับคือ backpropagation ที่เราเล่าเมื่อกี้ PyTorch คำนวณให้เอง")

# ====================================================================== 17b softmax and loss
s = new_slide()
title(s, "คะแนน → ความน่าจะเป็น → loss", "ตัวอย่าง: ภาพขวดหนึ่งใบ AI ให้คะแนนออกมา 3 ตัว")
zs = [("bottle", 2.0, 0.786, BOTTLE), ("can", 0.5, 0.175, CAN), ("paper", -1.0, 0.039, PAPER)]
for i, (k, z, p, col) in enumerate(zs):
    y = 1.95 + i * 0.7
    box(s, 0.6, y, 1.3, 0.55, fill=col, step=1)
    text(s, 0.6, y, 1.3, 0.55, k, 20, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, step=1)
    text(s, 2.0, y, 1.6, 0.55, f"z{'₁₂₃'[i]} = {z:+.1f}", 22, anchor=MSO_ANCHOR.MIDDLE, step=1)
    box(s, 3.7, y + 0.08, max(0.08, p * 2.6), 0.4, fill=col, shape=MSO_SHAPE.RECTANGLE, step=2)
    text(s, 3.8 + max(0.08, p * 2.6), y, 1.2, 0.55, f"{p * 100:.1f}%", 22, bold=True, color=DARK, anchor=MSO_ANCHOR.MIDDLE, step=2)
eq(s, "softmax", 0.7, 4.15, 2.7, step=2)
text(s, 4.3, 4.25, 2.6, 1.2, "softmax: ยกกำลัง e ให้เป็นบวก แล้วหารผลรวม รวมกันได้ 100%", 18, color=MUTED, step=2)
eq(s, "ce", 7.3, 1.9, 2.6, step=3)
pic(s, A / "neglog.png", 7.1, 2.55, None, 2.75, step=3)
text(s, 10.75, 2.6, 2.0, 1.2, [[("ตอบจริง bottle", {"bold": True, "color": OKGREEN})], "p = 0.786", "L = 0.24"], 19, step=4)
text(s, 10.75, 3.95, 2.0, 1.2, [[("ถ้าจริงคือ can", {"bold": True, "color": RED})], "p = 0.175", "L = 1.74"], 19, step=4)
box(s, 0.6, 5.65, 12.15, 1.0, fill=DARK, step=4)
text(s, 0.9, 5.65, 11.6, 1.0, [[("มั่นใจถูก → loss ใกล้ 0   ·   มั่นใจผิด → loss พุ่ง   ·   ", {}), ("เทรน = ปรับ w ให้ loss เฉลี่ยของทุกภาพลดลง", {"bold": True, "color": AMBER})]],
     22, color=WHITE, anchor=MSO_ANCHOR.MIDDLE, step=4)
notes(s, "ชั้นสุดท้ายให้ตัวเลขดิบ 3 ตัว (z) ซึ่งติดลบได้ softmax เปลี่ยนเป็นความน่าจะเป็น: e ยกกำลัง z ทุกตัวให้เป็นบวก แล้วหารด้วยผลรวม "
         "ตัวอย่างนี้ e^2 = 7.39, e^0.5 = 1.65, e^-1 = 0.37 รวม 9.41 ได้ 78.6%, 17.5%, 3.9% "
         "loss แบบ cross-entropy ดูแค่ความน่าจะเป็นของคำตอบที่ถูก: L = −log p ถ้า p = 1 loss = 0 ถ้า p เข้าใกล้ 0 loss พุ่งขึ้น "
         "ภาพนี้คำตอบจริงคือ bottle loss = 0.24 ถ้าคำตอบจริงคือ can loss = 1.74 "
         "ตัวเลข loss ในกราฟตอนเทรนคือค่าเฉลี่ยของ L ทุกภาพ")

# ====================================================================== 17c gradient descent
s = new_slide()
title(s, "ปรับ w อย่างไร: เดินลงเขา", "∂L/∂w คือความชันของ loss ตรงที่ยืนอยู่ · η (learning rate) คือก้าวยาวแค่ไหน")
eq(s, "gd", 5.25, 1.75, 2.7, step=1)
caps = [("small", "η เล็กไป: 14 ก้าวยังไม่ถึงก้น", MUTED), ("good", "η พอดี: ถึงก้นเขาในไม่กี่ก้าว", OKGREEN),
        ("big", "η ใหญ่ไป: กระโดดข้ามไปมา", RED)]
for i, (k, cap, col) in enumerate(caps):
    x = 0.7 + i * 4.2
    pic(s, A / f"gd_{k}.png", x + 0.2, 2.75, None, 2.65, step=i + 2)
    text(s, x, 5.45, 3.9, 0.5, cap, 22, bold=True, color=col, align=PP_ALIGN.CENTER, step=i + 2)
text(s, 0.6, 6.1, 12.15, 0.5, "จุดดำ = w ตอนเริ่ม · ดาว = w ที่ loss ต่ำสุด · หน้าถัดไปคือกราฟ loss จากการเทรนจริงทั้ง 3 แบบ", 20,
     color=MUTED, align=PP_ALIGN.CENTER, step=4)
notes(s, "สมมติว่ามี w ตัวเดียว loss เป็นรูปถ้วย เราอยากไปก้นถ้วย อนุพันธ์ ∂L/∂w บอกความชัน ถ้าชันขึ้นทางขวา ให้ถอยไปทางซ้าย "
         "จึงลบด้วย η คูณความชัน "
         "η เล็กไปเดินช้า เทรน 10 epoch ยังไม่ถึง η ใหญ่ไปก้าวข้ามก้นถ้วยไปอีกฝั่ง แกว่งไปมา หรือแย่กว่านั้นคือกระเด็นออกไป "
         "ในโมเดลจริงมี w 1.5 ล้านตัว ถ้วยจึงอยู่ในมิติ 1.5 ล้านมิติ แต่หลักการเดียวกัน (Adam ที่เราใช้ เป็นการเดินลงเขาที่ปรับก้าวเองบางส่วน)")

# ====================================================================== 18 loss chart
loss = json.loads((A / "loss.json").read_text())
s = new_slide()
title(s, "กราฟ loss: learning rate ก้าวใหญ่แค่ไหน", "เทรนจริง 3 ครั้งด้วย dataset เดียวกัน 10 epoch ต่างกันแค่ learning rate")
cd = CategoryChartData()
cd.categories = [str(i) for i in range(1, 11)]
series = [("0.01 ก้าวใหญ่ไป", "0.01", RED), ("0.0001 ก้าวเล็กไป", "0.0001", BLUE), ("0.001 พอดี", "0.001", OKGREEN)]
for nm, k, _ in series:
    cd.add_series(nm, loss[k][0])
gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(0.6), Inches(1.75), Inches(7.9), Inches(4.95), cd)
anim(s, gf, 1)
ch = gf.chart
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.TOP
ch.legend.include_in_layout = False
csfont(ch.legend.font, 20)
for i, (_, _, col) in enumerate(series):
    sr = ch.plots[0].series[i]
    sr.format.line.color.rgb = col
    sr.format.line.width = Pt(3)
    sr.smooth = False
    sr.marker.format.fill.solid()
    sr.marker.format.fill.fore_color.rgb = col
    sr.marker.format.line.color.rgb = col
ch.value_axis.has_major_gridlines = True
ch.value_axis.major_gridlines.format.line.color.rgb = RGBColor(0xDD, 0xDD, 0xDD)
csfont(ch.value_axis.tick_labels.font, 18)
csfont(ch.category_axis.tick_labels.font, 18)
for ax, t in ((ch.value_axis, "loss"), (ch.category_axis, "epoch")):
    ax.has_title = True
    ax.axis_title.text_frame.text = t
    csfont(ax.axis_title.text_frame.paragraphs[0].runs[0].font, 20)
acc = {k: round(loss[k][1] * 100) for _, k, _ in series}
txt = [("ก้าวใหญ่ไป", f"0.01: loss กระโดดขึ้นลง test acc แค่ {acc['0.01']}%", RED),
       ("ก้าวเล็กไป", "0.0001: ลงช้า ๆ ครบ 10 epoch ยังสูงกว่าเส้นเขียว", BLUE),
       ("พอดี", "0.001: ลงเร็วตั้งแต่ epoch แรก", OKGREEN)]
for i, (k, d, col) in enumerate(txt):
    y = 1.75 + i * 1.7
    box(s, 8.8, y, 3.95, 1.55, fill=TINT, step=i + 2)
    text(s, 9.0, y + 0.08, 3.6, 0.5, k, 24, bold=True, color=col, step=i + 2)
    text(s, 9.0, y + 0.58, 3.6, 0.95, d, 20, step=i + 2)
notes(s, "กราฟนี้มาจากการเทรนจริงด้วยโค้ดของแลป ผลของนักศึกษาแต่ละคนจะต่างจากนี้ เพราะการเทรนสุ่มลำดับภาพทุกครั้ง "
         f"test acc ของสามรอบนี้: 0.01 ได้ {acc['0.01']}% · 0.0001 ได้ {acc['0.0001']}% · 0.001 ได้ {acc['0.001']}% "
         "0.0001 ก็ได้ test acc สูงเพราะข้อสอบชุดนี้ง่าย (ภาพ test มาจากคลิปเดียวกับ train) ไปเห็นความต่างจริงตอนวิดีโอ "
         "ในใบรายงานตอนที่ 2 ให้ลอง 5 ครั้ง (epoch 3, 10, 15 และ learning rate 0.01, 0.0001) แล้ววาดกราฟเอง "
         "ข้อสังเกต: loss ไม่ต้องเป็นศูนย์ และมันกระตุกขึ้นได้บ้าง ดูแนวโน้มรวม")

# ====================================================================== 19 augmentation
s = new_slide()
title(s, "Augmentation: ภาพเดิม หลายแบบ", "ทุก epoch แปลงภาพแบบสุ่มก่อนให้ AI ดู AI จะได้จำ ‘ของ’ ไม่ใช่จำ ‘ภาพ’")
augs = [("aug_0", "ภาพเดิม", None), ("aug_flip", "กลับซ้ายขวา", "cv2.flip(image, 1)"),
        ("aug_rot", "หมุน + ซูม", "cv2.warpAffine(...)"), ("aug_dark", "มืดลง", "image * 0.55")]
for i, (f, nm, codeline) in enumerate(augs):
    x = 0.6 + i * 3.1
    pic(s, A / f"{f}.jpg", x, 1.8, 2.85, 2.85, step=i if i else None)
    text(s, x, 4.75, 2.85, 0.5, nm, 26, bold=True, color=DARK, align=PP_ALIGN.CENTER, step=i if i else None)
    if codeline:
        text(s, x, 5.25, 2.85, 0.5, codeline, 20, color=INK, align=PP_ALIGN.CENTER, step=i)
box(s, 0.6, 5.95, 12.15, 0.8, fill=DARK, step=4)
text(s, 0.85, 5.95, 11.7, 0.8, "นักศึกษาเขียนเองในฟังก์ชัน my_augment(image) ใน script.py", 24, color=WHITE, anchor=MSO_ANCHOR.MIDDLE, step=4)
notes(s, "คำถามชวนคิด: augmentation แบบไหนช่วยกับวิดีโอทดสอบ ดูว่าวิดีโอต่างจาก dataset ตรงไหน เช่น แสง มุม ขนาด "
         "augmentation ที่ผิดก็ทำร้ายได้ เช่น ถ้าเปลี่ยนสีมากจนกระป๋องแดงกลายเป็นสีอื่น "
         "ใช้เฉพาะตอนเทรน ตอนทายไม่ใช้")

# ====================================================================== 20 video test
s = new_slide()
title(s, "ข้อสอบจริง: วิดีโอที่ AI ไม่เคยเห็น", "34 วินาที มีของ 6 ช่วง ช่วงละราว 5 วินาที จากคลิปที่ไม่มีภาพไหนอยู่ใน dataset")
box(s, 0.6, 1.9, 5.9, 3.0, fill=TINT, step=1)
text(s, 0.85, 2.0, 5.4, 0.6, "test acc (36 ภาพที่กันไว้)", 26, bold=True, color=DARK, step=1)
text(s, 0.85, 2.6, 5.4, 1.5, "86–100%", 72, bold=True, color=OKGREEN, step=1)
box(s, 6.85, 1.9, 5.9, 3.0, fill=TINT, step=2)
text(s, 7.1, 2.0, 5.4, 0.6, "วิดีโอทดสอบ", 26, bold=True, color=DARK, step=2)
text(s, 7.1, 2.6, 5.4, 1.5, "71–96%", 72, bold=True, color=RED, step=2)
text(s, 7.1, 4.1, 5.4, 0.7, "ต่างกันทุกครั้งที่เทรน กระป๋องผิดบ่อยสุด", 20, color=MUTED, step=2)
box(s, 0.6, 5.2, 12.15, 1.4, fill=DARK, step=3)
text(s, 0.9, 5.2, 11.6, 1.4, "ทำไมสองตัวเลขนี้ไม่เท่ากัน?  นี่คือคำถามข้อ 3.1 ในใบรายงาน", 28, bold=True, color=WHITE,
     anchor=MSO_ANCHOR.MIDDLE, step=3)
notes(s, "ตัวเลขจากการทดลองของผมเอง 5 รอบ: test acc 86–100% วิดีโอถูก 71–96% "
         "เฉลยแนวคิด (อย่าเพิ่งบอกนักศึกษา ให้คิดเองในข้อ 3.1): ภาพ test ‘หน้าตาคล้าย’ ภาพ train เพราะมาจากคลิปเดียวกัน ฉากเดียวกัน แสงเดียวกัน "
         "วิดีโอทดสอบมาจากคลิปอื่น จึงเป็นข้อสอบที่ใกล้งานจริงมากกว่า "
         "ในโรงงานจริงก็เหมือนกัน: เทรนด้วยภาพสัปดาห์นี้ เจอแสงเช้า/เย็น หรือของล็อตใหม่ ผลอาจตก")

# ====================================================================== 21 grad-cam
cx = json.loads((A / "camx.json").read_text())      # one trained model for this slide and the next two (make_cam_parts.py)
s = new_slide()
title(s, "AI ดูตรงไหน: Grad-CAM", "สีแดง = ส่วนของภาพที่ทำให้ AI ตอบคำนั้น  ·  สีน้ำเงิน = แทบไม่มีผล")
pairs = [("31", "ดูหัวขวด ถูกที่", OKGREEN), ("12", "ดูกระดาษชิ้นเล็กรอบ ๆ ไม่ใช่ก้อนกลาง", GOLD),
         ("25", "แดงที่มือกับขอบกล่อง", RED)]
for i, (t, why, col) in enumerate(pairs):
    x = 0.6 + i * 4.15
    pic(s, A / f"camx_{t}s_in.jpg", x, 1.85, 1.9, 1.9, step=i + 1)
    pic(s, A / f"camx_{t}s_heat.jpg", x + 2.0, 1.85, 1.9, 1.9, step=i + 1)
    text(s, x, 3.85, 3.9, 0.5, [[(f"วินาที {t} · AI ตอบ ", {"color": MUTED}), (cx["frames"][t], {"bold": True, "color": DARK})]], 22, step=i + 1)
    text(s, x, 4.35, 3.9, 0.5, why, 21, bold=True, color=col, step=i + 1)
text(s, 8.9, 4.8, 3.85, 0.5, "กล่องลัง: ใน dataset ไม่มีกล่องเลย", 20, color=MUTED, step=3)
box(s, 0.6, 5.4, 12.15, 1.3, fill=TINT, step=4)
text(s, 0.85, 5.45, 11.7, 1.2, ["Grad-CAM ดูว่าบริเวณไหนของภาพ ดันคะแนนของคำตอบนั้นขึ้นมากที่สุด",
                                "คำนวณจากชั้นท้าย ๆ ของ AI จึงได้เป็นก้อนสีหยาบ ๆ ไม่ใช่ทีละจุด"], 22, step=4, spacing=4)
notes(s, "Grad-CAM (Selvaraju และคณะ, 2017) ใช้ gradient ตัวเดียวกับที่ใช้เทรน แต่แทนที่จะปรับ w เราเอามาดูว่าส่วนไหนของภาพสำคัญ "
         "ทำที่ชั้น convolution สุดท้าย ซึ่งเหลือภาพแค่ 7x7 ช่อง แล้วขยายกลับมาทับภาพ "
         "ในแลป: ติ๊ก ‘AI ดูตรงไหน’ ตอนโหมดทาย ภาพมุมขวาบนจะเป็นแผนที่สี และแผงภาพที่ทายผิดจะแสดงภาพคู่ "
         f"ภาพหน้านี้ หน้าถัดไป และหน้าวินาที 8 มาจากโมเดลเดียวกัน (เทรนแบบในแลป test acc {cx['test_acc'] * 100:.0f}%) ของนักศึกษาจะไม่เหมือนนี้ทุกจุด "
         "วินาที 31 ดูขวดถูกที่ วินาที 12 ตอบ paper ถูก แต่แดงที่กระดาษชิ้นเล็กรอบ ๆ มากกว่าก้อนกลาง "
         f"วินาที 25 เป็นกล่องลัง AI ตอบ {cx['frames']['25']} และแดงที่มือกับขอบกล่อง dataset ไม่มีกล่องเลย AI จึงต้องเดา")

# ====================================================================== 21b how grad-cam computes
s = new_slide()
title(s, "Grad-CAM คำนวณอย่างไร", "ใช้ gradient ตัวเดียวกับตอนเทรน แต่เอามาชั่งน้ำหนักแผนที่ 7×7 ของชั้นสุดท้าย")
pic(s, A / "camx_in.jpg", 0.6, 2.0, 1.75, 1.75, step=1)
text(s, 0.35, 3.8, 2.25, 0.45, f"วินาที 12 · ตอบ {cx['answer']}", 17, color=MUTED, align=PP_ALIGN.CENTER, step=1)
for j in range(4):
    x = 2.85 + j * 1.6
    pic(s, A / f"camx_map_{j}.jpg", x, 2.0, 1.4, 1.4, step=1)
    text(s, x - 0.1, 3.45, 1.6, 0.45, [[(f"แผนที่ {cx['channels'][j]}", {"bold": True}),
                                     (f" × {cx['alpha'][j]:.4f}", {"color": GOLD, "bold": True})]], 18, align=PP_ALIGN.CENTER, step=1)
    if j:
        text(s, x - 0.25, 2.45, 0.25, 0.5, "+", 24, bold=True, color=MUTED, align=PP_ALIGN.CENTER, step=1)
text(s, 9.25, 2.4, 1.2, 0.6, "+ …", 28, bold=True, color=MUTED, step=1)
text(s, 9.0, 3.45, 1.6, 0.8, ["อีก 572", "แผนที่"], 16, color=MUTED, align=PP_ALIGN.CENTER, step=1)
arrow(s, 10.35, 2.7, 10.85, 2.7, step=3, width=3)
pic(s, A / "camx_heat.jpg", 10.95, 2.0, 1.75, 1.75, step=3)
text(s, 10.85, 3.8, 1.95, 0.45, "Grad-CAM", 18, bold=True, color=DARK, align=PP_ALIGN.CENTER, step=3)
box(s, 0.6, 4.45, 5.9, 2.2, fill=TINT, step=2)
eq(s, "alpha", 0.8, 4.7, 2.3, step=2)
text(s, 3.9, 4.6, 2.5, 2.0, [[("α คือน้ำหนัก", {"bold": True, "color": GOLD})], "แผนที่ k ดันคะแนนของคำตอบ c ขึ้นมากแค่ไหน (เฉลี่ยทั้ง 7×7 ช่อง)"], 19,
     step=2, spacing=2)
box(s, 6.85, 4.45, 5.9, 2.2, fill=TINT, step=3)
eq(s, "cam", 7.1, 4.6, 2.3, step=3)
text(s, 7.1, 5.55, 5.5, 1.1, ["รวมแผนที่แบบถ่วงน้ำหนัก เก็บเฉพาะส่วนบวก แล้วขยาย 7×7 ทับภาพ",
                             [("ได้ภาพวินาที 12 ของหน้าก่อน: แผนที่น้ำหนักมากสว่างที่ขอบ จึงแดงที่ขอบ", {"color": GOLD, "bold": True})]], 18, step=3, spacing=2)
notes(s, "ทุกภาพในหน้านี้มาจากโมเดลเดียว (เทรนแบบในแลป LEARNING_RATE 0.001, 10 epoch, test acc "
         f"{cx['test_acc'] * 100:.0f}%) กับเฟรมวินาที 12 ของวิดีโอ AI ตอบ {cx['answer']} "
         "ชั้นสุดท้ายมีแผนที่ 7x7 ทั้งหมด 576 แผนที่ Grad-CAM ถามว่า ถ้าแผนที่ k สว่างขึ้นนิดหนึ่ง คะแนนของคำตอบจะเพิ่มเท่าไร (gradient) "
         "เฉลี่ยทั้ง 7x7 ช่องได้ α ของแผนที่นั้น แล้วรวมทุกแผนที่แบบถ่วงน้ำหนัก ตัดส่วนติดลบทิ้ง (ReLU) ขยายทับภาพ "
         f"4 แผนที่ที่โชว์คือ 4 แผนที่ที่บวกเข้าผลรวมมากที่สุด รวมกันราว {cx['share_top4'] * 100:.0f}% ของส่วนที่เป็นบวก "
         f"(มี {cx['positive_maps']} แผนที่ที่ช่วยดันคำตอบ) ค่า α เล็กเพราะ gradient ของแต่ละช่องเล็ก แต่มีหลายร้อยแผนที่รวมกัน "
         "สังเกตว่าแผนที่ที่ได้น้ำหนักมากสว่างที่ขอบซ้ายและขวาบน ภาพ Grad-CAM จึงแดงตรงนั้น ซึ่งคือภาพวินาที 12 ของหน้าก่อน "
         "เทรนใหม่แต่ละรอบ แผนที่และน้ำหนักเปลี่ยน ภาพของแต่ละคนจึงไม่เท่ากัน")

# ====================================================================== 22 right answer, wrong place
s = new_slide()
title(s, "ตอบได้ ไม่ได้แปลว่าดูถูกที่", "วินาที 8 ของวิดีโอ")
pic(s, A / "frame_8s_full.jpg", 0.6, 1.75, 6.4, None)
text(s, 0.6, 5.45, 6.4, 1.0, ["กรอบเหลือง = ส่วนที่ my_preprocess ตัดให้ AI ดู", "กระป๋องอยู่ริมซ้าย นอกกรอบ"], 22, color=INK, step=1, spacing=2)
pic(s, A / "camx_8s_heat.jpg", 7.4, 1.75, 2.4, 2.4, step=2)
text(s, 10.0, 1.8, 2.8, 2.5, ["ในกรอบมีแต่พื้นสีส้ม", f"AI ตอบ {cx['frames']['8']}", "แดงที่มุมพื้นส้ม ไม่ใช่กระป๋อง"], 21, step=2, spacing=6)
box(s, 7.4, 4.5, 5.35, 2.1, fill=DARK, step=3)
text(s, 7.65, 4.55, 4.9, 2.0, [[("ถ้าใช้บนสายพานจริง?", {"bold": True, "color": AMBER})],
                             "AI ต้องตอบ 1 ใน 3 เสมอ ให้มันตอบ ‘ไม่แน่ใจ’ ได้ แล้วส่งให้คนดู  →  ตอนที่ 5"], 23, color=WHITE, step=3, spacing=6)
notes(s, "ภาพนี้เชื่อมกับข้อ 1.2 (ส่วนที่ AI มองไม่เห็นเพราะ my_preprocess ตัดกลางภาพ) และข้อ 3.4 (ตอบถูกแต่ดูผิดที่) "
         f"โมเดลนี้ตอบ {cx['frames']['8']} ทั้งที่ในกรอบไม่มีกระป๋องเลย Grad-CAM แดงที่มุมพื้นสีส้ม เพราะใน dataset กระป๋องมักอยู่บนพื้นสีสด "
         "บางรอบที่เทรนตอบอย่างอื่น "
         "นี่คือเหตุผลที่ต้องดู Grad-CAM: ความแม่นอย่างเดียวหลอกเราได้")

# ====================================================================== 23 the screen
s = new_slide()
title(s, "หน้าจอแลป", "เปิดลิงก์ Colab แล้วกด ▶ ที่เซลล์ ‘เริ่ม’ ครั้งเดียว (ขอ GPU T4 ให้เอง)")
pic(s, A / "screen.jpg", 0.95, 1.6, 11.4, None)
sx, sy, sc = 0.95, 1.6, 11.4 / 1198
marks = [(1, 330, 230, "แก้โค้ด script.py", 2.3), (2, 1163, -24, "เทรน", 1.2), (3, 925, 57, "วิดีโอ · ทาย", 1.8),
         (4, 934, 180, "สิ่งที่ AI ดู", 1.8), (5, 715, 452, "Grad-CAM · คำตอบ", 2.35), (6, 1125, 410, "หยุดภาพ ±1 วิ", 2.0)]
x = 0.95
for i, (n, px, py, lab, w) in enumerate(marks):
    bubble(s, sx + px * sc - 0.25, sy + py * sc - 0.25, 0.5, str(n), fill=AMBER, color=DARK, size=20, step=i + 1)
    bubble(s, x, 6.25, 0.42, str(n), fill=AMBER, color=DARK, size=18, step=i + 1)
    text(s, x + 0.5, 6.22, w - 0.5, 0.5, lab, 17, step=i + 1)
    x += w
notes(s, "เปิดลิงก์ Colab ของแลป (github.com/factory-ai-lab/ai-robot) กด ▶ ครั้งเดียว notebook ขอ GPU T4 ให้เอง ถ้า GPU เต็มให้กด Connect without GPU  "
         "ภาพตัวอย่างและวิดีโอโหลดให้เอง ไม่ต้องใช้กล้อง "
         "ค่าตั้งการเทรนอยู่บรรทัด 5–9 ของ script.py (IMAGE_SIZE, EPOCHS, LEARNING_RATE, TEST_SPLIT, BATCH_SIZE) "
         "ทุกครั้งที่แก้ script.py ต้องกด Run (หรือกดเทรนใหม่) ก่อนผลจะเปลี่ยน กด บันทึก เพื่อเก็บงานเป็น zip "
         "ปุ่ม หยุดภาพ / ±1 วิ ใช้ดูวิดีโอทดสอบทีละช่วง จดคำตอบและสีแดงของ Grad-CAM ลงตารางตอนที่ 3 วิดีโอทดสอบใช้สอบ AI เท่านั้น เก็บภาพเข้า dataset ไม่ได้")

# ====================================================================== 24 today
s = new_slide()
title(s, "วันนี้ทำ 6 ตอน ตามใบรายงาน")
parts = [("1", "Dataset", "นับภาพ ดูว่า AI เห็นภาพอย่างไร"), ("2", "Epoch กับ learning rate", "เทรน 5 ครั้ง วาดกราฟ loss"),
         ("3", "วิดีโอ + Grad-CAM", "ทายวิดีโอ ดูว่า AI มองตรงไหน"), ("4", "Augmentation", "เขียน my_augment แล้วเทรนใหม่"),
         ("5", "ไม่แน่ใจก็บอก", "แก้ my_decide ให้ตอบ ไม่แน่ใจ"), ("6", "สรุป", "ถ้าใช้ในโรงงานจริงจะทำอะไรเพิ่ม")]
for i, (n, k, d) in enumerate(parts):
    x, y = 0.6 + (i % 2) * 6.15, 1.5 + (i // 2) * 1.35
    box(s, x, y, 5.95, 1.15, fill=TINT, step=i // 2 + 1)
    bubble(s, x + 0.2, y + 0.17, 0.8, n, fill=GREEN, size=26, step=i // 2 + 1)
    text(s, x + 1.2, y + 0.1, 4.6, 0.5, k, 24, bold=True, color=DARK, step=i // 2 + 1)
    text(s, x + 1.2, y + 0.58, 4.6, 0.5, d, 20, step=i // 2 + 1)
box(s, 0.6, 5.65, 12.15, 1.1, fill=DARK, step=4)
text(s, 0.9, 5.65, 11.6, 1.1, [[("ส่ง: ", {"bold": True, "color": AMBER}),
                               ("ใบรายงานลายมือ เป็น PDF ไฟล์เดียว รหัส_LAB6.pdf  +  รหัส_LAB6.zip ที่กด บันทึก ได้", {})]],
     24, color=WHITE, anchor=MSO_ANCHOR.MIDDLE, step=4)
notes(s, "ตัวเลขในใบรายงานของแต่ละคนจะไม่เท่ากัน เพราะการเทรนสุ่มทุกครั้ง นั่นคือเหตุผลที่ใบรายงานถามเรื่องผลของตัวเอง "
         "ข้อไหนให้อธิบาย ตอบสั้น ๆ ด้วยคำของตัวเอง")

# ====================================================================== 24b start on your own
s = new_slide()
title(s, "ทำเองตามนี้ ①  เริ่มต้น", "ทำคนละเครื่อง ใช้บัญชี Google ของตัวเอง")
st = [("1", "เปิดเบราว์เซอร์", "Chrome หรือ Edge แล้ว login บัญชี Google ของตัวเอง"),
      ("2", "เปิดแลป", "สแกน QR หรือเปิดลิงก์ใน Classroom แล้วกด Open in Colab ที่แถว LAB6"),
      ("3", "กด ► ที่เซลล์ “เริ่ม”", "ครั้งเดียว ถ้ามีคำเตือน กด Run anyway ไม่ต้องตั้ง GPU เอง"),
      ("4", "รอราวครึ่งนาที", "หน้าจอแลปขึ้น อ่านแท็บ วิธีทำ ทางซ้าย แล้วเริ่มตอนที่ 1 ในใบรายงาน")]
for i, (n, k, d) in enumerate(st):
    y = 1.75 + i * 0.98
    bubble(s, 0.6, y + 0.05, 0.75, n, fill=GREEN, size=26, step=1)
    text(s, 1.55, y, 3.6, 0.85, k, 26, bold=True, color=DARK, anchor=MSO_ANCHOR.MIDDLE, step=1)
    text(s, 5.1, y, 4.6, 0.85, d, 20, anchor=MSO_ANCHOR.MIDDLE, step=1)
box(s, 9.95, 1.75, 2.8, 3.55, fill=WHITE, step=1)
pic(s, A / "qr_repo.png", 10.3, 1.9, 2.1, 2.1, step=1)
text(s, 9.95, 4.05, 2.8, 1.2, ["github.com/", "factory-ai-lab/ai-robot"], 17, bold=True, color=DARK, align=PP_ALIGN.CENTER, step=1)
box(s, 0.6, 5.75, 12.15, 1.0, fill=TINT, step=2)
text(s, 0.85, 5.75, 11.7, 1.0, [[("ติดขัด  ", {"bold": True, "color": RED}),
                                ("GPU เต็ม → กด Connect without GPU (ทำได้ครบ แค่เทรนช้าลง)   ·   หน้าจอค้าง/หาย → กด ► อีกครั้ง แล้ว เปิด zip ที่บันทึกไว้", {})]],
     19, anchor=MSO_ANCHOR.MIDDLE, step=2)
notes(s, "หน้านี้เปิดค้างไว้ได้ระหว่างที่นักศึกษาเริ่มเปิดเครื่อง QR พาไปหน้า GitHub ของแลป ซึ่งมีปุ่ม Open in Colab สไลด์ PDF และใบรายงาน "
         "ถ้า Colab ตัดการเชื่อมต่อ โค้ดที่แก้ใน script.py ยังอยู่ (เบราว์เซอร์จำไว้) แต่โมเดลหาย ต้องกด เทรน ใหม่")

# ====================================================================== 24c the loop of the lab
s = new_slide()
title(s, "ทำเองตามนี้ ②  ทำวนทีละตอน จนครบ 6 ตอน", "คำสั่งของแต่ละตอนอยู่ในใบรายงาน ตัวเลขทุกช่องมาจากหน้าจอของตัวเอง")
loop = [("อ่าน", "คำสั่งตอนนั้นในใบรายงาน", BOTTLE), ("แก้", "ตัวเลขหรือฟังก์ชันใน script.py", CAN),
        ("กด", "เทรน หรือ ทาย แล้วดูผล", GREEN), ("จด", "ตัวเลขและคำตอบลงใบรายงาน", PAPER)]
for i, (k, d, col) in enumerate(loop):
    x = 0.6 + i * 3.1
    box(s, x, 1.85, 2.75, 2.1, fill=TINT, step=i + 1)
    bubble(s, x + 0.95, 2.0, 0.85, str(i + 1), fill=col, size=28, step=i + 1)
    text(s, x, 2.9, 2.75, 0.5, k, 28, bold=True, color=DARK, align=PP_ALIGN.CENTER, step=i + 1)
    text(s, x + 0.1, 3.4, 2.55, 0.55, d, 18, align=PP_ALIGN.CENTER, step=i + 1)
    if i < 3:
        arrow(s, x + 2.8, 2.9, x + 3.05, 2.9, step=i + 2, width=3)
text(s, 0.6, 4.05, 12.15, 0.45, "↺ แล้วไปตอนถัดไป", 20, bold=True, color=GOLD, align=PP_ALIGN.CENTER, step=4)
where = [("ใบรายงาน", "คำสั่งทีละตอน + ช่องกรอก"), ("แท็บ วิธีทำ", "อธิบาย dataset, epoch, Grad-CAM"), ("สไลด์ PDF", "บน GitHub ไว้ทวนเนื้อหา")]
for i, (k, d) in enumerate(where):
    x = 0.6 + i * 4.15
    text(s, x, 4.65, 3.9, 0.9, [[(k, {"bold": True, "color": DARK})], d], 19, step=5, spacing=2)
box(s, 0.6, 5.75, 12.15, 1.0, fill=DARK, step=6)
text(s, 0.9, 5.75, 11.6, 1.0, [[("ก่อนกลับ: ", {"bold": True, "color": AMBER}),
                               ("ใส่รหัสนักศึกษา กด บันทึก ได้ รหัส_LAB6.zip เก็บไว้ (ใช้ต่อใน LAB7)  ·  ส่งงานใน Classroom ภายใน 31 ธ.ค.", {})]],
     21, color=WHITE, anchor=MSO_ANCHOR.MIDDLE, step=6)
notes(s, "วันนี้ไม่ได้พาทำทีละขั้น นักศึกษาทำเองตามใบรายงาน ใบรายงานแต่ละตอนบอกว่าต้องแก้อะไรแล้วกดอะไร "
         "ตอนที่ 2 เทรน 5 ครั้งตามตาราง แต่ละครั้งใช้เวลาไม่นานบน GPU "
         "ทำไม่ทันในคาบ ทำต่อที่บ้านได้ กด บันทึก ไว้ก่อน แล้ววันหลังกด เปิด เพื่อทำต่อ")

# ====================================================================== 25 closing
s = new_slide(dark=True)
pic(s, W / "lovelace.jpg", 10.4, 1.0, 2.2, 2.2)
text(s, 0.8, 1.6, 9.4, 0.6, "1843 · Ada Lovelace", 28, color=LIME)
text(s, 0.8, 2.3, 9.4, 1.2, "“เครื่องทำได้แค่สิ่งที่เราสั่งให้ทำ”", 48, bold=True, color=WHITE)
text(s, 0.8, 4.1, 11.8, 1.0, "วันนี้เราไม่ได้สั่ง  เราสอน", 40, bold=True, color=AMBER, step=1)
text(s, 0.8, 5.2, 11.8, 0.8, "และเรามีวิธีแอบดูว่ามันเรียนอะไรไป", 28, color=WHITE, step=2)
notes(s, "ข้อความของ Ada เป็นการถอดความ (ต้นฉบับ: the Analytical Engine has no pretensions to originate anything) "
         "ชวนคุย: AI ที่เราเทรนวันนี้ ‘คิดเอง’ ไหม หรือแค่ทำตามตัวอย่างที่เราให้ ถ้าตัวอย่างลำเอียง AI ก็ลำเอียงตาม")

# ====================================================================== 26 picture credits
s = new_slide()
title(s, "ที่มาของภาพ")
cr = json.loads((W / "credits.json").read_text())
NAMES = {"pascal": "Blaise Pascal", "pascaline": "Pascaline", "leibniz": "Gottfried Leibniz", "babbage": "Charles Babbage",
         "engine": "Analytical Engine", "lovelace": "Ada Lovelace", "boole": "George Boole", "turing": "Alan Turing",
         "shannon": "Claude Shannon", "neumann": "John von Neumann", "rosenblatt": "Frank Rosenblatt", "minsky": "Marvin Minsky",
         "papert": "Seymour Papert", "rumelhart": "David Rumelhart", "lecun": "Yann LeCun", "feifei": "Fei-Fei Li",
         "hinton": "Geoffrey Hinton", "hopfield": "John Hopfield", "bengio": "Yoshua Bengio"}
lines = [f"{NAMES.get(k, k)}: {v['author'] or 'ไม่ทราบผู้สร้าง'} · {v['licence']}" for k, v in cr.items()]
half = (len(lines) + 1) // 2
for c, chunk in enumerate((lines[:half], lines[half:])):
    text(s, 0.6 + c * 6.2, 1.35, 6.0, 5.0, chunk, 15, color=INK, spacing=1)
text(s, 0.6, 6.35, 12.1, 0.6, "ภาพบุคคลและเครื่องจักร: Wikimedia Commons (ลิงก์ต้นฉบับใน CREDITS.md) · ภาพ dataset และวิดีโอ: Pexels (Pexels License)", 15, color=MUTED)


# ====================================================================== animations
def timing_xml(steps):
    """steps: {n: [(spid, kind), ...]} -> a <p:timing> where click n fades its shapes in (or out) together."""
    ids = iter(range(3, 10000))
    clicks = []
    for n in sorted(steps):
        effects = []
        for j, (spid, kind) in enumerate(steps[n]):
            a, b, c = next(ids), next(ids), next(ids)
            node = "clickEffect" if j == 0 else "withEffect"
            if kind == "out":
                effects.append(
                    f'<p:par><p:cTn id="{a}" presetID="10" presetClass="exit" presetSubtype="0" fill="hold" grpId="1" nodeType="{node}">'
                    f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                    f'<p:animEffect transition="out" filter="fade"><p:cBhvr><p:cTn id="{b}" dur="300"/>'
                    f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
                    f'<p:set><p:cBhvr><p:cTn id="{c}" dur="1" fill="hold"><p:stCondLst><p:cond delay="299"/></p:stCondLst></p:cTn>'
                    f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>'
                    f'</p:cBhvr><p:to><p:strVal val="hidden"/></p:to></p:set>'
                    f'</p:childTnLst></p:cTn></p:par>')
                continue
            effects.append(
                f'<p:par><p:cTn id="{a}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="{node}">'
                f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                f'<p:set><p:cBhvr><p:cTn id="{b}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
                f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>'
                f'</p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
                f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{c}" dur="400"/>'
                f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
                f'</p:childTnLst></p:cTn></p:par>')
        o, i2 = next(ids), next(ids)
        clicks.append(f'<p:par><p:cTn id="{o}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>'
                      f'<p:par><p:cTn id="{i2}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                      + "".join(effects) + '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')
    return ('<p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:tnLst><p:par>'
            '<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
            '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
            + "".join(clicks) +
            '</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
            '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
            '</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>')


TRANSITION = '<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" spd="med"><p:fade/></p:transition>'
total = 0
for sl in prs.slides:
    lst = ANIMS[sl.slide_id]
    el = sl._element
    el.append(etree.fromstring(TRANSITION))
    if lst:
        steps = {}
        for n, spid, kind in lst:
            steps.setdefault(n, []).append((spid, kind))
        el.append(etree.fromstring(timing_xml(steps)))
        total += len(steps)

cp = prs.core_properties
cp.author = cp.last_modified_by = "Manufacturing Lab 2"
cp.title = "LAB6 สอน AI คัดแยกขยะรีไซเคิล"
out = HERE / (sys.argv[1] if len(sys.argv) > 1 else "LAB6_slides.pptx")
prs.save(out)
print(out, "slides", len(prs.slides._sldIdLst), "clicks", total)
