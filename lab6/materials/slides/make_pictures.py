"""Pictures for the slides from a real training run: loss of three learning rates (loss.json), dataset and
augmentation samples, Grad-CAM on video frames. Usage: python make_pictures.py <empty work folder> assets/"""
from pathlib import Path
import sys, time, os, json
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np, cv2
import lab6_app as L
L.lio.open_camera = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no camera"))
work, out = sys.argv[1], sys.argv[2]; os.chdir(work)
app = L.App(folder=work); app.show(); app.alive = False
def train(lr, ep=10):
    app._run(); files = app._files(); cfg = dict(app.cfg); cfg["LEARNING_RATE"] = lr; cfg["EPOCHS"] = ep
    app.trainer.start(files, list(app.classes), dict(app.fns), cfg, app.printed)
    while app.trainer.busy: time.sleep(0.3)
    return [round(h["loss"], 4) for h in app.trainer.history], app.trainer.result["test_acc"]
hist = {}
for lr in (0.01, 0.0001, 0.001):          # 0.001 last: the model left for Grad-CAM
    hist[str(lr)] = train(lr); print(lr, hist[str(lr)])
json.dump(hist, open(os.path.join(out, "loss.json"), "w"))
# dataset samples
ds = os.path.join(work, "lab6_sample", "dataset")
for c in ("bottle", "can", "paper"):
    fs = sorted(os.listdir(os.path.join(ds, c)))
    for i, f in enumerate(fs[::20][:3]):
        im = cv2.imread(os.path.join(ds, c, f)); h, w = im.shape[:2]; s = min(h, w)
        im = im[(h-s)//2:(h-s)//2+s, (w-s)//2:(w-s)//2+s]
        cv2.imwrite(os.path.join(out, f"ds_{c}_{i}.jpg"), cv2.resize(im, (360, 360)))
# augmentation of one bottle picture
im = cv2.imread(os.path.join(out, "ds_bottle_0.jpg"))
cv2.imwrite(os.path.join(out, "aug_0.jpg"), im)
cv2.imwrite(os.path.join(out, "aug_flip.jpg"), cv2.flip(im, 1))
M = cv2.getRotationMatrix2D((180, 180), 20, 1.15); cv2.imwrite(os.path.join(out, "aug_rot.jpg"), cv2.warpAffine(im, M, (360, 360), borderMode=cv2.BORDER_REFLECT))
cv2.imwrite(os.path.join(out, "aug_dark.jpg"), cv2.convertScaleAbs(im, alpha=0.55, beta=0))
# Grad-CAM on video frames
cap = cv2.VideoCapture(os.path.join(work, "lab6_sample", "test_video.mp4"))
names = [c for c in app.classes]
for t in (2, 8, 12, 25, 31):
    cap.set(1, int(t * 15)); ok, fr = cap.read(); rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
    img = app.fns["my_preprocess"](rgb)
    heat, k = app.trainer.cam(img)
    ov = L.heat_overlay(np.asarray(img), heat)
    cv2.imwrite(os.path.join(out, f"cam_{t}s_in.jpg"), cv2.cvtColor(cv2.resize(np.asarray(img), (360, 360)), cv2.COLOR_RGB2BGR))
    cv2.imwrite(os.path.join(out, f"cam_{t}s_heat.jpg"), cv2.cvtColor(cv2.resize(ov, (360, 360)), cv2.COLOR_RGB2BGR))
    print("t", t, "answer", app.trainer.classes[k] if hasattr(app.trainer, "classes") else k)
