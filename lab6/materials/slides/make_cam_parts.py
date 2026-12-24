"""Pictures for the slide "how Grad-CAM computes", all from ONE trained model (the lab's own training,
LEARNING_RATE 0.001, 10 epochs) on the 12 s frame of the test video: the frame, the four maps of the last
layer that add the most to the answer, their weights alpha, and the Grad-CAM the same numbers give.
Usage: python make_cam_parts.py <empty work folder> assets/ [seed] (exits if the model answers the frame wrong) -> camx_in.jpg camx_map_<i>.jpg camx_heat.jpg camx_<t>s_in/heat.jpg camx.json"""
from pathlib import Path
import sys, time, os, json
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np, cv2, torch
import lab6_app as L
L.lio.open_camera = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no camera"))
work, out = sys.argv[1], os.path.abspath(sys.argv[2]); os.chdir(work)
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
torch.manual_seed(seed); np.random.seed(seed)
import random; random.seed(seed)
app = L.App(folder=work); app.show(); app.alive = False
app._run(); cfg = dict(app.cfg); cfg["LEARNING_RATE"] = 0.001; cfg["EPOCHS"] = 10
app.trainer.start(app._files(), list(app.classes), dict(app.fns), cfg, app.printed)
while app.trainer.busy:
    time.sleep(0.3)
print("test acc", app.trainer.result["test_acc"])
tr = app.trainer
cap = cv2.VideoCapture(os.path.join(work, "lab6_sample", "test_video.mp4"))
cap.set(1, 12 * 15); ok, fr = cap.read()
img = np.asarray(app.fns["my_preprocess"](cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
# the same steps as Trainer.cam, keeping the parts
net, size = tr.model, tr.image_size
a = (cv2.resize(np.ascontiguousarray(img, np.uint8), (size, size)).astype(np.float32) / 255.0 - tr.mean) / tr.std
x = torch.from_numpy(a).permute(2, 0, 1)[None].to(next(net.parameters()).device)
with torch.enable_grad():
    feats = net.features(x); feats.retain_grad()
    logits = net.classifier(torch.flatten(net.avgpool(feats), 1))
    k = int(logits.argmax(1))
    if tr.classes[k] != "paper":
        sys.exit(f"seed {seed}: answered {tr.classes[k]}, the frame is paper")
    net.zero_grad(set_to_none=True); logits[0, k].backward()
A = feats[0].detach().cpu().numpy()                     # 576 x 7 x 7
alpha = feats.grad[0].mean(dim=(1, 2)).cpu().numpy()    # 576
cam = np.maximum((alpha[:, None, None] * A).sum(0), 0)
ref, kk = tr.cam(img)
assert kk == k and np.allclose(cam / cam.max(), ref, atol=1e-4), "not the lab's Grad-CAM"
contrib = alpha * A.sum((1, 2))                         # how much each map adds to the sum
top = np.argsort(-contrib)[:4]
cv2.imwrite(os.path.join(out, "camx_in.jpg"), cv2.cvtColor(cv2.resize(img, (360, 360)), cv2.COLOR_RGB2BGR))
for i, c in enumerate(top):
    m = A[c] / (A[c].max() + 1e-9)
    big = cv2.resize((np.clip(m, 0, 1) * 255).astype(np.uint8), (360, 360), interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(os.path.join(out, f"camx_map_{i}.jpg"), cv2.applyColorMap(big, cv2.COLORMAP_VIRIDIS))
ov = L.heat_overlay(img, cam / cam.max())
cv2.imwrite(os.path.join(out, "camx_heat.jpg"), cv2.cvtColor(cv2.resize(ov, (360, 360)), cv2.COLOR_RGB2BGR))
p = torch.softmax(logits, 1)[0].detach().cpu().numpy()
info = {"seed": seed, "answer": tr.classes[k], "p": float(p[k]), "test_acc": app.trainer.result["test_acc"],
        "channels": [int(c) for c in top], "alpha": [float(alpha[c]) for c in top],
        "share_top4": float(contrib[top].sum() / contrib[contrib > 0].sum()), "positive_maps": int((contrib > 0).sum())}
# slide "AI looks where": the same model on more frames of the video
info["frames"] = {}
for t in (2, 8, 12, 25, 31):
    cap.set(1, t * 15); ok, f2 = cap.read()
    im = np.asarray(app.fns["my_preprocess"](cv2.cvtColor(f2, cv2.COLOR_BGR2RGB)))
    h, kt = tr.cam(im)
    cv2.imwrite(os.path.join(out, f"camx_{t}s_in.jpg"), cv2.cvtColor(cv2.resize(im, (360, 360)), cv2.COLOR_RGB2BGR))
    cv2.imwrite(os.path.join(out, f"camx_{t}s_heat.jpg"), cv2.cvtColor(cv2.resize(L.heat_overlay(im, h), (360, 360)), cv2.COLOR_RGB2BGR))
    info["frames"][str(t)] = tr.classes[kt]
json.dump(info, open(os.path.join(out, "camx.json"), "w"), indent=1)
print(info)
