"""Manufacturing Lab 2, LAB6: build a picture dataset from the camera and train a first AI (a classifier).

The screen (labkit): the guide and two files on the left (classes.txt, script.py), the camera on the right
with one button per class to take pictures into the dataset, and below the training log, its chart and the
test result. The students write Python in script.py:

    my_preprocess(image)  the picture the AI gets (used when training AND when answering)
    my_augment(image)     changes a training picture a little every epoch
    my_decide(probs)      the class probabilities -> the answer shown

Run (Ctrl+Enter) reads script.py again: the live preview and the answers use it at once.
เทรน trains MobileNetV3-small (torchvision, ImageNet weights) on the dataset, in a thread; the screen is
updated from the camera loop (Colab: the page calls _colab_frame for every picture; here: a thread).
"""
import contextlib
import html
import io
import json
import random
import shutil
import sys
import threading
import time
import unicodedata
import uuid
import zipfile
from pathlib import Path

import cv2
import ipywidgets as W
import numpy as np
from IPython.display import HTML, Javascript, display

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # labkit beside lab6/ (on Colab: in the same folder)
try:
    from labkit import ui, lab_io as lio
except ImportError:                                                  # Colab: the files were fetched flat
    import ui
    import lab_io as lio

LAB = "lab6"
TITLE = ("Manufacturing Lab 2", "LAB6 สอน AI คัดแยกขยะรีไซเคิล")
DATA = "lab6_data"                    # the dataset: lab6_data/<class>/<n>.jpg beside the notebook
AUTOSAVE = "lab6_autosave.json"
BROWSER_KEY = "manulab2_lab6_v2"      # classes.txt + script.py kept in the browser too (Colab hands out new machines)
MIN_PER_CLASS = 5
BURST = 10                            # pictures one press takes when ถ่ายรัว is on
BURST_GAP = 0.25                      # seconds between them
SAMPLE = "lab6_sample"                # pictures + a test video that come with the lab (no camera needed)
SAMPLE_ZIP = "lab6/sample.zip"        # in the repo; lab6_sample/ inside

CLASSES_TEMPLATE = """# ชื่อคลาส บรรทัดละ 1 ชื่อ (2 ถึง 5 คลาส) · หลัง # = หมายเหตุ ไม่ถูกใช้
# ตั้งชื่อสั้น ๆ ไม่มีเว้นวรรค · ภาพตัวอย่างมีให้ 3 คลาสนี้ (คัดแยกขยะรีไซเคิล)
bottle  # ขวดพลาสติก
can     # กระป๋อง
paper   # กระดาษ
"""

SCRIPT_TEMPLATE = '''import numpy as np
import cv2

# ---------- ตั้งค่าการเทรน (ลองปรับ แล้วกด เทรน ใหม่) ----------
IMAGE_SIZE = 224        # AI ดูภาพขนาด IMAGE_SIZE x IMAGE_SIZE
EPOCHS = 10             # ดูภาพทั้งชุดกี่รอบ
LEARNING_RATE = 0.001   # ก้าวของการเรียน: มากไป = ผลแกว่ง ไม่นิ่ง · น้อยไป = เรียนช้า
TEST_SPLIT = 0.2        # กันภาพไว้สอบกี่ส่วน (0.2 = 20%) AI ไม่เห็นภาพชุดนี้ตอนเรียน
BATCH_SIZE = 16         # เรียนทีละกี่ภาพ


def my_preprocess(image):
    """ภาพจากกล้อง (numpy RGB: สูง x กว้าง x 3) -> ภาพที่ส่งให้ AI
    ใช้ทั้งตอนเทรนและตอนทาย จึงทำเหมือนกันทั้งสองตอนเสมอ
    ภาพที่ได้แสดงที่มุมขวาบนของภาพสด (AI เห็น)"""
    h, w = image.shape[:2]
    s = min(h, w)                               # ตัดตรงกลางให้เป็นสี่เหลี่ยมจัตุรัส
    y, x = (h - s) // 2, (w - s) // 2
    image = image[y:y + s, x:x + s]
    return cv2.resize(image, (IMAGE_SIZE, IMAGE_SIZE))


def my_augment(image):
    """ใช้ตอนเทรนเท่านั้น: ทำให้ภาพต่างไปเล็กน้อยทุกรอบ AI จะได้ไม่จำภาพ แต่เรียนสิ่งที่สำคัญ
    ลองเพิ่ม: หมุน (cv2.rotate) · ปรับความสว่าง (image * 1.3) · เบลอ (cv2.GaussianBlur)"""
    if np.random.rand() < 0.5:
        image = cv2.flip(image, 1)              # กลับซ้าย-ขวา
    return image


def my_decide(probs):
    """probs = ความน่าจะเป็นของแต่ละคลาส เช่น {"bottle": 0.90, "can": 0.07, "paper": 0.03}  ->  คำตอบที่แสดง
    ตอนนี้ตอบคลาสที่คะแนนสูงสุดเสมอ แม้ไม่มั่นใจ"""
    best = max(probs, key=probs.get)
    return best
'''

GUIDE = """<div class="guide">
<h3>LAB6 · สอน AI ให้คัดแยกขยะรีไซเคิล</h3>
<p>Deep learning ไม่ได้เขียนกฎเอง แต่ให้ <b>ตัวอย่าง</b> (ภาพ + คำตอบ) แล้วให้คอมพิวเตอร์ปรับตัวเลขในโมเดลไปเรื่อย ๆ จนตอบถูก
วันนี้ 5 เรื่องที่ต้องเข้าใจ: <b>dataset</b> · <b>train / test</b> · <b>epoch กับ loss</b> · <b>augmentation</b> · <b>AI ดูตรงไหน</b></p>
<h3>1 · Dataset: ตัวอย่างที่ AI เรียน</h3>
<p>มีภาพให้แล้ว 3 คลาส คลาสละ 60 ภาพ: <code>bottle</code> ขวดพลาสติก · <code>can</code> กระป๋อง · <code>paper</code> กระดาษ (ชื่อคลาสอยู่ใน <code>classes.txt</code>)
ดูภาพในแท็บ <code>dataset</code> (คลิกภาพ = ลบ) · อยากเพิ่ม: กดปุ่มชื่อคลาสทางขวา = เก็บภาพจาก <b>กล้อง</b> หรือ <b>วิดีโอของฉัน</b> เข้าคลาสนั้น (วิดีโอทดสอบเก็บไม่ได้ เพราะใช้สอบ) · มุมขวาบนของภาพ = ภาพที่ AI เห็นจริง</p>
<h3>2 · Train / Test: เรียนชุดหนึ่ง สอบอีกชุด</h3>
<p>ภาพส่วนหนึ่ง (<code>TEST_SPLIT</code>) ถูกกันไว้ AI ไม่เคยเห็น · <b>train acc</b> = ทายภาพที่เรียนถูกกี่ % · <b>test acc</b> = ทายภาพที่ไม่เคยเห็นถูกกี่ %
ตัวที่บอกว่าใช้งานจริงได้คือ <b>test acc</b> · ถ้า train สูงแต่ test ต่ำ = AI <b>จำ</b> ภาพ ไม่ได้ <b>เข้าใจ</b> (overfitting)</p>
<h3>3 · Epoch, loss, learning rate</h3>
<p>กด <b>เทรน</b> แล้วดูกราฟด้านล่าง · 1 <b>epoch</b> = เรียนครบทุกภาพ 1 รอบ · <b>loss</b> = ผิดมากแค่ไหน ควรลดลงทุก epoch ·
<b>learning rate</b> = ปรับตัวเลขทีละมากหรือน้อย</p>
<h3>4 · Augmentation: ภาพเดิม แต่ไม่เหมือนเดิม</h3>
<p><code>my_augment</code> เปลี่ยนภาพเล็กน้อยทุก epoch (กลับด้าน หมุน แสง) AI ได้เห็นแบบใหม่ ๆ โดยไม่ต้องหาภาพเพิ่ม</p>
<h3>5 · ทายกับวิดีโอ และดูว่า AI ดูตรงไหน (Grad-CAM)</h3>
<p>กด <b>ทาย</b> ทางขวา · วิดีโอทดสอบมีขวด กระป๋อง กระดาษ ที่ AI <b>ไม่เคยเห็นตอนเรียน</b> ดูว่าทายถูกตอนไหน ผิดตอนไหน · <b>หยุดภาพ</b> / <b>±1 วิ</b> = ดูทีละช่วงให้ชัด ·
<b>วิดีโอของฉัน</b> = เล่นวิดีโอจากเครื่อง · <b>กล้อง</b> = ใช้กล้องแทน (ถ้ามี)</p>
<p>ติ๊ก <b>AI ดูตรงไหน</b> = ภาพมุมขวาบนระบายสี <b>แดง = ส่วนที่ทำให้ AI ตอบคำนั้นมาก</b> น้ำเงิน = แทบไม่มีผล
(Grad-CAM: ดูว่าถ้าส่วนไหนของภาพเปลี่ยน คะแนนของคำตอบจะเปลี่ยนมาก) · ภาพที่ทายผิดใต้กราฟก็มีภาพแบบนี้คู่กัน ·
AI ที่ตอบ <b>ถูก</b> แต่ดู <b>พื้นหลัง</b> ไม่ได้ดูตัวของ = เรียนทางลัด เจอพื้นหลังใหม่ก็ผิด</p>
<h3>ทดลอง (แก้ script.py แล้วกด เทรน · จดผลลงใบรายงาน)</h3>
<ol><li><b>Epoch กับ learning rate</b>: เทรนด้วย <code>EPOCHS</code> = 3 แล้ว 15 · <code>LEARNING_RATE</code> = 0.01, 0.001, 0.0001 ดูกราฟ loss แต่ละแบบ</li>
<li><b>Augmentation</b>: เพิ่มใน <code>my_augment</code> อย่างน้อย 2 แบบ เทรนใหม่ เทียบ train acc กับ test acc ก่อน/หลัง แล้วดูผลกับวิดีโอด้วยปุ่ม <b>ทาย</b></li>
<li><b>AI ดูตรงไหน</b>: ดูวิดีโอทั้งรอบ จดช่วงที่ AI ตอบถูกแต่ดูพื้นหลัง (หรือมือ) แทนตัวของ แล้วคิดว่าจะแก้ dataset หรือ augmentation อย่างไร</li>
<li><b>ไม่แน่ใจก็บอก</b>: ใน <code>my_decide</code> ถ้าคะแนนสูงสุดต่ำกว่า 0.7 ให้ตอบ <code>"ไม่แน่ใจ"</code> ดูว่าช่วงไหนของวิดีโอที่ AI ไม่แน่ใจ</li></ol>
<p>Run (Ctrl+Enter) = ใช้ script.py ใหม่กับภาพทันที (ไม่ต้องเทรนใหม่ ยกเว้นตัวเลขตั้งค่าการเทรนและ my_augment) · <code>print()</code> ได้ ผลขึ้นด้านล่าง</p>
<h3>ส่งงาน</h3>
<p>ใส่รหัสนักศึกษา กด <b>บันทึก</b> ได้ <code>lab6_รหัส.zip</code> (ภาพ, โค้ด, โมเดล) ใช้ต่อใน LAB7 · <b>เปิด</b> = ทำงานต่อจากไฟล์นี้</p>
<p class="muted">Colab: เปิดด้วย Chrome หรือ Edge · ขอ GPU T4 ให้เอง (GPU เต็ม = กด Connect without GPU) · ภาพและวิดีโอตัวอย่าง: คลิปจาก Pexels (Pexels License)</p>
</div>"""

STYLE = ui.STYLE.replace("</style>", """
.labkit .cap{border-top:1px solid var(--line);padding:6px 8px;flex:1 1 auto;overflow:auto}
.labkit .cap .row{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-bottom:4px}
.labkit .cap .lab{font-size:12px;color:var(--muted);min-width:54px}
.labkit .cap button.cls{font-family:'JetBrains Mono','Sarabun',monospace!important}
.labkit .answer{font-size:26px;font-weight:700;line-height:1.2;margin:2px 0 6px}
.labkit .pred{display:flex;gap:18px;align-items:center}
.labkit .pred .answer{margin:0;min-width:110px}
.labkit .pred .bars{flex:1;min-width:0}
.labkit .bars{font-family:'JetBrains Mono','Sarabun',monospace;font-size:12.5px}
.labkit .bars div{display:flex;align-items:center;gap:8px;line-height:20px}
.labkit .bars .nm{min-width:70px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.labkit .bars .bar{flex:1;height:8px;background:var(--line);border-radius:1px;overflow:hidden;max-width:220px}
.labkit .bars .bar i{display:block;height:100%;background:var(--accent)}
.labkit .dsv{height:100%;overflow:auto;padding:8px 10px}
.labkit .dsv h4{margin:8px 0 4px;font-size:13px}
.labkit .gal{grid-template-columns:repeat(auto-fill,minmax(78px,1fr))!important}
.labkit .shot .cap{display:none}
.labkit .chart img{max-width:100%;display:block}
.labkit table.cm{border-collapse:collapse;font-family:'JetBrains Mono','Sarabun',monospace;font-size:12px;margin:4px 0}
.labkit table.cm td,.labkit table.cm th{border:1px solid var(--line);padding:2px 8px;text-align:center}
.labkit table.cm th{color:var(--muted);font-weight:400}
.labkit table.cm td.d{color:var(--good);font-weight:700}
.labkit .wrong{display:flex;gap:10px;flex-wrap:wrap}
.labkit .wrong .pair{display:flex;gap:2px}
.labkit .wrong figure{margin:0;font-size:11px;text-align:center;color:var(--muted)}
.labkit .wrong img{width:72px;height:72px;object-fit:cover;display:block;border:1px solid var(--bad)}
</style>""")


def parse_classes(text):
    """classes.txt -> (names, problems)."""
    names, problems = [], []
    for n, line in enumerate(text.split("\n"), 1):
        name = line.split("#", 1)[0].strip()
        if not name:
            continue
        if any(c in name for c in ' /\\:*?"<>|'):
            problems.append(f"classes.txt บรรทัด {n}: ชื่อคลาสห้ามมีเว้นวรรคหรือ / \\ : * ? \" < > |")
            continue
        if name in names:
            problems.append(f"classes.txt บรรทัด {n}: {name} ซ้ำ")
            continue
        names.append(name)
    if len(names) > 5:
        problems.append("classes.txt: ไม่เกิน 5 คลาส (ใช้ 5 คลาสแรก)")
        names = names[:5]
    return names, problems


def _safe(text):
    return "".join(ch if ch.isalnum() or unicodedata.category(ch).startswith("M") else "_" for ch in text)[:40]


def _thumb_b64(path, size=96):
    img = cv2.imread(str(path))
    if img is None:
        return ui.BLACK
    h, w = img.shape[:2]
    s = size / max(h, w)
    img = cv2.resize(img, (max(1, int(w * s)), max(1, int(h * s))))
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 70])
    import base64
    return base64.b64encode(buf.tobytes()).decode()


def heat_overlay(rgb, heat, alpha=0.45):
    """RGB picture + heat (0..1, any size) -> the picture with red = where the AI looked."""
    h, w = rgb.shape[:2]
    hm = cv2.resize(np.asarray(heat, np.float32), (w, h))
    col = cv2.cvtColor(cv2.applyColorMap(np.uint8(255 * np.clip(hm, 0, 1)), cv2.COLORMAP_JET), cv2.COLOR_BGR2RGB)
    return cv2.addWeighted(np.ascontiguousarray(rgb, np.uint8), 1 - alpha, col, alpha, 0)


def _rgb_b64(rgb, size=96):
    h, w = rgb.shape[:2]
    s = size / max(h, w)
    img = cv2.resize(np.ascontiguousarray(rgb, np.uint8), (max(1, int(w * s)), max(1, int(h * s))))
    import base64
    return base64.b64encode(ui.jpeg(img, 75)).decode()


class Trainer:
    """Trains in a thread; the screen reads .state, .log, .history and .result."""

    def __init__(self):
        self.state = "idle"          # idle, loading, training, done, stopped, error
        self.msg, self.error = "", ""
        self.history = []            # [{"epoch", "loss", "train_acc", "test_acc"}]
        self.cam_lock = threading.Lock()
        self.result = None           # {"cm", "classes", "wrong": [(path, true, pred, p, heat-map jpeg b64)], "n_train", "n_test"}
        self.model, self.classes, self.image_size = None, [], 224
        self.stop_flag = False
        self.version = 0             # +1 at every change, to know when the panel must be redrawn
        self.lock = threading.Lock()
        self.device = None

    @property
    def busy(self):
        return self.state in ("loading", "training")

    def _set(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)
        self.version += 1

    def start(self, files, classes, fns, cfg, printed):
        if self.busy:
            return
        self.stop_flag = False
        self._set(state="loading", msg="เตรียมภาพ…", error="", history=[], result=None)
        threading.Thread(target=self._run, args=(files, classes, fns, cfg, printed), daemon=True).start()

    def stop(self):
        if self.busy and not self.stop_flag:
            self.stop_flag = True
            self._set(msg="กำลังหยุด · รอ epoch นี้จบ…")

    def _run(self, files, classes, fns, cfg, printed):
        try:
            self._train(files, classes, fns, cfg)
        except Exception as e:
            self._set(state="error", error=ui.err_text(e), msg="")

    def _train(self, files, classes, fns, cfg):
        import torch
        import torch.nn as nn
        import torchvision
        dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.device = dev
        size = int(cfg["IMAGE_SIZE"])
        # split each class on its own: the same share of every class goes to the test set
        rng = random.Random(0)
        train, test = [], []
        for ci, c in enumerate(classes):
            fs = sorted(files[c])
            rng.shuffle(fs)
            k = int(round(len(fs) * float(cfg["TEST_SPLIT"])))
            if float(cfg["TEST_SPLIT"]) > 0 and len(fs) >= 4:
                k = max(1, k)
            test += [(f, ci) for f in fs[:k]]
            train += [(f, ci) for f in fs[k:]]

        def load(f):
            img = cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2RGB)
            out = fns["my_preprocess"](img)
            out = np.asarray(out)
            if out.ndim != 3 or out.shape[2] != 3:
                raise ValueError(f"my_preprocess ต้องคืนภาพสี (สูง x กว้าง x 3) แต่ได้ขนาด {out.shape}")
            return out

        def augment(x):
            if "my_augment" not in fns:
                return x
            out = fns["my_augment"](x.copy())
            if out is None:
                raise ValueError("my_augment ไม่ได้ return ภาพ (ลืมบรรทัด return image ?)")
            out = np.asarray(out)
            if out.ndim != 3 or out.shape[2] != 3:
                raise ValueError(f"my_augment ต้องคืนภาพสี (สูง x กว้าง x 3) แต่ได้ขนาด {out.shape}")
            return out

        X_train = [load(f) for f, _ in train]
        X_test = [load(f) for f, _ in test]
        mean = np.array([0.485, 0.456, 0.406], np.float32)
        std = np.array([0.229, 0.224, 0.225], np.float32)

        def to_tensor(imgs):
            a = np.stack([cv2.resize(np.ascontiguousarray(np.clip(i, 0, 255), np.uint8), (size, size)) for i in imgs]).astype(np.float32) / 255.0
            a = (a - mean) / std
            return torch.from_numpy(a).permute(0, 3, 1, 2)

        self._set(msg="โหลดโมเดลตั้งต้น MobileNetV3 (ครั้งแรกดาวน์โหลดราว 10 MB)…")
        weights = torchvision.models.MobileNet_V3_Small_Weights.DEFAULT
        net = torchvision.models.mobilenet_v3_small()
        # fetched quietly: the download line would land under the screen as loose text
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            net.load_state_dict(weights.get_state_dict(progress=False))
        net.classifier[3] = nn.Linear(net.classifier[3].in_features, len(classes))
        net = net.to(dev)
        opt = torch.optim.Adam(net.parameters(), lr=float(cfg["LEARNING_RATE"]))
        lossf = nn.CrossEntropyLoss()
        y_train = torch.tensor([c for _, c in train])
        y_test = torch.tensor([c for _, c in test])
        Xt = to_tensor(X_test).to(dev) if X_test else None
        epochs, bs = int(cfg["EPOCHS"]), max(1, int(cfg["BATCH_SIZE"]))
        self._set(state="training", msg=f"เทรน 0/{epochs}")

        def accuracy(X, y):
            if X is None or len(y) == 0:
                return None, None
            net.eval()
            with torch.no_grad():
                pred = torch.cat([net(X[i:i + 64]).argmax(1).cpu() for i in range(0, len(X), 64)])
            return float((pred == y).float().mean()), pred

        for ep in range(1, epochs + 1):
            if self.stop_flag:
                break
            aug = [augment(x) for x in X_train]
            Xa = to_tensor(aug)
            order = torch.randperm(len(Xa))
            net.train()
            total, correct, loss_sum = 0, 0, 0.0
            for i in range(0, len(order), bs):
                idx = order[i:i + bs]
                if len(idx) < 2 and net.training:      # BatchNorm needs two pictures
                    continue
                xb, yb = Xa[idx].to(dev), y_train[idx].to(dev)
                opt.zero_grad()
                out = net(xb)
                loss = lossf(out, yb)
                loss.backward()
                opt.step()
                loss_sum += loss.item() * len(idx)
                total += len(idx)
                correct += int((out.argmax(1) == yb).sum())
            test_acc, _ = accuracy(Xt, y_test)
            h = {"epoch": ep, "loss": loss_sum / max(total, 1), "train_acc": correct / max(total, 1), "test_acc": test_acc}
            with self.lock:
                self.history = self.history + [h]
            self._set(msg=f"เทรน {ep}/{epochs}")
        if self.stop_flag and not self.history:
            self._set(state="stopped", msg="หยุดก่อนเรียนจบ epoch แรก · ยังไม่มีโมเดลใหม่")
            return
        if self.stop_flag:
            self._set(msg=f"กำลังหยุด · สอบโมเดลที่ epoch {len(self.history)}…")
        net.eval()
        test_acc, pred = accuracy(Xt, y_test)
        n = len(classes)
        cm = [[0] * n for _ in range(n)]
        wrong = []
        if pred is not None:
            with torch.no_grad():
                probs = torch.cat([torch.softmax(net(Xt[i:i + 64]), 1).cpu() for i in range(0, len(Xt), 64)])
            for (f, t), p, pr in zip(test, pred.tolist(), probs):
                cm[t][p] += 1
        with self.lock:
            self.model, self.classes, self.image_size = net, list(classes), size
            self.mean, self.std = mean, std
        if pred is not None:
            for (f, t), p, pr, x in zip(test, pred.tolist(), probs, X_test):
                if p != t:
                    heat, _ = self.cam(x, p)
                    wrong.append((f, classes[t], classes[p], float(pr[p]), _rgb_b64(heat_overlay(x, heat))))
        self.result = {"cm": cm, "classes": list(classes), "wrong": wrong, "n_train": len(train), "n_test": len(test),
                       "test_acc": test_acc}
        if self.stop_flag:
            self._set(state="stopped", msg=f"หยุดที่ epoch {len(self.history)}")
        else:
            self._set(state="done", msg="เทรนเสร็จ")

    def predict(self, img):
        """img = what my_preprocess gave -> {class: probability}"""
        import torch
        with self.lock:
            net, classes, size = self.model, self.classes, self.image_size
        if net is None:
            return None
        a = cv2.resize(np.ascontiguousarray(img, np.uint8), (size, size)).astype(np.float32) / 255.0
        a = (a - self.mean) / self.std
        x = torch.from_numpy(a).permute(2, 0, 1)[None].to(next(net.parameters()).device)
        with torch.no_grad():
            p = torch.softmax(net(x), 1)[0].cpu().tolist()
        return dict(zip(classes, p))

    def cam(self, img, cls=None):
        """Grad-CAM: img = what my_preprocess gave -> (heat 0..1 over the picture, class index).
        cls = the class to explain (None = the one the model answers). Red = the part of the picture
        that pushed the model towards that class: the gradient of its score, averaged per channel of
        the last convolution, weights that channel's map."""
        import torch
        with self.lock:
            net, size = self.model, self.image_size
        if net is None:
            return None, None
        a = cv2.resize(np.ascontiguousarray(img, np.uint8), (size, size)).astype(np.float32) / 255.0
        a = (a - self.mean) / self.std
        x = torch.from_numpy(a).permute(2, 0, 1)[None].to(next(net.parameters()).device)
        with self.cam_lock, torch.enable_grad():  # one backward at a time: the gradients live on the model
            feats = net.features(x)
            feats.retain_grad()
            out = net.classifier(torch.flatten(net.avgpool(feats), 1))
            k = int(out.argmax(1)) if cls is None else int(cls)
            net.zero_grad(set_to_none=True)
            out[0, k].backward()
            w = feats.grad.mean(dim=(2, 3), keepdim=True)
            heat = torch.relu((w * feats).sum(1))[0].detach().cpu().numpy()
        net.zero_grad(set_to_none=True)
        heat = heat / heat.max() if heat.max() > 0 else heat
        return heat, k

    def save(self, path):
        import torch
        with self.lock:
            torch.save({"arch": "mobilenet_v3_small", "classes": self.classes, "image_size": self.image_size,
                        "state_dict": {k: v.cpu() for k, v in self.model.state_dict().items()}}, path)

    def load(self, path):
        import torch
        import torch.nn as nn
        import torchvision
        d = torch.load(path, map_location="cpu")
        net = torchvision.models.mobilenet_v3_small()
        net.classifier[3] = nn.Linear(net.classifier[3].in_features, len(d["classes"]))
        net.load_state_dict(d["state_dict"])
        net = net.to("cuda" if torch.cuda.is_available() else "cpu").eval()
        with self.lock:
            self.model, self.classes, self.image_size = net, d["classes"], d["image_size"]
            self.mean = np.array([0.485, 0.456, 0.406], np.float32)
            self.std = np.array([0.229, 0.224, 0.225], np.float32)
        self._set(state="done", msg="โหลดโมเดลจากไฟล์แล้ว")


TEST_VIDEO = "วิดีโอทดสอบ"


class VideoPlayer:
    """A video file played at its own speed, round and round: read() -> the picture of now (RGB)."""

    def __init__(self, path):
        self.path = str(path)
        self.cap = cv2.VideoCapture(self.path)
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 15
        if not self.cap.isOpened() or self.n <= 0:
            raise ValueError("อ่านไฟล์วิดีโอนี้ไม่ได้")
        self.t0, self.pos, self.last = time.time(), -1, None
        self.paused_at = None                     # time.time() when paused, else None
        self.lock = threading.Lock()              # OpenCV aborts when two threads read one file at once

    @property
    def paused(self):
        return self.paused_at is not None

    def toggle(self):
        with self.lock:
            if self.paused_at is None:
                self.paused_at = time.time()
            else:
                self.t0 += time.time() - self.paused_at
                self.paused_at = None

    def step(self, seconds):
        """Move by seconds (paused or not)."""
        with self.lock:
            self.t0 -= seconds

    def read(self):
        with self.lock:
            now = self.paused_at if self.paused_at is not None else time.time()
            k = int((now - self.t0) * self.fps) % self.n
            if k != self.pos:
                if k != self.pos + 1:
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, k)
                ok, fr = self.cap.read()
                if ok:
                    self.last, self.pos = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB), k
            return self.last

    def where(self):
        t, total = max(self.pos, 0) / self.fps, self.n / self.fps
        return f"{int(t) // 60}:{int(t) % 60:02d} / {int(total) // 60}:{int(total) % 60:02d}"

    def close(self):
        with self.lock:
            self.cap.release()


def ensure_sample(folder):
    """lab6_sample/ beside the notebook: from the repo's sample.zip (fetched once on Colab)."""
    folder = Path(folder)
    if (folder / SAMPLE / "test_video.mp4").exists():
        return folder / SAMPLE
    local = Path(__file__).resolve().parent / "sample.zip"
    if local.exists():
        src = local
    else:
        import urllib.request
        src = folder / "lab6_sample.zip"
        urllib.request.urlretrieve(ui.REPO_RAW + SAMPLE_ZIP, src)
    with zipfile.ZipFile(src) as z:
        z.extractall(folder)
    if src != local:
        src.unlink()
    return folder / SAMPLE




class App:
    def __init__(self, camera=None, folder="."):
        # kept in builtins: a re-run of the cell loads this module afresh, and the old screen must still stop
        import builtins
        old = getattr(builtins, "_lab6_current", None)
        if old is not None:
            try:
                old.close()
            except Exception:
                pass
        builtins._lab6_current = self
        self.folder = Path(folder)
        self.data = self.folder / DATA
        self.data.mkdir(exist_ok=True)
        self.colab = lio.ON_COLAB
        self.id = uuid.uuid4().hex[:8]
        self.alive = True
        self.cam, self.cam_state, self.cam_msg = None, "wait", ""
        self.last_img, self.last_time = None, 0.0
        self.mode = "collect"                     # collect | predict
        self.source = "video"                     # video | camera: no camera needed for the whole lab
        self.show_cam = True                      # ทาย: the heat map of where the AI looked
        self.player, self.video_name, self.sample = None, "", None
        self.fns, self.cfg, self.problems, self.printed = {}, {}, [], ui.Printed()
        self.classes, self.class_problems = [], []
        self.answer, self.probs, self.flash, self.flash_t = None, None, "", 0.0
        self.decide_err = ""
        self.burst_left, self.burst_class, self.burst_next = 0, None, 0.0
        self.deleted = []                         # (path, bytes) for เลิกทำ
        self.trainer = Trainer()
        self._last_panel, self._shown_version, self._ds_version, self._ds_shown = 0.0, -1, 0, -1
        import torch
        self.device = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
        saved = self._load_autosave()
        self.first = not saved
        self.sid = saved.get("sid", "")
        self.classes_text = saved.get("classes_text") or CLASSES_TEMPLATE
        self.script = saved.get("script") or SCRIPT_TEMPLATE
        self.camera_arg = camera
        try:
            self.sample = ensure_sample(self.folder)
            self._use_video(self.sample / "test_video.mp4", TEST_VIDEO)
            if not any(self.data.glob("*/*.jpg")):
                self._copy_sample()               # a new machine: the sample pictures are the dataset again
        except Exception as e:
            self.cam_msg = f"โหลดภาพตัวอย่างไม่ได้: {e}"
        model = self.data / "model.pt"
        if model.exists():
            try:
                self.trainer.load(model)
            except Exception:
                pass

    # ------------------------------------------------------------ saved work
    def _load_autosave(self):
        try:
            return json.loads((self.folder / AUTOSAVE).read_text())
        except Exception:
            pass
        try:
            from google.colab import output
            got = output.eval_js("(()=>{try{return localStorage.getItem(%s)||''}catch(e){return ''}})()"
                                 % json.dumps(BROWSER_KEY), timeout_sec=5)
            data = json.loads(got) if got else {}
            if isinstance(data, dict):
                return data
        except Exception:
            pass
        return {}

    def _autosave(self):
        data = json.dumps({"lab": LAB, "sid": self.sid_box.value, "classes_text": self.classes_area.value,
                           "script": self.script_area.value}, ensure_ascii=False, indent=1)
        try:
            (self.folder / AUTOSAVE).write_text(data)
        except Exception:
            pass
        if self.colab:
            try:
                with self.js_out:
                    self.js_out.clear_output()
                    display(Javascript("try{localStorage.setItem(%s,%s)}catch(e){}" % (json.dumps(BROWSER_KEY), json.dumps(data))))
            except Exception:
                pass

    # ------------------------------------------------------------ script.py and classes.txt
    def _run(self):
        """Read script.py again (Run / Ctrl+Enter)."""
        printed = ui.Printed()
        self.problems = []
        try:
            ns = {"np": np, "cv2": cv2, "print": printed.print, "__name__": "script"}
            exec(compile(self.script_area.value, "<script>", "exec"), ns)
        except Exception as e:
            self.problems.append("script.py  " + ui.err_text(e) + "  → แก้แล้วกด Run ใหม่")
            self.printed = printed
            self._autosave()
            self._panels(force=True)
            return False
        self.fns = {k: ns[k] for k in ("my_preprocess", "my_augment", "my_decide") if callable(ns.get(k))}
        for k in ("my_preprocess", "my_decide"):
            if k not in self.fns:
                self.problems.append(f"script.py ไม่มี def {k}")
        cfg = {"IMAGE_SIZE": 224, "EPOCHS": 10, "LEARNING_RATE": 0.001, "TEST_SPLIT": 0.2, "BATCH_SIZE": 16}
        for k in cfg:
            if k in ns:
                try:
                    cfg[k] = float(ns[k]) if k in ("LEARNING_RATE", "TEST_SPLIT") else int(ns[k])
                except Exception:
                    self.problems.append(f"script.py: {k} ต้องเป็นตัวเลข")
        if not 32 <= cfg["IMAGE_SIZE"] <= 512:
            self.problems.append("script.py: IMAGE_SIZE ควรอยู่ระหว่าง 32 ถึง 512")
            cfg["IMAGE_SIZE"] = min(512, max(32, cfg["IMAGE_SIZE"]))
        if not 0 <= cfg["TEST_SPLIT"] < 0.9:
            self.problems.append("script.py: TEST_SPLIT ต้องอยู่ระหว่าง 0 ถึง 0.9")
            cfg["TEST_SPLIT"] = 0.2
        cfg["EPOCHS"] = max(1, min(200, cfg["EPOCHS"]))
        self.cfg = cfg
        self.printed = printed
        self._autosave()
        self._panels(force=True)
        return "my_preprocess" in self.fns

    def _classes_changed(self, *_):
        names, problems = parse_classes(self.classes_area.value)
        self.class_problems = problems
        if names != self.classes:
            self.classes = names
            for c in names:
                (self.data / c).mkdir(exist_ok=True)
            self._build_capture_buttons()
            self._ds_version += 1
        self._autosave()
        self._panels(force=True)

    def _files(self):
        exts = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
        return {c: sorted(p for p in (self.data / c).glob("*") if p.suffix.lower() in exts) for c in self.classes}

    def _copy_sample(self):
        """The sample pictures into the dataset (only the ones not there yet). -> how many."""
        n = 0
        if self.sample is None:
            return 0
        for src in sorted((self.sample / "dataset").glob("*/*.jpg")):
            dst = self.data / src.parent.name / src.name
            if not dst.exists():
                dst.parent.mkdir(exist_ok=True)
                shutil.copyfile(src, dst)
                n += 1
        self._ds_version += 1
        return n

    def _use_video(self, path, name):
        player = VideoPlayer(path)
        if self.player is not None:
            self.player.close()
        self.player, self.video_name = player, name

    def _video_pause(self):
        if self.player is not None:
            self.player.toggle()
        self._update_video_buttons()
        self._panels(force=True)

    def _video_step(self, seconds):
        if self.player is not None:
            self.player.step(seconds)
        self._panels(force=True)

    def _update_video_buttons(self):
        if not hasattr(self, "vid_ctl"):
            return
        self.vid_ctl.layout.display = "" if self.source == "video" and self.player is not None else "none"
        paused = self.player is not None and self.player.paused
        self.pause_button.description = "เล่นต่อ" if paused else "หยุดภาพ"
        (self.pause_button.add_class if paused else self.pause_button.remove_class)("ic-play")
        (self.pause_button.remove_class if paused else self.pause_button.add_class)("ic-pause")

    def _set_source(self, src):
        if src == "camera" and not self.colab and self.cam is None:
            try:
                self.cam = lio.open_camera(self.camera_arg)
                self.cam_state, self.cam_msg = "ok", ""
            except Exception as e:
                self.cam_state = "off"
                self.file_msg.value = f'<span class="err">{ui.ic("circle-x")} เปิดกล้องไม่ได้: {html.escape(str(e))}</span>'
                return
        if src == "video" and self.player is None:
            self.file_msg.value = f'<span class="err">{ui.ic("circle-x")} ยังไม่มีวิดีโอ</span>'
            return
        if src == "video" and self.cam is not None and not self.colab:
            try:
                self.cam.close()
            except Exception:
                pass
            self.cam = None
        self.source = src
        self.last_img = None
        self._update_capture_counts()
        self._update_video_buttons()
        for k, b in self.source_buttons.items():
            (b.add_class if k == src else b.remove_class)("on")
        self._panels(force=True)

    def _video_upload(self, change):
        got = change["new"]
        if not got:
            return
        items = got if isinstance(got, (list, tuple)) else [dict(name=k, **v) for k, v in got.items()]
        it = items[0]
        path = self.data / f"my_video{Path(it['name']).suffix.lower() or '.mp4'}"
        path.write_bytes(bytes(it["content"]))
        try:
            self._use_video(path, it["name"])
            self._set_source("video")
            self._update_capture_counts()
            self.file_msg.value = f'<span class="ok">{ui.ic("circle-check")} เล่นวิดีโอ {html.escape(it["name"])}</span>'
        except Exception as e:
            self.file_msg.value = f'<span class="err">{ui.ic("circle-x")} {html.escape(it["name"])}: {html.escape(str(e))}</span>'
        try:
            self.video_up.value = () if isinstance(self.video_up.value, tuple) else {}
        except Exception:
            pass

    # ------------------------------------------------------------ the picture
    def _preprocessed(self, img):
        f = self.fns.get("my_preprocess")
        if f is None:
            return None
        try:
            out = np.asarray(f(img.copy()))
            if out.ndim != 3 or out.shape[2] != 3:
                raise ValueError(f"ต้องคืนภาพสี (สูง x กว้าง x 3) แต่ได้ขนาด {out.shape}")
            return np.ascontiguousarray(out.astype(np.uint8))
        except Exception as e:
            self._live_error("my_preprocess", e)
            return None

    def _live_error(self, name, e):
        msg = f"{name}  {ui.err_text(e)}"
        if msg not in self.problems:
            self.problems = [p for p in self.problems if not p.startswith(name)] + [msg]

    def _frame(self, img):
        """A new camera picture -> the picture with what goes over it (the AI's view, the answer)."""
        self.last_img, self.last_time = img, time.time()
        self._burst_step()
        drawn = img.copy()
        pre = self._preprocessed(img)
        show = pre
        big = False
        if pre is not None and self.mode == "predict" and self.show_cam and self.trainer.model is not None:
            try:                                  # where the AI looked for the class it answers
                heat, _ = self.trainer.cam(pre)
                if heat is not None:
                    show, big = heat_overlay(pre, heat), True
            except Exception as e:
                self._live_error("Grad-CAM", e)
        if pre is not None:                       # top right: what the AI sees
            h, w = img.shape[:2]
            s = max(48, int(w * 0.42) if big else w // 5)
            th = cv2.resize(show, (s, max(1, int(s * show.shape[0] / show.shape[1]))))
            th_h = min(th.shape[0], h - 8)
            drawn[4:4 + th_h, w - s - 4:w - 4] = th[:th_h]
            cv2.rectangle(drawn, (w - s - 5, 3), (w - 3, 5 + th_h), (255, 255, 255), 1)
        if self.mode == "predict" and pre is not None and self.trainer.model is not None:
            try:
                self.probs = self.trainer.predict(pre)
                if self.probs and "my_decide" in self.fns:
                    self.answer = self.fns["my_decide"](dict(self.probs))
                    self.decide_err = ""
                    self.problems = [p for p in self.problems if not p.startswith("my_decide")]
            except Exception as e:
                self.answer, self.decide_err = None, ui.err_text(e)
                self._live_error("my_decide", e)
        if time.time() - self.flash_t < 0.25:     # a picture was just taken: a white frame
            cv2.rectangle(drawn, (2, 2), (img.shape[1] - 3, img.shape[0] - 3), (255, 255, 255), 6)
        self._panels()
        return drawn

    def _local_loop(self):
        while self.alive:
            if self.source == "video" and self.player is not None:
                img = self.player.read()
                if img is not None:
                    self.image.value = ui.jpeg(self._frame(img))
                time.sleep(1 / 15)
                continue
            if self.cam is None:
                time.sleep(0.3)
                self._panels()
                continue
            try:
                img = self.cam.read()
                self.image.value = ui.jpeg(self._frame(img))
                self.cam_msg = ""
            except Exception:
                self.cam_msg = "กล้องหลุด"
                time.sleep(0.5)

    def _colab_frame(self, b64, sens, replies, cam, port, kind=""):
        import base64
        from IPython.display import JSON
        if not self.alive:
            return JSON(None)
        self.cam_state = cam
        if self.source == "video":
            img = self.player.read() if self.player is not None else None
            if img is None:
                self._panels()
                return JSON({"ovl": "", "snap": "", "mode": "live", "cmds": [], "msg": "ยังไม่มีวิดีโอ", "src": "pics", "pic": ""})
            pic = base64.b64encode(ui.jpeg(self._frame(img), 80)).decode()
            return JSON({"ovl": "", "snap": "", "mode": "live", "cmds": [], "msg": "", "src": "pics", "pic": pic})
        out, msg = "", ""
        if cam == "lost":
            msg = "กล้องหลุด — เสียบสายกลับ แล้วหน้าจอจะเปิดให้เอง"
        elif cam not in ("ok", "wait"):
            msg = (f"เปิดกล้องไม่ได้: {cam} — ถ้ามีกล่อง \"This cell is requesting browser permissions\" กด Accept "
                   "แล้วรันเซลล์นี้ใหม่ (เปิด Colab ด้วย Chrome หรือ Edge)")
        elif cam == "wait":
            msg = "กำลังเปิดกล้อง…"
        if b64:
            try:
                img = lio._jpeg_to_rgb(base64.b64decode(b64))
                out = ui.overlay_png(img, self._frame(img))
            except Exception as e:
                msg = f"แสดงภาพไม่ได้: {e}"
        else:
            self._panels()
        return JSON({"ovl": out, "snap": "", "mode": "live", "cmds": [], "msg": msg, "src": "camera", "pic": ""})

    # ------------------------------------------------------------ taking pictures
    def _test_video_on(self):
        return self.source == "video" and self.video_name == TEST_VIDEO

    def _take(self, c):
        if self._test_video_on():
            self.burst_left = 0
            self.file_msg.value = (f'<span class="err">{ui.ic("circle-x")} วิดีโอทดสอบใช้สอบ AI เท่านั้น ไม่เก็บเข้า dataset · '
                                   f'เก็บจาก <b>วิดีโอของฉัน</b> หรือ <b>กล้อง</b></span>')
            return False
        img = self.last_img
        if img is None or time.time() - self.last_time > 3:
            self.file_msg.value = f'<span class="err">{ui.ic("circle-x")} ยังไม่มีภาพ</span>'
            return False
        d = self.data / c
        d.mkdir(exist_ok=True)
        n = 1 + max([int(p.stem) for p in d.glob("*.jpg") if p.stem.isdigit()] + [0])
        cv2.imwrite(str(d / f"{n:04d}.jpg"), cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
        self.flash, self.flash_t = c, time.time()
        self._ds_version += 1
        return True

    def _press_class(self, c):
        if self.burst.value:
            self.burst_left, self.burst_class, self.burst_next = BURST, c, 0.0
        else:
            self._take(c)
        self._update_capture_counts()
        self._panels(force=True)

    def _burst_step(self):
        if self.burst_left > 0 and time.time() >= self.burst_next:
            if self._take(self.burst_class):
                self.burst_left -= 1
                self.burst_next = time.time() + BURST_GAP
            else:
                self.burst_left = 0
            self._update_capture_counts()

    def _sample_back(self):
        n = self._copy_sample()
        self._update_capture_counts()
        self.file_msg.value = (f'<span class="ok">{ui.ic("circle-check")} เพิ่มภาพตัวอย่าง {n} ภาพ</span>' if n else
                               f'<span class="ok">{ui.ic("circle-check")} ภาพตัวอย่างอยู่ใน dataset ครบแล้ว</span>')
        self._panels(force=True)

    def _update_capture_counts(self):
        files = self._files()
        test = self._test_video_on()
        for c, b in self.class_buttons.items():
            want = f"{c} ({len(files.get(c, []))})"
            if b.description != want:
                b.description = want
            if b.disabled != test:
                b.disabled = test
        if hasattr(self, "cap_label"):
            want = ([self.cap_note] if test else [self.cap_label] + list(self.class_buttons.values()))
            if list(self.cap_row.children) != want:
                self.cap_row.children = want

    def _build_capture_buttons(self):
        self.class_buttons = {}
        for c in self.classes:
            b = ui.button(c, icon="ic-snap")
            b.add_class("cls")
            b.on_click(lambda _, c=c: self._press_class(c))
            self.class_buttons[c] = b
        if hasattr(self, "cap_row"):
            self.cap_label = ui.html_box('<span class="lab">ถ่ายเข้า</span>')
            self.cap_note = ui.html_box('<span class="muted">วิดีโอทดสอบใช้สอบ AI ไม่เก็บเข้า dataset · '
                                        'เก็บภาพได้จาก <b>กล้อง</b> หรือ <b>วิดีโอของฉัน</b></span>')
            self.cap_row.children = [self.cap_label] + list(self.class_buttons.values())
            self.up_class.options = self.classes or [""]
        self._update_capture_counts()

    def _upload(self, change):
        got = change["new"]
        items = list(got) if isinstance(got, (list, tuple)) else list(got.values())
        c = self.up_class.value
        if not items or not c:
            return
        n_ok = 0
        for it in items:
            data = np.frombuffer(bytes(it["content"]), np.uint8)
            img = cv2.imdecode(data, cv2.IMREAD_COLOR)
            if img is None:
                continue
            d = self.data / c
            n = 1 + max([int(p.stem) for p in d.glob("*.jpg") if p.stem.isdigit()] + [0])
            cv2.imwrite(str(d / f"{n:04d}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
            n_ok += 1
        try:
            self.uploader.value = ()
        except Exception:
            pass
        self.file_msg.value = f'<span class="ok">{ui.ic("check")} เพิ่ม {n_ok} ภาพเข้า {html.escape(c)}</span>'
        self._ds_version += 1
        self._update_capture_counts()
        self._panels(force=True)

    def _delete(self, change):
        key = change["new"].split(":")[0]
        if not key:
            return
        p = (self.data / key).resolve()
        if self.data.resolve() in p.parents and p.exists():
            self.deleted.append((p, p.read_bytes()))
            p.unlink()
            self._ds_version += 1
            self._update_capture_counts()
            self._panels(force=True)

    def _undo(self, _=None):
        if self.deleted:
            p, data = self.deleted.pop()
            p.write_bytes(data)
            self._ds_version += 1
            self._update_capture_counts()
            self._panels(force=True)

    # ------------------------------------------------------------ train
    def _train(self):
        if self.trainer.busy:
            return
        if "ยังไม่มีโมเดล" in self.file_msg.value:
            self.file_msg.value = ""
        if not self._run():
            return
        problems = []
        files = self._files()
        if len(self.classes) < 2:
            problems.append("classes.txt ต้องมีอย่างน้อย 2 คลาส")
        for c in self.classes:
            if len(files.get(c, [])) < MIN_PER_CLASS:
                problems.append(f"คลาส {c} มี {len(files.get(c, []))} ภาพ ต้องมีอย่างน้อย {MIN_PER_CLASS} (แนะนำ 20 ขึ้นไป)")
        if problems:
            self.problems += problems
            self._panels(force=True)
            return
        self.trainer.start(files, list(self.classes), dict(self.fns), dict(self.cfg), self.printed)
        self._panels(force=True)

    def _set_mode(self, m):
        if m == "predict" and self.trainer.model is None:
            self.file_msg.value = f'<span class="err">{ui.ic("circle-x")} ยังไม่มีโมเดล กด เทรน ก่อน</span>'
            return
        if "ยังไม่มีโมเดล" in self.file_msg.value:
            self.file_msg.value = ""
        self.mode = m
        for k, b in self.mode_buttons.items():
            (b.add_class if k == m else b.remove_class)("on")
        self.cap_box.layout.display = "" if m == "collect" else "none"
        self.result_box.layout.display = "" if m == "predict" else "none"
        self.answer, self.probs = None, None
        self._panels(force=True)

    # ------------------------------------------------------------ panels
    def _chart(self):
        h = self.trainer.history
        if not h:
            return ""
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        dark = False
        fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.3), dpi=90)
        ep = [r["epoch"] for r in h]
        ax[0].plot(ep, [r["loss"] for r in h], "o-", color="#d9480f", ms=3)
        ax[0].set_title("loss", fontsize=9)
        ax[1].plot(ep, [r["train_acc"] * 100 for r in h], "o-", color="#1971c2", ms=3, label="train acc")
        if h[0]["test_acc"] is not None:
            ax[1].plot(ep, [r["test_acc"] * 100 for r in h], "s-", color="#2f9e44", ms=3, label="test acc")
        ax[1].set_ylim(0, 102)
        ax[1].set_title("accuracy %", fontsize=9)
        ax[1].legend(fontsize=7, loc="lower right")
        for a in ax:
            a.set_xlabel("epoch", fontsize=8)
            a.tick_params(labelsize=7)
            a.grid(alpha=.3)
        fig.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", facecolor="white" if not dark else "#1f1f1f")
        plt.close(fig)
        import base64
        return f'<div class="chart"><img src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"></div>'

    def _train_panel(self):
        t = self.trainer
        parts = []
        if t.state == "error":
            parts.append(f'<div class="errline">{ui.ic("circle-x")} เทรนไม่สำเร็จ: {html.escape(t.error)}</div>')
        if t.history:
            last = t.history[-1]
            ta = "–" if last["test_acc"] is None else f'{last["test_acc"] * 100:.0f}%'
            first = f' (epoch 1: {t.history[0]["loss"]:.3f})' if len(t.history) > 1 else ""
            parts.append(f'<div class="k">epoch {last["epoch"]} · loss {last["loss"]:.3f}{first} · train acc '
                         f'{last["train_acc"] * 100:.0f}% · <b>test acc {ta}</b></div>')
            parts.append(self._chart())
        r = t.result
        if r and not t.busy:
            cls = r["classes"]
            head = "".join(f"<th>{html.escape(c)}</th>" for c in cls)
            rows = "".join("<tr><th>" + html.escape(cls[i]) + "</th>" +
                           "".join(f'<td class="{"d" if i == j else ""}">{v}</td>' for j, v in enumerate(row)) + "</tr>"
                           for i, row in enumerate(r["cm"]))
            parts.append(f'<div class="ptitle" style="padding-top:6px">ผลสอบ {r["n_test"]} ภาพที่กันไว้ (แถว = คำตอบจริง, คอลัมน์ = AI ทาย)</div>'
                         f'<table class="cm"><tr><th></th>{head}</tr>{rows}</table>')
            if r["wrong"]:
                figs = "".join(f'<figure><span class="pair"><img src="data:image/jpeg;base64,{_thumb_b64(f)}">'
                               f'<img src="data:image/jpeg;base64,{cam}"></span>'
                               f'{html.escape(tc)}→{html.escape(pc)} {p:.2f}</figure>' for f, tc, pc, p, cam in r["wrong"][:12])
                parts.append(f'<div class="ptitle">ภาพที่ทายผิด (จริง→ทาย ความมั่นใจ) · ภาพขวา = AI ดูตรงไหน ถึงตอบแบบนั้น (แดง = ดูมาก)</div>'
                             f'<div class="wrong">{figs}</div>')
            elif r["n_test"]:
                parts.append(f'<div class="ok">{ui.ic("circle-check")} ทายภาพที่กันไว้ถูกทุกภาพ</div>')
        if t.state == "stopped" and not t.busy:
            parts.insert(0, f'<div class="noteline">{ui.ic("triangle-alert")} {html.escape(t.msg)}</div>')
        if not parts and t.busy:
            parts.append(f'<span class="muted">{ui.ic("loader-circle", "spin")} {html.escape(t.msg)}</span>')
        if not parts:
            n = sum(len(v) for v in self._files().values())
            parts.append(f'<span class="muted">มีภาพ {n} ภาพ · เก็บภาพให้ครบทุกคลาส แล้วกด เทรน</span>')
        return "".join(parts)

    def _dataset_view(self):
        files = self._files()
        out = []
        for c in self.classes:
            fs = files.get(c, [])
            shots = "".join(f'<div class="shot" data-i="{html.escape(c)}/{f.name}" title="คลิก = ลบ">'
                            f'<img src="data:image/jpeg;base64,{_thumb_b64(f)}"></div>' for f in fs[-60:])
            more = f'<div class="muted">แสดง 60 ภาพล่าสุดจาก {len(fs)}</div>' if len(fs) > 60 else ""
            out.append(f'<h4>{html.escape(c)} · {len(fs)} ภาพ</h4>{more}<div class="gal">{shots or "<span class=muted>ยังไม่มีภาพ</span>"}</div>')
        return '<div class="dsv">' + ("".join(out) or '<span class="muted">ตั้งชื่อคลาสใน classes.txt ก่อน</span>') + "</div>"

    def _panels(self, force=False):
        now = time.time()
        if not force and now - self._last_panel < 0.4:
            return
        self._last_panel = now
        t = self.trainer
        problems = self.class_problems + self.problems
        err = "".join(f'<div class="errline">{ui.ic("circle-x")} {html.escape(p)}</div>' for p in problems)
        if self.cam_msg and (not self.colab or self.cam_msg.startswith("โหลดภาพตัวอย่าง")):
            err += f'<div class="noteline">{ui.ic("triangle-alert")} {html.escape(self.cam_msg)}</div>'
        if force or t.version != self._shown_version:
            self._shown_version = t.version
            self.train_out.value = self._train_panel()
        printed = list(self.printed.lines)
        pr = ('<div class="ptitle" style="padding-top:6px">print</div><div class="printed">'
              + html.escape("\n".join(printed[-12:])) + "</div>") if printed else ""
        if err + pr != self.output.value:
            self.output.value = err + pr
        if self._ds_version != self._ds_shown and self.ds_tab_open:
            self._ds_shown = self._ds_version
            self.ds_view.value = self._dataset_view()
        # the answer
        if self.mode == "predict":
            if self.probs:
                bars = "".join(f'<div><span class="nm">{html.escape(c)}</span><span class="bar"><i style="width:{p * 100:.0f}%"></i></span>'
                               f'<b>{p:.2f}</b></div>' for c, p in sorted(self.probs.items(), key=lambda x: -x[1]))
                ans = html.escape(str(self.answer)) if self.answer is not None else "–"
                if self.decide_err:
                    ans = (f'<span class="err">my_decide ผิด</span></div><div class="errline" style="max-width:260px">'
                           f'{html.escape(self.decide_err)}')
                v = (f'<div class="pred"><div><div class="ptitle">AI ตอบ (my_decide)</div><div class="answer">{ans}</div></div>'
                     f'<div class="bars">{bars}</div></div>')
            else:
                v = '<span class="muted">วางชิ้นงานหน้ากล้อง</span>'
            if v != self.result_html.value:
                self.result_html.value = v
        # status bar
        if t.busy:
            state = ui.ic("loader-circle", "spin") + " " + html.escape(t.msg)
        elif self.burst_left:
            state = ui.ic("camera") + f" ถ่ายรัว เหลือ {self.burst_left} ภาพ"
        elif self.mode == "predict":
            state = ui.ic("circle-check") + " ทายจากภาพสด"
        else:
            state = ui.ic("camera") + " เก็บภาพ"
        n = sum(len(v) for v in self._files().values()) if force or now - getattr(self, "_nt", 0) > 2 else getattr(self, "_n", 0)
        self._n, self._nt = n, now if force or now - getattr(self, "_nt", 0) > 2 else getattr(self, "_nt", 0)
        bad = bool(problems)
        status = (f'<div class="statusbar{" bad" if bad else ""}"><span>{state}</span>'
                  + (f'<span>{ui.ic("circle-x")} {len(problems)} ปัญหา</span>' if bad else "")
                  + f'<span>{"AI: GPU" if self.device != "CPU" else "AI: CPU (ช้า)"}</span>'
                  + f'<span class="r">dataset {n} ภาพ · {len(self.classes)} คลาส</span></div>')
        if status != self.statusbar.value:
            self.statusbar.value = status
        busy = t.busy
        if self.train_button.disabled != busy:
            self.train_button.disabled = busy
            (self.train_button.add_class if busy else self.train_button.remove_class)("busy")
            self.stop_button.layout.display = "" if busy else "none"
        chips = self._chips()
        if chips != self.chips.value:
            self.chips.value = chips

    def _chips(self):
        if self.source == "video":
            where = self.player.where() if self.player is not None else ""
            cam = f'<span title="{html.escape(self.video_name)}"><i class="dot on"></i>{where}</span>'
        else:
            cs = self.cam_state if self.colab else ("ok" if self.cam else "off")
            cls = "on" if cs == "ok" else ("wait" if cs == "wait" else "off")
            cam = f'<span><i class="dot {cls}"></i>{"กล้อง" if cs in ("ok", "wait") else "ไม่มีกล้อง"}</span>'
        ai = f'<span title="{html.escape(self.device)}"><i class="dot {"on" if self.device != "CPU" else "wait"}"></i>{"GPU" if self.device != "CPU" else "CPU"}</span>'
        model = f'<span><i class="dot {"on" if self.trainer.model is not None else "off"}"></i>{"มีโมเดล" if self.trainer.model is not None else "ยังไม่ได้เทรน"}</span>'
        return f'<div class="chips">{cam}{ai}{model}</div>'

    # ------------------------------------------------------------ save / open
    def _save(self, _=None):
        sid = self.sid_box.value.strip()
        if not sid:
            self.file_msg.value = '<span class="err">ใส่รหัสนักศึกษาก่อน</span>'
            return
        path = self.folder / f"lab6_{_safe(sid) or 'work'}.zip"
        meta = {"lab": LAB, "sid": sid, "saved": time.strftime("%Y-%m-%d %H:%M:%S"),
                "history": self.trainer.history,
                "test_acc": (self.trainer.result or {}).get("test_acc")}
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            top = path.stem + "/"
            z.writestr(top + "classes.txt", self.classes_area.value)
            z.writestr(top + "script.py", self.script_area.value)
            z.writestr(top + "result.json", json.dumps(meta, ensure_ascii=False, indent=1))
            for c, fs in self._files().items():
                for f in fs:
                    z.write(f, top + f"dataset/{c}/{f.name}")
            if self.trainer.model is not None:
                tmp = self.folder / "_model.pt"
                self.trainer.save(tmp)
                z.write(tmp, top + "model.pt")
                tmp.unlink()
        self._autosave()
        self.file_msg.value = f'<span class="ok">{ui.ic("check")} {path.name} ({path.stat().st_size / 1e6:.1f} MB)</span>'
        try:
            from google.colab import files
            files.download(str(path))
        except Exception:
            self.file_msg.value += ' <span class="muted">(อยู่ในโฟลเดอร์เดียวกับ notebook)</span>'

    def _open(self, change):
        got = change["new"]
        item = got[0] if isinstance(got, (list, tuple)) else next(iter(got.values()), None)
        if not item:
            return
        try:
            self.opener.value = ()
        except Exception:
            pass
        try:
            z = zipfile.ZipFile(io.BytesIO(bytes(item["content"])))
            names = z.namelist()
            top = names[0].split("/")[0] + "/" if names and "/" in names[0] else ""
            classes_text = z.read(top + "classes.txt").decode("utf-8")
            script = z.read(top + "script.py").decode("utf-8")
        except Exception:
            self.file_msg.value = f'<span class="err">{ui.ic("circle-x")} ไฟล์นี้ไม่ใช่ไฟล์ที่ปุ่ม “บันทึก” ทำไว้</span>'
            return
        shutil.rmtree(self.data, ignore_errors=True)
        self.data.mkdir()
        n = 0
        for name in names:
            rel = name[len(top):]
            if rel.startswith("dataset/") and not name.endswith("/"):
                parts = rel.split("/")
                if len(parts) == 3 and ".." not in parts:
                    (self.data / parts[1]).mkdir(exist_ok=True)
                    (self.data / parts[1] / parts[2]).write_bytes(z.read(name))
                    n += 1
        if top + "model.pt" in names:
            (self.data / "model.pt").write_bytes(z.read(top + "model.pt"))
            try:
                self.trainer.load(self.data / "model.pt")
            except Exception as e:
                self.problems.append(f"โหลดโมเดลไม่ได้: {e}")
        try:
            meta = json.loads(z.read(top + "result.json"))
            self.sid_box.value = meta.get("sid", self.sid_box.value)
        except Exception:
            pass
        self.classes = []
        self.classes_area.value = classes_text
        self.script_area.value = script
        self._classes_changed()
        self._run()
        self.file_msg.value = f'<span class="ok">{ui.ic("check")} เปิดไฟล์แล้ว ({n} ภาพ)</span>'

    # ------------------------------------------------------------ screen
    def show(self):
        run = ui.button("Run", primary=False)
        run.add_class("run-btn")
        run.tooltip = "Ctrl+Enter: อ่าน script.py ใหม่"
        run.on_click(lambda _: self._run())
        self.train_button = ui.button("เทรน", primary=True)
        self.train_button.add_class("ic-train")
        self.train_button.on_click(lambda _: self._train())
        self.stop_button = ui.button("หยุด", icon="ic-stop")
        self.stop_button.layout.display = "none"      # only while training
        self.stop_button.on_click(lambda _: self.trainer.stop())
        self.sid_box = W.Text(value=self.sid, placeholder="รหัสนักศึกษา", layout=W.Layout(width="140px"))
        self.sid_box.observe(lambda _: self._autosave(), "value")
        save = ui.button("บันทึก", icon="ic-save")
        save.on_click(self._save)
        open_box, self.opener = ui.picker("เปิด", ".zip")
        self.opener.observe(self._open, "value")
        self.file_msg = ui.html_box()
        title = W.HBox([ui.html_box(ui.header(*TITLE)), W.HBox(layout=W.Layout(flex="1")), self.sid_box, save, open_box,
                        run, self.stop_button, self.train_button], layout=W.Layout(align_items="center", grid_gap="8px"))
        title.add_class("titlebar")

        # left: guide, files, dataset
        self.classes_area = self._code(self.classes_text)
        self.script_area = self._code(self.script, "python")
        guide = ui.html_box(GUIDE)
        guide.layout = W.Layout(width="100%", height=f"{ui.EDITOR_H}px")
        self.ds_view = ui.html_box()
        self.ds_view.layout = W.Layout(width="100%", height=f"{ui.EDITOR_H}px")
        jump = W.Text()
        jump.add_class("jump")
        jump.observe(self._delete, "value")
        files = {"วิธีทำ": guide, "classes.txt": self.classes_area, "script.py": self.script_area, "dataset": self.ds_view}
        tab_buttons = {}
        self.ds_tab_open = False

        def open_file(name):
            for n, b in tab_buttons.items():
                files[n].layout.display = "flex" if n == name else "none"
                (b.add_class if n == name else b.remove_class)("on")
            self.ds_tab_open = name == "dataset"
            undo.layout.display = "" if name == "dataset" else "none"
            reset.layout.display = "" if name == "script.py" else "none"
            if self.ds_tab_open:
                self._ds_shown = -1
                self._panels(force=True)

        for name in files:
            b = W.Button(description=name, layout=W.Layout(width="auto"))
            b.on_click(lambda _, n=name: open_file(n))
            tab_buttons[name] = b
        undo = ui.button("เลิกลบ", icon="ic-reset")
        undo.tooltip = "เอาภาพที่ลบล่าสุดกลับมา"
        undo.on_click(self._undo)
        reset = ui.button("โค้ดตั้งต้น", icon="ic-reset")
        reset.tooltip = "ใส่ script.py ตั้งต้นกลับ"
        yes, no = ui.button("ใส่โค้ดตั้งต้น", primary=True), ui.button("ยกเลิก")
        ask = W.VBox([ui.html_box('<div class="ask-t">ใส่ script.py ตั้งต้นกลับ?</div>'
                                  '<div class="ask-d">โค้ดที่แก้ไว้ใน script.py จะหายไป (ภาพและ classes.txt ไม่เปลี่ยน)<br>'
                                  'ถ้าอยากเก็บไว้ กด <b>บันทึก</b> ก่อน</div>'),
                      W.HBox([no, yes], layout=W.Layout(justify_content="flex-end", grid_gap="8px"))],
                     layout=W.Layout(display="none"))
        ask.add_class("ask")

        def do_reset(_):
            ask.layout.display = "none"
            self.script_area.value = SCRIPT_TEMPLATE
            self._run()

        reset.on_click(lambda _: (open_file("script.py"), setattr(ask.layout, "display", "flex")))
        yes.on_click(do_reset)
        no.on_click(lambda _: setattr(ask.layout, "display", "none"))
        tool = W.HBox([undo, reset])
        tool.add_class("tool")
        bar = W.HBox(list(tab_buttons.values()) + [W.HBox(layout=W.Layout(flex="1")), tool])
        bar.add_class("tabs")
        editor = W.VBox([bar, guide, self.classes_area, self.script_area, self.ds_view, ask, jump],
                        layout=W.Layout(flex="1 1 0", height=f"{ui.EDITOR_H + 35}px"))
        editor.add_class("pane")
        open_file("วิธีทำ" if self.first else "script.py")

        # right: the camera, the class buttons / the answer
        self.chips = ui.html_box(self._chips())
        self.mode_buttons = {"collect": ui.button("เก็บภาพ"), "predict": ui.button("ทาย")}
        for m, b in self.mode_buttons.items():
            b.on_click(lambda _, m=m: self._set_mode(m))
        self.mode_buttons["collect"].add_class("on")
        seg = W.HBox(list(self.mode_buttons.values()))
        seg.add_class("seg")
        self.source_buttons = {"video": ui.button("วิดีโอ"), "camera": ui.button("กล้อง")}
        for k, b in self.source_buttons.items():
            b.on_click(lambda _, k=k: self._set_source(k))
        self.source_buttons["video"].add_class("on")
        src_seg = W.HBox(list(self.source_buttons.values()))
        src_seg.add_class("seg")
        self.back_button = ui.button("-1 วิ", icon="ic-prev")
        self.pause_button = ui.button("หยุดภาพ", icon="ic-pause")
        self.fwd_button = ui.button("+1 วิ", icon="ic-next")
        self.back_button.on_click(lambda _: self._video_step(-1))
        self.fwd_button.on_click(lambda _: self._video_step(1))
        self.pause_button.on_click(lambda _: self._video_pause())
        self.vid_ctl = W.HBox([self.back_button, self.pause_button, self.fwd_button])
        self.vid_ctl.add_class("seg")
        vbar = W.HBox([self.chips, W.HBox(layout=W.Layout(flex="1")), src_seg, seg], layout=W.Layout(grid_gap="6px"))
        vbar.add_class("viewbar")
        if self.colab:
            live = ui.html_box(f'<div class="live" data-id="{self.id}"><div class="half"><div class="vb"><video></video><img class="pic" alt=""><img class="ovl" alt=""></div></div>'
                               f'<img class="snap" alt="" src="data:image/jpeg;base64,{ui.BLACK}"><div class="live-msg">กำลังเปิดกล้อง…</div>'
                               f'<button class="live-port" style="display:none"></button>'
                               f'<button class="live-cam" style="display:none">สลับกล้อง</button></div>')
            live.layout = W.Layout(height=f"{ui.LIVE_H}px", flex="none")
            live = W.Box([live])
            live.add_class("livebox")
        else:
            self.image = W.Image(format="jpeg", layout=W.Layout(max_height=f"{ui.LIVE_H}px", max_width="100%"))
            live = W.Box([self.image], layout=W.Layout(height=f"{ui.LIVE_H}px", justify_content="center", align_items="center"))
            live.add_class("live")
        self.cap_row = W.HBox([])
        self.cap_row.add_class("row")
        self.burst = W.Checkbox(value=False, description=f"ถ่ายรัว ({BURST} ภาพ)", indent=False, layout=W.Layout(width="auto"))
        self.up_class = W.Dropdown(options=[""], layout=W.Layout(width="110px"))
        up_box, self.uploader = ui.picker("อัปโหลดภาพ", "image/*", multiple=True)
        self.uploader.observe(self._upload, "value")
        vid_box, self.video_up = ui.picker("วิดีโอของฉัน", "video/*")
        self.video_up.observe(self._video_upload, "value")
        sample_b = ui.button("ภาพตัวอย่าง", icon="ic-pic")
        sample_b.on_click(lambda _: self._sample_back())
        row2 = W.HBox([ui.html_box('<span class="lab">ตัวเลือก</span>'), self.burst, sample_b, vid_box])
        row3 = W.HBox([ui.html_box('<span class="lab">จากเครื่อง</span>'), self.up_class, up_box])
        for r in (row2, row3):
            r.add_class("row")
        self.cap_box = W.VBox([self.cap_row, row2, row3])
        self.cap_box.add_class("cap")
        self.result_html = ui.html_box()
        self.cam_switch = W.Checkbox(value=True, description="AI ดูตรงไหน (Grad-CAM)", indent=False, layout=W.Layout(width="auto"))
        self.cam_switch.observe(lambda ch: setattr(self, "show_cam", bool(ch["new"])), "value")
        cam_row = W.HBox([ui.html_box('<span class="lab">แสดง</span>'), self.cam_switch, W.HBox(layout=W.Layout(flex="1")), self.vid_ctl])
        cam_row.add_class("row")
        self.result_box = W.VBox([cam_row, self.result_html])
        self.result_box.add_class("cap")
        self.result_box.layout.display = "none"
        side = W.VBox([vbar, live, self.cap_box, self.result_box], layout=W.Layout(flex="1 1 0", height=f"{ui.EDITOR_H + 35}px"))
        side.add_class("pane")
        side.add_class("side")
        main = W.HBox([editor, side])
        main.add_class("mainrow")

        self.train_out = ui.html_box()
        self.output = ui.html_box()
        out = W.VBox([self.file_msg, self.output, self.train_out])
        out.add_class("panel")
        self.statusbar = ui.html_box('<div class="statusbar">พร้อม</div>')
        self.js_out = W.Output(layout=W.Layout(display="none"))
        root = W.VBox([ui.html_box(STYLE), title, main, out, self.statusbar, self.js_out])
        root.add_class("labkit")
        display(root)
        display(HTML(ui.EDITOR_JS))
        self.classes_area.observe(self._classes_changed, "value")
        self._build_capture_buttons()
        self._classes_changed()
        self._run()
        if self.colab:
            from google.colab import output
            output.register_callback("labkit.frame." + self.id, self._colab_frame)
            display(HTML(ui.COLAB_JS % {"id": self.id, "keys": "[]", "serial": "false", "lazy": "true"}))
        else:
            threading.Thread(target=self._local_loop, daemon=True).start()
        self._panels(force=True)

    @staticmethod
    def _code(text, lang="text"):
        area = W.Textarea(value=text, layout=W.Layout(width="100%", height=f"{ui.EDITOR_H}px"))
        area.add_class("labkit-code")
        area.add_class(f"lang-{lang}")
        return area

    def close(self):
        self.alive = False
        self.trainer.stop()
        if self.cam is not None:
            try:
                self.cam.close()
            except Exception:
                pass
        if self.player is not None:
            self.player.close()


def start(**kw):
    """The notebook's one cell: app = lab6_app.start()"""
    app = App(**kw)
    app.show()
    return app
