"""LAB6 handwritten lab report (A4, printed, filled in by hand, photographed into a PDF)."""
import sys
from pathlib import Path
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ROW_HEIGHT_RULE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
sys.path.insert(0, str(Path(__file__).parent))
from thai_docx import add_text, rich, audit

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "LAB6_report.docx")
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2)
sec.top_margin, sec.bottom_margin = Cm(1.6), Cm(1.6)
W = 17.0  # text width, cm
st = doc.styles["Normal"]
st.paragraph_format.space_after = Pt(0)
st.paragraph_format.line_spacing = 1.0


def para(text="", size=16, bold=False, before=0, after=2, align=None, keep=False, color=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    pf.alignment = align or WD_ALIGN_PARAGRAPH.LEFT
    pf.keep_with_next = keep
    if isinstance(text, list):
        rich(p, text, size)
    elif text:
        add_text(p, text, size, bold, color=color)
    return p


def heading(text):
    p = para(text, 18, True, before=10, after=3, keep=True)
    b = OxmlElement("w:pBdr"); bt = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "1F4E79")):
        bt.set(qn(k), v)
    b.append(bt); p._p.get_or_add_pPr().append(b)
    return p


def question(num, text):
    return para([(num + "  ", {"bold": True})] + (text if isinstance(text, list) else [text]), before=5, after=1, keep=True)


def lines(n, height=1.0):
    """n ruled lines to write on (dotted bottom border)."""
    for i in range(n):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = pf.space_after = Pt(0)
        pf.line_spacing_rule = 4  # exact
        pf.line_spacing = Cm(height)
        pf.keep_with_next = i < n - 1
        b = OxmlElement("w:pBdr")
        for side in ("w:bottom", "w:between"):
            bt = OxmlElement(side)
            for k, v in (("w:val", "dotted"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "808080")):
                bt.set(qn(k), v)
            b.append(bt)
        p._p.get_or_add_pPr().append(b)


def shade(cell, fill="E8EEF5"):
    tcpr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), fill)
    tcpr.append(s)


def table(header, rows, widths, row_h=1.0, head_size=14, size=16, center_from=1):
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, w in enumerate(widths):
        for row in t.rows:
            row.cells[i].width = Cm(w)
    for r_i, row in enumerate([header] + rows):
        tr = t.rows[r_i]
        tr.height = Cm(0.8 if r_i == 0 else row_h)
        tr.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        for c_i, val in enumerate(row):
            cell = tr.cells[c_i]
            p = cell.paragraphs[0]
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER if (r_i == 0 or c_i >= center_from) else WD_ALIGN_PARAGRAPH.LEFT
            if val:
                add_text(p, val, head_size if r_i == 0 else size, bold=(r_i == 0))
            cell.vertical_alignment = 1
            if r_i == 0:
                shade(cell)
    # keep the rows together with what follows
    for tr in t.rows:
        trpr = tr._tr.get_or_add_trPr(); cs = OxmlElement("w:cantSplit"); trpr.append(cs)
        for c in tr.cells:
            for p in c.paragraphs:
                p.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


def boxes(labels, height=4.6):
    """Side-by-side empty boxes to draw in, with a caption on top of each."""
    t = doc.add_table(rows=2, cols=len(labels))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    w = W / len(labels)
    for i, lab in enumerate(labels):
        for r in t.rows:
            r.cells[i].width = Cm(w)
        add_text(t.rows[0].cells[i].paragraphs[0], lab, 14, True)
        shade(t.rows[0].cells[i])
    t.rows[1].height = Cm(height); t.rows[1].height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
    for tr in t.rows:
        tr._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    t.rows[0].cells[0].paragraphs[0].paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


# ---------------------------------------------------------------- page 1
para("Manufacturing Laboratory 2 · ภาคเรียนที่ 2/2569", 14, color="555555", after=0)
para("LAB6 สอน AI คัดแยกขยะรีไซเคิล · ใบรายงานผลการทดลอง", 22, True, after=6)
table(["ชื่อ-นามสกุล", "รหัสนักศึกษา", "กลุ่ม", "วันที่ทำแลป"], [["", "", "", ""]], [7.2, 4.0, 2.0, 3.8], row_h=1.0)

note = doc.add_table(rows=1, cols=1); note.style = "Table Grid"; note.autofit = False
c = note.rows[0].cells[0]; c.width = Cm(W); shade(c, "FFF7E0")
p = c.paragraphs[0]; add_text(p, "กติกา", 16, True)
for s in ["เขียนด้วยลายมือของตัวเองทั้งหมด (บน tablet หรือปริ้นแล้วเขียนด้วยปากกา) ให้อ่านออก ข้อที่อ่านไม่ออกไม่ได้คะแนน ส่งเป็น PDF ไฟล์เดียวชื่อ รหัส_LAB6.pdf พร้อม รหัส_LAB6.zip ที่กด บันทึก ได้",
          "ตัวเลขทุกช่องต้องมาจากหน้าจอของตัวเอง ผลหลังใส่ augmentation ของแต่ละคนจะไม่เท่ากัน",
          "ข้อที่ให้อธิบาย ตอบสั้น ๆ ด้วยคำของตัวเอง ไม่ต้องคัดตำรา ตอบผิดแต่คิดเองได้คะแนนมากกว่าคำตอบสวย ๆ ที่ไม่ได้คิด"]:
    q = c.add_paragraph(); add_text(q, "•  " + s, 15)
doc.add_paragraph()

heading("ตอนที่ 1 · Dataset (ก่อนกดเทรน)")
para("ดูจำนวนภาพที่ปุ่มชื่อคลาสทางขวา หรือในแท็บ dataset · ช่องสุดท้ายคำนวณเอง: TEST_SPLIT = 0.2 คือกันภาพ 20% ของแต่ละคลาสไว้สอบ", 15)
table(["คลาส", "เป็นภาพของอะไร", "จำนวนภาพทั้งหมด", "ภาพที่กันไว้สอบ (20%)", "ภาพที่ใช้เรียน"],
      [["bottle", "", "", "", ""], ["can", "", "", "", ""], ["paper", "", "", "", ""], ["รวม", "", "", "", ""]],
      [2.4, 5.0, 3.2, 3.4, 3.0], center_from=2)
question("1.2", "มุมขวาบนของภาพทางขวา คือภาพที่ AI เห็นจริง (ผ่าน my_preprocess แล้ว) เทียบกับภาพเต็ม: ส่วนไหนของภาพเต็มที่ AI มองไม่เห็น และถ้าของอยู่ตรงนั้น จะเกิดอะไรขึ้น")
lines(2)
question("1.3", "ทำไมภาพที่กันไว้สอบ จึงห้ามให้ AI เห็นตอนเรียน (ลองเทียบกับการสอบของตัวเอง)")
lines(2)

# ---------------------------------------------------------------- epoch and learning rate
heading("ตอนที่ 2 · Epoch กับ learning rate")
para(["แก้ตัวเลขบนสุดของ ", ("script.py", {"mono": True, "size": 11}), " แล้วกด ", ("เทรน", {"bold": True}),
      " ทีละครั้ง (ยังไม่แก้ my_augment) · ตัวเลขทุกช่องอ่านจากบรรทัดเหนือกราฟ (loss epoch แรกอยู่ในวงเล็บ) ทศนิยม 2 ตำแหน่ง"], 15)
table(["ครั้งที่", "EPOCHS", "LEARNING_RATE", "loss epoch แรก", "loss epoch สุดท้าย", "train acc %", "test acc %"],
      [["1", "10", "0.001", "", "", "", ""], ["2", "3", "0.001", "", "", "", ""], ["3", "15", "0.001", "", "", "", ""],
       ["4", "10", "0.01", "", "", "", ""], ["5", "10", "0.0001", "", "", "", ""]],
      [1.4, 1.8, 3.4, 2.5, 2.7, 2.5, 2.7], head_size=13, center_from=0)
question("2.1", "วาดกราฟ loss (แกนนอน = epoch) ของครั้งที่ 4 และครั้งที่ 5 ให้เห็นรูปร่าง ใส่ตัวเลขที่ epoch แรกและ epoch สุดท้าย")
boxes(["ครั้งที่ 4 · LEARNING_RATE = 0.01", "ครั้งที่ 5 · LEARNING_RATE = 0.0001"])
question("2.2", "กราฟสองแบบต่างกันอย่างไร · learning rate มากไป และน้อยไป ทำให้การเรียนเป็นอย่างไร")
lines(3)
question("2.3", "1 epoch คืออะไร (ตอบด้วยคำของตัวเอง) · ถ้าต้องเลือกระหว่าง 3, 10, 15 epoch จะเลือกเท่าไร ดูจากตัวเลขไหนในตาราง")
lines(2)

# ---------------------------------------------------------------- the video
heading("ตอนที่ 3 · ทายกับวิดีโอ และ AI ดูตรงไหน (Grad-CAM)")
para(["ตั้งกลับเป็น EPOCHS = 10, LEARNING_RATE = 0.001 แล้วเทรนใหม่ · กด ", ("ทาย", {"bold": True}),
      " ดูวิดีโอทดสอบให้ครบ 1 รอบ (เวลาอยู่มุมซ้ายบนของภาพ) · วิดีโอนี้ไม่มีภาพไหนอยู่ใน dataset เลย · ติ๊ก ",
      ("AI ดูตรงไหน", {"bold": True}), " ไว้: ภาพมุมขวาบน สีแดง = ส่วนที่ทำให้ AI ตอบคำนั้น · ช่องขวาสุดกรอกหลังทำตอนที่ 4"], 15)
table(["ช่วงเวลา", "ของในวิดีโอคืออะไร (ดูเอง)", "AI ตอบส่วนใหญ่ ก่อน augmentation", "สีแดงอยู่ที่ไหน (ตัวของ / พื้นหลัง / มือ / อื่น ๆ)", "AI ตอบส่วนใหญ่ หลัง augmentation"],
      [["0:00 – 0:05", "", "", "", ""], ["0:06 – 0:10", "", "", "", ""], ["0:11 – 0:16", "", "", "", ""],
       ["0:17 – 0:22", "", "", "", ""], ["0:23 – 0:28", "", "", "", ""], ["0:29 – 0:34", "", "", "", ""],
       ["ทายถูกกี่ช่วง", "", "      / 6", "", "      / 6"]],
      [2.6, 3.6, 3.3, 4.2, 3.3], head_size=13, center_from=0)
question("3.1", "test acc ในตอนที่ 2 ครั้งที่ 1 ได้กี่ % แต่วิดีโอทายถูกกี่ช่วง · ทำไมสองตัวเลขนี้บอกไม่เหมือนกัน (เปิดแท็บ dataset ดูว่าภาพที่ใช้สอบมาจากไหน แล้วเทียบกับวิดีโอ)")
lines(3)
question("3.2", "เลือกภาพที่ AI ทายผิด 1 ภาพ (จากแผง ภาพที่ทายผิด ใต้กราฟ หรือช่วงที่ผิดในวิดีโอ) วาดภาพคร่าว ๆ ลงกรอบซ้าย แล้ววาดอีกครั้งในกรอบขวา แรเงาส่วนที่เป็นสีแดงในภาพ AI ดูตรงไหน")
boxes(["ภาพที่ AI ทายผิด · จริง ........ → AI ทาย ........ (มั่นใจ ......)", "ส่วนที่ AI ดู (แรเงาส่วนสีแดง)"], height=3.8)
question("3.3", "จากส่วนที่ AI ดู คิดว่าทำไม AI ทายภาพนี้ผิด (พื้นหลัง สี แสง มุมกล้อง หรือของอื่นในภาพ)").paragraph_format.page_break_before = True
lines(2)
question("3.4", "หาช่วงในวิดีโอที่ AI ตอบ ถูก แต่สีแดงอยู่ที่พื้นหลังหรือมือ ไม่ใช่ตัวของ (ช่วงเวลาไหน) · ถ้าเอา AI แบบนี้ไปใช้บนสายพานจริง จะเกิดอะไรขึ้นได้")
lines(2)

# ---------------------------------------------------------------- augmentation
heading("ตอนที่ 4 · Augmentation")
question("4.1", ["เขียนโค้ด ", ("my_augment", {"mono": True, "size": 11}), " ที่ใช้ (อย่างน้อย 2 แบบ เช่น กลับด้าน หมุน ปรับความสว่าง) แล้วเทรนใหม่ด้วย EPOCHS = 10, LEARNING_RATE = 0.001"])
para([("def my_augment(image):", {"mono": True, "size": 11})], after=0, keep=True)
lines(4, 0.9)
table(["", "train acc %", "test acc %", "วิดีโอทายถูก (ช่วง)"],
      [["ก่อน augmentation (ตอนที่ 2 ครั้งที่ 1)", "", "", "        / 6"], ["หลัง augmentation (กรอกช่องขวาสุดของตอนที่ 3 ด้วย)", "", "", "        / 6"]],
      [7.0, 3.2, 3.2, 3.6], center_from=1)
question("4.2", "augmentation ที่ใส่ ช่วยหรือไม่ช่วย ดูจากตัวเลขไหน · สีแดงย้ายไปอยู่ที่ตัวของมากขึ้นไหม (ดูช่วงเดิมในตอนที่ 3) · ทำไม")
lines(3)

# ---------------------------------------------------------------- not sure
doc.add_paragraph().add_run().add_break(__import__("docx").enum.text.WD_BREAK.PAGE)
heading("ตอนที่ 5 · ไม่แน่ใจก็บอก")
question("5.1", ["แก้ ", ("my_decide", {"mono": True, "size": 11}), " ให้ตอบ \"ไม่แน่ใจ\" เมื่อคะแนนสูงสุดต่ำกว่าเกณฑ์ แล้วกด Run (ไม่ต้องเทรนใหม่) · เขียนโค้ดที่ใช้"])
para([("def my_decide(probs):", {"mono": True, "size": 11})], after=0, keep=True)
lines(4, 0.9)
table(["เกณฑ์", "ช่วงเวลาในวิดีโอที่ AI ตอบ ไม่แน่ใจ", "ดีขึ้นหรือแย่ลง เพราะอะไร"],
      [["0.5", "", ""], ["0.7", "", ""], ["0.9", "", ""]], [2.0, 7.0, 8.0], row_h=1.1, center_from=0)
question("5.2", "ถ้าใช้กับสายพานคัดแยกขยะจริง ของที่ AI ไม่แน่ใจ จะส่งให้คนดูแทน · จะตั้งเกณฑ์เท่าไร เพราะอะไร (คิดถึงงานของคนที่ต้องดู กับของที่ถูกคัดผิด)")
lines(2)

# ---------------------------------------------------------------- summary
heading("ตอนที่ 6 · สรุป")
question("6.1", "ถ้าต้องใช้ AI ตัวนี้กับสายพานในโรงงานจริง จะเก็บ dataset เพิ่มอย่างไร อย่างน้อย 2 ข้อ (อ้างจากสิ่งที่ AI ดู ในตอนที่ 3)")
lines(3)
question("6.2", "วันนี้เข้าใจอะไร 1 เรื่อง และยังสงสัยอะไร 1 เรื่อง")
lines(2)

doc.save(OUT)
import zipfile
print("audit (thai runs without cs, latin runs with cs, longest unbroken Thai chunk):",
      audit(zipfile.ZipFile(OUT).read("word/document.xml")))
