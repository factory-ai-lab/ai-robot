# Manufacturing Laboratory 2 · AI labs

วิชา Manufacturing Laboratory 2 ชั้นปีที่ 3 ภาคเรียนที่ 2/2569 · LAB6–LAB9 ปัญญาประดิษฐ์ · ทุกแลปทำบน Google Colab

เปิดลิงก์ของแลป → กด ▶ ที่เซลล์เดียวของ notebook → ได้หน้าจอแบบ editor: ซ้ายมีแท็บ **วิธีทำ** กับไฟล์ที่ต้องเขียน (`script.py`) · ขวาคือวิดีโอทดสอบ (หรือกล้อง ถ้ามี) · ล่างคือผล
เขียน Python แล้วกด **Run** (Ctrl+Enter) ดูผลทันที

| แลป | เรื่อง | เปิด | เอกสาร |
|---|---|---|---|
| LAB6 | สอน AI ให้คัดแยกขยะรีไซเคิล: ขวด กระป๋อง กระดาษ (dataset · train/test · epoch กับ loss · augmentation) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/factory-ai-lab/ai-robot/blob/main/lab6/lab6.ipynb) | สไลด์ [PDF](lab6/materials/slides/LAB6_slides.pdf) · [PowerPoint](lab6/materials/slides/LAB6_slides.pptx)<br>ใบรายงาน [PDF](lab6/materials/report/LAB6_report.pdf) |
| LAB7 | Deep Classification | เร็ว ๆ นี้ | |
| LAB8 | Deep Detection | เร็ว ๆ นี้ | |
| LAB9 | นำโมเดล AI ไปใช้ร่วมกับ I/O | เร็ว ๆ นี้ | |

## ก่อนเริ่ม

- เปิด Colab ด้วย **Chrome หรือ Edge**
- กด ▶ ที่เซลล์ "เริ่ม" ครั้งเดียว ไม่ต้องตั้ง runtime เอง: notebook ขอ GPU T4 ให้แล้ว · ถ้า GPU เต็ม กด **Connect without GPU** ทำได้ครบ แค่เทรนช้าลง
- ไม่ต้องมีกล้อง: LAB6 มีภาพให้เทรนและวิดีโอให้ทดสอบ (`lab6/sample.zip`)
- อยากใช้กล้อง: กด **กล้อง** ทางขวา · ครั้งแรก Colab ถามสิทธิ์ กด **Accept** แล้วรันเซลล์ใหม่ · หลายกล้อง: ปุ่ม **สลับกล้อง**

## ส่งงาน

ใส่รหัสนักศึกษา กด **บันทึก** ได้ไฟล์ `รหัส_LABN.zip` เช่น `65010123_LAB6.zip` (โค้ด ภาพ และโมเดล) ส่งตามที่อาจารย์บอก ไฟล์ของ LAB6 ใช้ต่อใน LAB7 · ปุ่ม **เปิด** = ทำงานต่อจากไฟล์

## โครงของ repo

| | |
|---|---|
| `labkit/ui.py` | หน้าจอที่ทุกแลปใช้ร่วมกัน (สี ไอคอน editor และกล้องบน Colab) |
| `labkit/lab_io.py` | กล้องและ Arduino จาก notebook ทั้งบน Colab และเครื่องตัวเอง |
| `labN/labN.ipynb` | notebook ของแลป (เซลล์เดียว) |
| `labN/labN_app.py` | หน้าจอและงานของแลปนั้น |

บนเครื่องตัวเอง: `pip install torch torchvision opencv-python ipywidgets matplotlib jupyterlab` แล้วเปิด `labN/labN.ipynb` ด้วย JupyterLab (ใช้ไฟล์ในโฟลเดอร์นี้ ไม่โหลดจาก GitHub)

## ที่มาและสัญญาอนุญาต

- หน้าจอและโค้ดกล้องดัดแปลงจากชุดเครื่องมือ SIITec Hackathon 2569
- สไลด์ ใบรายงาน (PDF) และโพสต์ Classroom ของ LAB6 อยู่ใน `lab6/materials/` ภาพบุคคลในสไลด์มาจาก Wikimedia Commons ที่มาและสัญญาอนุญาตอยู่ใน `lab6/materials/CREDITS.md`
- ภาพและวิดีโอตัวอย่างของ LAB6: เฟรมจากคลิปบน Pexels ([Pexels License](https://www.pexels.com/license/)) รายชื่อคลิปอยู่ใน `lab6_sample/CREDITS.md` ใน `lab6/sample.zip`
- โมเดลตั้งต้น MobileNetV3-Small จาก [torchvision](https://github.com/pytorch/vision) (BSD 3-Clause) น้ำหนักฝึกบน ImageNet
- ไอคอน [Lucide](https://lucide.dev) (ISC) · ฟอนต์ Sarabun และ JetBrains Mono จาก Google Fonts (OFL)
