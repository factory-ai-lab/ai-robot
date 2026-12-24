"""Figures for the theory slides of LAB6: equations (matplotlib mathtext, no LaTeX needed), gradient-descent
panels, and real MobileNetV3 feature maps of one dataset picture (ImageNet weights, the lab's starting model).
Run: python make_figures.py  -> assets/eq_*.png, assets/gd_*.png, assets/fm_*.png"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

A = Path(__file__).parent / "assets"
INK, ORANGE, MUTED, RED, BLUE = "#1F2328", "#E8650A", "#5F6670", "#D7333A", "#1F7AD1"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.family"] = "STIXGeneral"

EQS = {   # typeset by real LaTeX (pdflatex + amsmath), ink colour of the slides, one highlight colour
    "neuron": r"y = f\Bigl(\,\sum_{i} w_i\,x_i + b\Bigr)",
    "rule": r"w \;\leftarrow\; w + \eta\,(t - y)\,x",
    "binary": r"13 = 1\cdot 8 + 1\cdot 4 + 0\cdot 2 + 1\cdot 1 = \mathbf{1101}_2",
    "chain": r"\frac{\partial L}{\partial w} = \frac{\partial L}{\partial y}\cdot\frac{\partial y}{\partial w}",
    "conv": r"o_{ij} = \sum_{m}\sum_{n} k_{mn}\, x_{i+m,\,j+n}",
    "softmax": r"p_c = \frac{e^{z_c}}{e^{z_1} + e^{z_2} + e^{z_3}}",
    "ce": r"L = -\log p_{\text{true}}",
    "gd": r"w \;\leftarrow\; w - {\color{hl}\eta}\,\frac{\partial L}{\partial w}",
    "alpha": r"\alpha_k = \frac{1}{7\times 7}\sum_{i,j}\frac{\partial y^{c}}{\partial A^{k}_{ij}}",
    "cam": r"\text{CAM} = \operatorname{ReLU}\Bigl(\sum_{k} \alpha_k\, A^{k}\Bigr)",
}
TEX = r"""\documentclass[border=2pt]{standalone}
\usepackage{amsmath}\usepackage{xcolor}
\definecolor{ink}{HTML}{1F2328}\definecolor{hl}{HTML}{C2410C}
\begin{document}\color{ink}$\displaystyle %s$\end{document}
"""


def equation(name, tex, scale=1500):
    """One equation as a transparent PNG; scale = dpi (all at the same dpi, so all have the same type size)."""
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        Path(d, "e.tex").write_text(TEX % tex)
        subprocess.run(["pdflatex", "-interaction=batchmode", "e.tex"], cwd=d, check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["pdftocairo", "-png", "-transp", "-singlefile", "-r", str(scale), str(Path(d, "e.pdf")), str(A / f"eq_{name}")],
                       check=True)


def neglog():
    p = np.linspace(0.02, 1, 200)
    fig, ax = plt.subplots(figsize=(3.6, 2.6))
    ax.plot(p, -np.log(p), color=ORANGE, lw=3)
    for x, c in ((0.79, OKGREEN), (0.17, RED)):
        ax.scatter([x], [-np.log(x)], s=90, color=c, zorder=3)
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 4)
    ax.set_xticks([0, 0.5, 1])
    ax.set_yticks([0, 2, 4])
    ax.tick_params(labelsize=14, colors=MUTED)
    ax.set_xlabel(r"$p_{\mathrm{true}}$", fontsize=20, color=INK)
    ax.set_ylabel("L", fontsize=20, color=INK)
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)
    fig.savefig(A / "neglog.png", dpi=200, transparent=True, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


def descent(name, eta, steps, w0=-2.6):
    w = np.linspace(-3.2, 3.2, 200)
    fig, ax = plt.subplots(figsize=(4.0, 3.0))
    ax.plot(w, w ** 2, color=MUTED, lw=2.5)
    xs = [w0]
    for _ in range(steps):
        xs.append(xs[-1] - eta * 2 * xs[-1])
    xs = np.clip(np.array(xs), -3.15, 3.15)
    ax.plot(xs, xs ** 2, color=ORANGE, lw=1.6, alpha=0.8)
    ax.scatter(xs, xs ** 2, s=55, color=ORANGE, zorder=3, edgecolor="white", linewidth=1)
    ax.scatter([xs[0]], [xs[0] ** 2], s=110, color=INK, zorder=4)
    ax.scatter([0], [0], s=160, marker="*", color=OKGREEN, zorder=4)
    ax.set_xlim(-3.3, 3.3)
    ax.set_ylim(-0.6, 10.8)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("w", fontsize=20, color=INK)
    ax.set_ylabel("loss", fontsize=20, color=INK)
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)
    for k in ("left", "bottom"):
        ax.spines[k].set_color(MUTED)
    fig.savefig(A / f"gd_{name}.png", dpi=200, transparent=True, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


OKGREEN = "#18935A"


def feature_maps(src="ds_can_0.jpg", prefix="fm", layers=(("l0", 0), ("l3", 2), ("l12", 12)), save_input=True):
    """Real activations of MobileNetV3-small (ImageNet weights) for one can picture of the dataset."""
    import cv2
    import torch
    import torchvision
    img = cv2.cvtColor(cv2.imread(str(A / src)), cv2.COLOR_BGR2RGB)
    h, w = img.shape[:2]
    s = min(h, w)
    img = cv2.resize(img[(h - s) // 2:(h - s) // 2 + s, (w - s) // 2:(w - s) // 2 + s], (224, 224))
    if save_input:
        cv2.imwrite(str(A / f"{prefix}_input.jpg"), cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
    net = torchvision.models.mobilenet_v3_small(weights=torchvision.models.MobileNet_V3_Small_Weights.DEFAULT).eval()
    x = (torch.from_numpy(img).float().permute(2, 0, 1)[None] / 255 - torch.tensor([0.485, 0.456, 0.406])[:, None, None]) \
        / torch.tensor([0.229, 0.224, 0.225])[:, None, None]
    outs = {}
    with torch.no_grad():
        for i, layer in enumerate(net.features):
            x = layer(x)
            outs[i] = x[0].numpy()
    for tag, layer in layers:
        n = 4
        a = outs[layer]
        flat = a.reshape(len(a), -1)
        # first layer: the channels that change most (edges; the top one is pixel noise); deeper: the ones that fire most
        pick = np.argsort(-flat.std(1))[1:n + 1] if layer == 0 else np.argsort(-flat.mean(1))[:n]
        for j, c in enumerate(pick):
            m = a[c]
            m = (m - m.min()) / (m.max() - m.min() + 1e-6)
            big = cv2.resize((m * 255).astype(np.uint8), (224, 224), interpolation=cv2.INTER_NEAREST)
            col = cv2.applyColorMap(big, cv2.COLORMAP_VIRIDIS)
            cv2.imwrite(str(A / f"{prefix}_{tag}_{j}.jpg"), col, [cv2.IMWRITE_JPEG_QUALITY, 92])
    print({k: v.shape for k, v in outs.items() if k in (0, 3, 12)})


if __name__ == "__main__":
    for k, v in EQS.items():
        equation(k, v)
    neglog()
    descent("small", 0.03, 14)
    descent("good", 0.25, 8)
    descent("big", 0.93, 9)
    feature_maps()
    feature_maps("cam_12s_in.jpg", "fmc", (("l12", 12),), save_input=False)   # the Grad-CAM slide's picture
    print("done")
