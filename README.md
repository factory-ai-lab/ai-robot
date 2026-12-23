# Manufacturing Laboratory 2 · AI labs

วิชา Manufacturing Laboratory 2 ชั้นปีที่ 3 ภาคเรียนที่ 2/2569 · LAB6–LAB9 ปัญญาประดิษฐ์ · ทุกแลปทำบน Google Colab

เปิดลิงก์ของแลป → กด ▶ ที่เซลล์เดียวของ notebook → ได้หน้าจอแบบ editor: ซ้ายมีแท็บ **วิธีทำ** กับไฟล์ที่ต้องเขียน (`script.py`) · ขวาคือภาพสดจากกล้อง · ล่างคือผล
เขียน Python แล้วกด **Run** (Ctrl+Enter) ดูผลทันที

| แลป | เรื่อง | เปิด |
|---|---|---|
| LAB6 | สอน AI ให้แยกภาพ ด้วยภาพที่เราถ่ายเอง (dataset · train/test · epoch กับ loss · augmentation) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/factory-ai-lab/ai-robot/blob/main/lab6/lab6.ipynb) |
| LAB7 | Deep Classification | เร็ว ๆ นี้ |
| LAB8 | Deep Detection | เร็ว ๆ นี้ |
| LAB9 | นำโมเดล AI ไปใช้ร่วมกับ I/O | เร็ว ๆ นี้ |

## ก่อนเริ่ม

- เปิด Colab ด้วย **Chrome หรือ Edge**
- **Runtime ▸ Change runtime type ▸ T4 GPU**
- ครั้งแรก Colab ถามสิทธิ์ใช้กล้อง: กด **Accept** แล้วรันเซลล์ใหม่
- เครื่องมีหลายกล้อง: ปุ่ม **สลับกล้อง** มุมขวาบนของภาพสด

## ส่งงาน

ใส่รหัสนักศึกษา กด **บันทึก** ได้ไฟล์ `labN_รหัส.zip` (โค้ด ภาพ และโมเดล) ส่งตามที่อาจารย์บอก ไฟล์ของ LAB6 ใช้ต่อใน LAB7 · ปุ่ม **เปิด** = ทำงานต่อจากไฟล์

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
- โมเดลตั้งต้น MobileNetV3-Small จาก [torchvision](https://github.com/pytorch/vision) (BSD 3-Clause) น้ำหนักฝึกบน ImageNet
- ไอคอน [Lucide](https://lucide.dev) (ISC) · ฟอนต์ Sarabun และ JetBrains Mono จาก Google Fonts (OFL)
