"""labkit: the screen every lab of this repo shares (ipywidgets in a notebook, Colab or your own computer).

The parts come from the SIITec Hackathon 2569 screen: VS Code-like colours that follow the light/dark theme,
an editor with Python colours (a highlighted copy under a see-through textarea, nothing to download),
Lucide icons, and on Colab a camera loop in the page that hands each picture to Python
(google.colab.kernel.invokeFunction) and draws what Python sends back over the live picture.
A lab builds its own screen from these (see lab6/lab6_app.py).
"""
import base64
import collections
import html
import os
import traceback
import urllib.parse
import urllib.request
from pathlib import Path

import cv2
import ipywidgets as W
import numpy as np

# where Colab fetches the repo's files from (lab notebooks set LAB_REPO_RAW before importing, if it moved)
REPO_RAW = os.environ.get("LAB_REPO_RAW", "https://raw.githubusercontent.com/factory-ai-lab/ai-robot/main/")
EDITOR_H = 400        # height of a file in the editor, px: the screen fits a 1366 x 768 laptop under Colab's bars
LIVE_H = 260          # height of the camera picture, px

ICONS = {  # Lucide line icons (lucide.dev, ISC licence, see below): the inside of each 24x24 SVG
    "play": '<polygon points="6 3 20 12 6 21 6 3"/>',
    "pause": '<rect x="14" y="4" width="4" height="16" rx="1"/> <rect x="6" y="4" width="4" height="16" rx="1"/>',
    "camera": '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/> <circle cx="12" cy="13" r="3"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "x": '<path d="M18 6 6 18"/> <path d="m6 6 12 12"/>',
    "triangle-alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/> <path d="M12 9v4"/> <path d="M12 17h.01"/>',
    "layout-grid": '<rect width="7" height="7" x="3" y="3" rx="1"/><rect width="7" height="7" x="14" y="3" rx="1"/>'
                   '<rect width="7" height="7" x="14" y="14" rx="1"/><rect width="7" height="7" x="3" y="14" rx="1"/>',
    "image": '<rect width="18" height="18" x="3" y="3" rx="2" ry="2"/><circle cx="9" cy="9" r="2"/>'
             '<path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/>',
    "loader-circle": '<path d="M21 12a9 9 0 1 1-6.219-8.56"/>',
    "arrow-up": '<path d="m5 12 7-7 7 7"/> <path d="M12 19V5"/>',
    "arrow-down": '<path d="M12 5v14"/> <path d="m19 12-7 7-7-7"/>',
    "save": '<path d="M15.2 3a2 2 0 0 1 1.4.6l3.8 3.8a2 2 0 0 1 .6 1.4V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/> <path d="M17 21v-7a1 1 0 0 0-1-1H8a1 1 0 0 0-1 1v7"/> <path d="M7 3v4a1 1 0 0 0 1 1h7"/>',
    "folder-open": '<path d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2"/>',
    "rotate-ccw": '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/> <path d="M3 3v5h5"/>',
    "circle-check": '<circle cx="12" cy="12" r="10"/> <path d="m9 12 2 2 4-4"/>',
    "circle-x": '<circle cx="12" cy="12" r="10"/> <path d="m15 9-6 6"/> <path d="m9 9 6 6"/>',
    "circle-help": '<circle cx="12" cy="12" r="10"/> <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/> <path d="M12 17h.01"/>',
    "chevron-left": '<path d="m15 18-6-6 6-6"/>',
    "chevron-right": '<path d="m9 18 6-6-6-6"/>',
}
# Lucide ISC licence: Copyright (c) for portions of Lucide are held by Cole Bemis 2013-2022 as part of
# Feather (MIT). All other copyright (c) for Lucide are held by Lucide Contributors 2022. Permission to use,
# copy, modify, and/or distribute this software for any purpose with or without fee is hereby granted,
# provided that the above copyright notice and this permission notice appear in all copies.
# THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH REGARD TO THIS SOFTWARE.
ICONS.update({
    "square": '<rect width="14" height="14" x="5" y="5" rx="1"/>',
    "send": '<path d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/> <path d="m21.854 2.147-10.94 10.939"/>',
    "bell": '<path d="M10.268 21a2 2 0 0 0 3.464 0"/> <path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/>',
    "usb": '<circle cx="10" cy="7" r="1"/> <circle cx="4" cy="20" r="1"/> <path d="M4.7 19.3 19 5"/> <path d="m21 3-3 1 2 2Z"/> <path d="M9.26 7.68 5 12l2 5"/> <path d="m10 14 5 2 3.5-3.5"/> <path d="m18 12 1-1 1 1-1 1Z"/>',
})

def svg(name, size=14):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


def ic(name, cls=""):
    """An icon inline with text."""
    return f'<span class="ic {cls}">{svg(name)}</span>'


def _icon_css(cls, name):
    """CSS that puts an icon before a button's text (buttons hold plain text only)."""
    uri = urllib.parse.quote(svg(name).replace("currentColor", "black"))
    return (f".labkit .{cls}::before{{content:'';display:inline-block;width:14px;height:14px;margin-right:6px;"
            f"vertical-align:-2px;background:currentColor;-webkit-mask:url(\"data:image/svg+xml,{uri}\") center/contain no-repeat;"
            f"mask:url(\"data:image/svg+xml,{uri}\") center/contain no-repeat}}")



STYLE = """<style>
@import url('https://fonts.googleapis.com/css2?family=Sarabun:wght@400;600;700&family=JetBrains+Mono:wght@400;600&display=swap');
.labkit{--bg:#ffffff;--side:#f8f8f8;--bar:#f8f8f8;--tab:#f8f8f8;--line:#e5e5e5;--ink:#3b3b3b;--muted:#767676;
  --field:#ffffff;--fieldline:#cecece;--accent:#005fb8;--on-accent:#ffffff;--hover:#e8e8e8;--sel:#add6ff;
  --status:#005fb8;--status-bad:#c72e0f;--glow:rgba(0,0,0,.10);--good:#388a34;--bad:#c72e0f;--warn:#8a6a00;--gutter:#6e7681}
@media (prefers-color-scheme: dark){.labkit{--bg:#1f1f1f;--side:#181818;--bar:#181818;--tab:#181818;--line:#2b2b2b;--ink:#cccccc;
  --muted:#9d9d9d;--field:#313131;--fieldline:#3c3c3c;--accent:#0078d4;--on-accent:#ffffff;--hover:#2a2d2e;--sel:#264f78;
  --status:#0078d4;--status-bad:#c72e0f;--glow:rgba(255,255,255,.35);--good:#89d185;--bad:#f48771;--warn:#cca700;--gutter:#6e7681}}
.labkit{color:var(--ink);background:var(--bg);border:1px solid var(--line);box-sizing:border-box;width:100%;
  font-family:'Sarabun',system-ui,sans-serif;font-size:14px;line-height:1.45;
  --jp-widgets-color:var(--ink);--jp-widgets-label-color:var(--ink);--jp-widgets-input-color:var(--ink);
  --jp-widgets-input-background-color:var(--field);--jp-widgets-input-border-color:var(--fieldline);
  --jp-widgets-input-focus-border-color:var(--accent);--jp-widgets-font-size:14px;--jp-layout-color1:var(--bg);--jp-border-color1:var(--line)}
.labkit *{font-family:inherit;box-sizing:border-box}
.labkit .widget-label,.labkit label{color:var(--ink)!important}
.labkit input[type=text],.labkit select{background:var(--field)!important;color:var(--ink)!important;
  border:1px solid var(--fieldline)!important;border-radius:2px!important;font-size:13px!important;height:26px!important}
.labkit input:focus,.labkit select:focus,.labkit textarea:focus{outline:1px solid var(--accent)!important;outline-offset:-1px;border-color:var(--accent)!important}
.labkit button,.labkit .jupyter-button{border-radius:2px!important;font-weight:400!important;border:1px solid var(--fieldline)!important;
  background:transparent!important;color:var(--ink)!important;height:26px!important;line-height:24px!important;padding:0 10px!important;
  box-shadow:none!important;font-size:13px!important}
.labkit button:hover{background:var(--hover)!important}
.labkit button.primary{background:var(--accent)!important;color:var(--on-accent)!important;border-color:var(--accent)!important}
.labkit button.primary:hover{filter:brightness(1.1)}
/* title bar */
.labkit .titlebar{background:var(--bar);border-bottom:1px solid var(--line);padding:6px 10px}
.labkit .hdr{display:flex;align-items:center;gap:8px}
.labkit .logo{height:36px;display:flex;align-items:center;padding:0 4px}
.labkit .logo img{height:32px;display:block;filter:drop-shadow(0 0 2px var(--glow))}
.labkit .logo.txt{font-weight:700;font-size:11px;color:var(--muted)}
.labkit .t1{font-weight:600} .labkit .t2{color:var(--muted)}
.labkit .score{font-family:'JetBrains Mono','Sarabun',monospace;font-size:20px;font-weight:600;color:var(--ink);line-height:1}
.labkit .k{font-size:12px;color:var(--muted)}
/* panes */
.labkit .pane{min-width:0;overflow:hidden}
.labkit .side{background:var(--side);border-left:1px solid var(--line)}
.labkit .tabs{background:var(--tab);border-bottom:1px solid var(--line);height:35px;flex:none!important;align-items:stretch!important}
.labkit .tabs button{height:35px!important;line-height:33px!important;border:none!important;border-right:1px solid var(--line)!important;
  border-top:1px solid transparent!important;padding:0 14px!important;color:var(--muted)!important;font-family:'JetBrains Mono','Sarabun',monospace!important;font-size:12.5px!important}
.labkit .tabs button.on{background:var(--bg)!important;color:var(--ink)!important;border-top-color:var(--accent)!important}
.labkit .tabs .grow{flex:1}
.labkit .pane{position:relative}
.labkit .ask{position:absolute;left:50%;top:90px;transform:translateX(-50%);width:380px;max-width:90%;z-index:5;
  background:var(--bg);border:1px solid var(--fieldline);border-radius:4px;padding:14px 16px 12px;box-shadow:0 6px 24px rgba(0,0,0,.35);gap:10px}
.labkit .ask .ask-t{font-weight:600;font-size:14.5px;margin-bottom:4px}
.labkit .ask .ask-d{font-size:13px;color:var(--muted);line-height:1.55}
.labkit .tabs .tool{display:flex;align-items:center;gap:6px;padding:0 8px}
.labkit .labkit-code{width:100%;flex:none!important}
.labkit .labkit-code > textarea{font-family:'JetBrains Mono','Sarabun',ui-monospace,monospace!important;font-size:13px!important;line-height:19px!important;
  background:var(--bg)!important;color:var(--ink)!important;border:none!important;border-radius:0!important;padding:6px 10px!important;
  tab-size:4;white-space:pre;overflow:auto;resize:none;height:100%!important}
.labkit .labkit-code > textarea::selection{background:var(--sel)}
.labkit .gutter{font-family:'JetBrains Mono','Sarabun',monospace;font-size:13px;line-height:19px;color:var(--gutter);text-align:right;
  padding:6px 8px 0 10px;white-space:pre;overflow:hidden;user-select:none;min-width:44px;flex:none;background:var(--bg)}
.labkit .viewbar{padding:4px 8px;border-bottom:1px solid var(--line);min-height:35px;flex:none!important;align-items:center;flex-wrap:wrap;row-gap:4px}
.labkit .view{overflow:auto;padding:8px}
.labkit .seg button{border-radius:0!important;margin:0!important}
.labkit .seg button+button{border-left:none!important}
.labkit .seg button.on{background:var(--accent)!important;color:var(--on-accent)!important;border-color:var(--accent)!important}
.labkit .guide{height:100%;overflow:auto;padding:10px 18px 18px;font-size:14px;line-height:1.6}
.labkit .guide h3{font-size:14.5px;margin:12px 0 4px;color:var(--accent)}
.labkit .guide p,.labkit .guide ul,.labkit .guide ol{margin:2px 0 6px}
.labkit .guide li{margin:2px 0}
.labkit .guide code{background:var(--field);padding:0 4px;border-radius:2px;white-space:nowrap}
.labkit .legend{display:flex;gap:10px;align-items:center;font-size:12.5px;color:var(--muted);white-space:nowrap;padding-left:4px}
.labkit .legend span{display:inline-flex;align-items:center;gap:4px}
.labkit .legend .sw{display:inline-block;width:12px;height:10px;border:2px solid;box-sizing:border-box}
.labkit .legend .ans{border-color:rgb(40,200,120);outline:1px solid #fff}
.labkit .legend .got{border-color:rgb(255,140,0)}
.labkit .ic{display:inline-flex;vertical-align:-2px;margin-right:1px}
.labkit .ic svg{display:block}
.labkit .spin svg{animation:labkit-spin 1s linear infinite}
@keyframes labkit-spin{to{transform:rotate(360deg)}}
.labkit .icon-only::before{margin-right:0!important}
/* code colours: VS Code Light Modern / Dark Modern */
.labkit{--hl-kw:#0000ff;--hl-ctl:#af00db;--hl-str:#a31515;--hl-num:#098658;--hl-com:#008000;--hl-fn:#795e26;--hl-const:#0070c1;--hl-bi:#267f99;--hl-head:#0070c1;--hl-neg:#c72e0f}
@media (prefers-color-scheme: dark){.labkit{--hl-kw:#569cd6;--hl-ctl:#c586c0;--hl-str:#ce9178;--hl-num:#b5cea8;--hl-com:#6a9955;--hl-fn:#dcdcaa;--hl-const:#4fc1ff;--hl-bi:#4ec9b0;--hl-head:#4fc1ff;--hl-neg:#f48771}}
.labkit .labkit-code{align-items:stretch!important}
.labkit .labkit-code > .gutter{align-self:stretch;height:100%}
.labkit .edwrap{position:relative;flex:1 1 auto;min-width:0;height:100%;overflow:hidden;background:var(--bg)}
.labkit .edwrap > textarea,.labkit .edwrap > pre.hl{position:absolute;inset:0;margin:0;width:100%!important;height:100%!important;
  font-family:'JetBrains Mono','Sarabun',ui-monospace,monospace!important;font-size:13px!important;line-height:19px!important;
  padding:6px 10px!important;border:none!important;tab-size:4;white-space:pre!important;overflow:auto;box-sizing:border-box!important;letter-spacing:0}
.labkit .edwrap > pre.hl{color:var(--ink);pointer-events:none;overflow:hidden;background:transparent}
.labkit .edwrap > textarea{color:transparent!important;background:transparent!important;caret-color:var(--ink);z-index:1;resize:none}
.labkit .edwrap > textarea::selection{background:var(--sel);color:transparent}
.labkit .hc{color:var(--hl-com)} .labkit .hs{color:var(--hl-str)} .labkit .hk{color:var(--hl-ctl)} .labkit .hk2{color:var(--hl-kw)}
.labkit .hn{color:var(--hl-num)} .labkit .hb{color:var(--hl-bi)} .labkit .hv{color:var(--hl-const)} .labkit .hf{color:var(--hl-fn)}
.labkit .hh{color:var(--hl-head);font-weight:600} .labkit .hneg{color:var(--hl-neg);font-weight:700} .labkit .hnegt{color:var(--hl-neg)}
/* output panel and status bar */
.labkit .panel{border-top:1px solid var(--line);padding:4px 12px 8px}
.labkit .ptitle{font-size:11px;letter-spacing:.6px;color:var(--muted);text-transform:uppercase;padding:2px 0 4px}
.labkit .f1grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));column-gap:22px;font-family:'JetBrains Mono','Sarabun',monospace;font-size:12.5px}
.labkit .f1grid div{display:flex;gap:8px;align-items:center;white-space:nowrap;line-height:20px}
.labkit .f1grid .c{overflow:hidden;text-overflow:ellipsis;flex:1}
.labkit .statusbar{background:var(--status);color:#fff;font-size:12px;padding:0 10px;height:22px;display:flex;align-items:center;gap:16px;white-space:nowrap;overflow:hidden}
.labkit .statusbar.bad{background:var(--status-bad)}
.labkit .statusbar .r{margin-left:auto}
/* text marks */
.labkit .up{color:var(--good)} .labkit .down{color:var(--bad)} .labkit .muted{color:var(--muted)}
.labkit .ok{color:var(--good)} .labkit .miss{color:var(--bad)} .labkit .fa{color:var(--warn)}
.labkit .err{color:var(--bad)}
.labkit .noteline{font-family:'JetBrains Mono','Sarabun',monospace;font-size:12.5px;color:var(--warn);white-space:pre-wrap}
.labkit .printed{font-family:'JetBrains Mono','Sarabun',monospace;font-size:12.5px;white-space:pre-wrap;max-height:160px;overflow:auto;
  border-left:2px solid var(--line);padding-left:8px;margin-bottom:6px}
.labkit .titlebar > *,.labkit .viewbar > *{flex-shrink:0}
.labkit .titlebar .hdr{white-space:nowrap}
.labkit .viewbar .widget-html{white-space:nowrap}
.labkit .errline{font-family:'JetBrains Mono','Sarabun',monospace;font-size:12.5px;color:var(--bad);white-space:pre-wrap}
.labkit .dot{width:9px;height:9px;border-radius:50%;flex:none;display:inline-block}
.labkit .ckey{font-family:'JetBrains Mono','Sarabun',monospace;font-size:12px}
.labkit code{font-family:'JetBrains Mono','Sarabun',monospace;font-size:12.5px}
/* pictures */
.labkit .gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:6px}
.labkit .shot{border:1px solid var(--line);background:var(--bg);cursor:pointer}
.labkit .shot:hover{outline:1px solid var(--accent)}
.labkit .shot img{width:100%;display:block;aspect-ratio:1/1;object-fit:cover;background:#000}
.labkit .shot .cap{display:flex;gap:6px;align-items:center;padding:2px 6px;font-size:11.5px;font-family:'JetBrains Mono','Sarabun',monospace}
.labkit .shot .fn{color:var(--muted);margin-right:auto}
.labkit .one img{width:100%;display:block;margin-bottom:8px}
.labkit table.dbg{border-collapse:collapse;width:100%;font-size:12.5px;margin-bottom:6px}
.labkit table.dbg th{color:var(--muted);font-weight:400;text-align:left;padding:3px 6px;border-bottom:1px solid var(--line);font-size:11.5px}
.labkit table.dbg td{padding:3px 6px;border-bottom:1px solid var(--line)}
.labkit .num{font-family:'JetBrains Mono','Sarabun',monospace;text-align:right;white-space:nowrap}
.labkit .prog{height:2px;background:var(--line);overflow:hidden;max-width:360px;margin:4px 0 0 26px}
.labkit .prog i{display:block;height:100%;background:var(--accent)}
.labkit .setup{padding:10px 14px}
.labkit .jump{display:none!important}
.labkit .picker .widget-upload{display:none!important}
.labkit .titlebar{flex-wrap:wrap!important;row-gap:6px}
.labkit .mainrow{flex-wrap:wrap!important}
.labkit .mainrow > .pane{min-width:420px}
</style>"""

STYLE = STYLE.replace("</style>", """
.labkit .side{display:flex;flex-direction:column}
.labkit .live{position:relative;background:#000;height:%dpx;flex:none;display:flex;align-items:center;justify-content:center;overflow:hidden}
.labkit .live img{max-width:100%%;max-height:%dpx;display:block;object-fit:contain}
.labkit .live .live-msg{position:absolute;left:0;right:0;bottom:0;padding:6px 10px;background:rgba(0,0,0,.65);color:#fff;font-size:13px}
.labkit .live .live-msg:empty{display:none}
.labkit .live button.live-port{position:absolute;top:30px;left:10px;background:var(--accent)!important;color:#fff!important;border:none!important}
.labkit .live button.live-cam{position:absolute;top:30px;right:10px;background:rgba(0,0,0,.6)!important;color:#fff!important;border:1px solid rgba(255,255,255,.5)!important}
.labkit .live .vb{position:relative;line-height:0;max-width:100%%;flex:none}
.labkit .live .vb video{max-width:100%%;max-height:%dpx;display:block}
.labkit .live .vb img.ovl{position:absolute;left:0;top:0;width:100%%;height:100%%;max-width:none;max-height:none}
.labkit .live .snap{display:none!important}
.labkit .live.snapmode{justify-content:space-between;gap:2px}
.labkit .live .half{flex:1 1 0;min-width:0;height:100%%;display:flex;align-items:center;justify-content:center}
.labkit .live.snapmode > .widget-image,.labkit .live.snapmode img.snap{width:calc(50%% - 1px)!important;max-width:none!important;height:100%%!important;max-height:none!important;object-fit:contain;flex:none}
.labkit .live.snapmode .snap{display:block!important}
.labkit .live .tags{display:none}
.labkit .live > .tagbox{position:absolute!important;left:0;right:0;top:0;margin:0!important;pointer-events:none}
.labkit .live.snapmode .tags{display:flex;position:absolute;left:0;right:0;top:0;pointer-events:none}
.labkit .live .tags span{flex:1;padding:3px 8px;font-size:12px;color:#fff}
.labkit .live .tags span b{background:rgba(0,0,0,.6);padding:1px 6px;border-radius:2px;font-weight:600}
.labkit .live .tags span+span b{background:var(--accent)}
.labkit .live.snapmode .snap{outline:2px solid var(--accent);outline-offset:-2px}
.labkit .live-wrap{height:%dpx;flex:none!important}
.labkit .live-wrap > .widget-image, .labkit .live-wrap img{max-width:100%%;max-height:%dpx;object-fit:contain;margin:auto;display:block}
.labkit .chips{display:flex;gap:14px;align-items:center;white-space:nowrap;font-size:12.5px;color:var(--muted)}
.labkit .chips span{display:inline-flex;align-items:center;gap:5px}
.labkit .dot.on{background:var(--good)} .labkit .dot.off{background:var(--bad)} .labkit .dot.wait{background:var(--warn)}
.labkit .board{border-top:1px solid var(--line);padding:6px 8px 6px;flex:1 1 auto;overflow:hidden}
.labkit .board .row{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
.labkit .board .lab{font-size:12px;color:var(--muted);min-width:54px}
.labkit .board button.lit{background:var(--accent)!important;color:var(--on-accent)!important;border-color:var(--accent)!important}
.labkit .board .row{flex-wrap:nowrap;margin-bottom:4px}\n.labkit .board .widget-slider .slider-container{flex:1}
.labkit .board .widget-readout{color:var(--ink)!important;font-family:'JetBrains Mono','Sarabun',monospace;font-size:12.5px}
.labkit .sens{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:2px 14px;font-size:12px;color:var(--muted);padding-top:4px}
.labkit .tabs,.labkit .board .row,.labkit .board{overflow:hidden!important}
.labkit .sens div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.labkit .sens b{display:block;color:var(--ink);font-family:'JetBrains Mono','Sarabun',monospace;font-size:14px;font-weight:600}
.labkit .cmdlog{font-family:'JetBrains Mono','Sarabun',monospace;font-size:12.5px;white-space:pre;overflow:hidden}
.labkit .out2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);column-gap:22px}
.labkit .found{font-family:'JetBrains Mono','Sarabun',monospace;font-size:12.5px;line-height:20px}
.labkit .found div{display:flex;gap:8px;align-items:center;white-space:nowrap}
.labkit button.run-btn:disabled{opacity:.6}
.labkit button.busy:disabled{opacity:.85}
.labkit button.busy::before{animation:labkit-spin 1s linear infinite}
</style>""" % (LIVE_H, LIVE_H, LIVE_H, LIVE_H, LIVE_H))

ASSETS = REPO_RAW + "assets/"
STYLE = STYLE.replace("</style>", f"""
.labkit .seg.src button{{padding:0 8px!important}}
.labkit .seg.src button::before{{margin-right:0!important}}
.labkit .livebox{{position:relative;flex:none;width:100%;overflow:hidden!important}}
.labkit .livebox > .widget-html,.labkit .livebox > .widget-html > .widget-html-content{{width:100%}}
.labkit .live .vb img.pic{{display:none;max-width:100%;max-height:{LIVE_H}px}}
.labkit .live.pics .vb video{{display:none}}
.labkit .live.pics .vb img.pic{{display:block}}
.labkit .picnav{{position:absolute!important;left:50%;bottom:8px;transform:translateX(-50%);z-index:3;gap:4px;align-items:center;
  background:rgba(0,0,0,.6);border-radius:3px;padding:2px 4px!important}}
.labkit .picnav button{{background:transparent!important;color:#fff!important;border:none!important;padding:0 6px!important}}
.labkit .picnav button::before{{margin-right:0!important}}
.labkit .picnav .widget-html,.labkit .picnav .widget-html-content{{color:#fff!important;font-size:12.5px;min-width:44px;text-align:center}}
</style>""")


def _logo(name, text):
    """A logo from assets/ beside this file; on Colab (only the .py files there) from the repo."""
    p = Path(__file__).resolve().parent.parent / "assets" / name
    data = None
    try:
        data = p.read_bytes() if p.exists() else urllib.request.urlopen(ASSETS + name, timeout=5).read()
    except Exception:
        pass
    if data:
        return f'<span class="logo"><img alt="{text}" src="data:image/png;base64,{base64.b64encode(data).decode()}"></span>'
    return f'<span class="logo txt">{text}</span>'


def header(title, sub):
    """The title bar's left side: logo, course, this lab."""
    return (f'<div class="hdr">{_logo("siitec.png", "SIITec")}'
            f'<span class="t1">{html.escape(title)}</span><span class="t2">· {html.escape(sub)}</span></div>')

CAMERA_FILE = ".labkit_camera"      # the camera number picked with สลับกล้อง on this computer
BUTTON_ICONS = {"run-btn": "play", "ic-stop": "square", "ic-save": "save", "ic-open": "folder-open",
                "ic-reset": "rotate-ccw", "ic-send": "send", "ic-bell": "bell", "ic-usb": "usb",
                "ic-snap": "camera", "ic-cam": "camera", "ic-pic": "image", "ic-prev": "chevron-left",
                "ic-next": "chevron-right", "ic-pause": "pause", "ic-play": "play", "busy": "loader-circle"}
STYLE = STYLE.replace("</style>", "\n".join(_icon_css(c, n) for c, n in BUTTON_ICONS.items()) + "\n</style>")


def html_box(s=""):
    return W.HTML(s)


def button(text, primary=False, icon=None):
    b = W.Button(description=text, layout=W.Layout(width="auto"))
    if primary:
        b.add_class("primary")
    if icon:
        b.add_class(icon)
    return b


EDITOR_JS = r'''
<script>
(function(){
  if (window.__labkitEditor) return; window.__labkitEditor = 1;
  // Colours come from a highlighted copy of the text drawn under a see-through textarea
  // (no library, nothing to download): same font, same padding, same scroll.
  var PY = new RegExp([
    /(#.*)/.source,                                                        // 1 comment
    /("{3}[\s\S]*?(?:"{3}|$)|'{3}[\s\S]*?(?:'{3}|$)|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?)/.source,  // 2 string
    /(\b(?:def|class|return|if|elif|else|for|while|in|not|and|or|is|import|from|as|continue|break|pass|try|except|finally|with|lambda|global|raise|yield|del|assert)\b)/.source, // 3
    /(\b(?:True|False|None)\b)/.source,                                    // 4
    /(\b\d+(?:\.\d+)?(?:[eE][-+]?\d+)?\b)/.source,                         // 5 number
    /(\b(?:print|len|range|int|float|str|list|dict|tuple|set|max|min|abs|sorted|round|sum|enumerate|zip|map|any|all|isinstance)\b)/.source, // 6
    /(\b[A-Z][A-Z0-9_]+\b)/.source,                                        // 7 CONSTANT
    /(\b[A-Za-z_]\w*(?=\())/.source                                        // 8 call / def name
  ].join('|'), 'g');
  var CLS = [null, 'c', 's', 'k', 'k2', 'n', 'b', 'v', 'f'];
  function esc(x){ return x.replace(/&/g, '&amp;').replace(/</g, '&lt;'); }
  function py(src){
    var out = '', last = 0, m;
    PY.lastIndex = 0;
    while ((m = PY.exec(src))){
      if (!m[0]){ PY.lastIndex++; continue; }
      var k = 1; while (m[k] === undefined) k++;
      out += esc(src.slice(last, m.index)) + '<span class="h' + CLS[k] + '">' + esc(m[0]) + '</span>';
      last = PY.lastIndex;
    }
    return out + esc(src.slice(last));
  }
  function prompts(src){
    return src.split('\n').map(function(line){
      var note = '', i = line.indexOf('#');
      if (i >= 0){ note = '<span class="hc">' + esc(line.slice(i)) + '</span>'; line = line.slice(0, i); }
      var m = line.match(/^(\s*)(\[[^\]]*\]?)(.*)$/);
      if (m) return esc(m[1]) + '<span class="hh">' + esc(m[2]) + '</span>' + esc(m[3]) + note;
      m = line.match(/^(\s*)(-)(.*)$/);
      if (m) return esc(m[1]) + '<span class="hneg">-</span><span class="hnegt">' + esc(m[3]) + '</span>' + note;
      return esc(line) + note;
    }).join('\n');
  }
  function runFrom(t){
    t.dispatchEvent(new Event('input', {bubbles: true}));
    var b = t.closest('.labkit').querySelector('button.run-btn');
    if (b) setTimeout(function(){ b.click(); }, 60);
  }
  function setup(t){
    var isPy = !!t.closest('.lang-python');
    var g = document.createElement('div'); g.className = 'gutter';
    var wrap = document.createElement('div'); wrap.className = 'edwrap';
    var pre = document.createElement('pre'); pre.className = 'hl'; pre.setAttribute('aria-hidden', 'true');
    t.parentElement.style.alignItems = 'stretch';  // the widget row lines items up by baseline
    t.parentElement.insertBefore(g, t);
    t.parentElement.insertBefore(wrap, t);
    wrap.appendChild(pre); wrap.appendChild(t);
    var shown = null;
    function draw(){
      var v = t.value;
      if (v !== shown){
        pre.innerHTML = (isPy ? py(v) : prompts(v)) + '\n ';
        var n = v.split('\n').length;
        if (g.dataset.n != n){ var a = []; for (var i = 1; i <= n; i++) a.push(i); g.textContent = a.join('\n'); g.dataset.n = n; }
        shown = v;
      }
      pre.scrollTop = t.scrollTop; pre.scrollLeft = t.scrollLeft; g.scrollTop = t.scrollTop;
    }
    t.addEventListener('input', draw); t.addEventListener('scroll', draw); draw();
    setInterval(draw, 300);                     // the text can also change from Python (Open, reset)
    t.addEventListener('keydown', function(e){
      if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)){ e.preventDefault(); runFrom(t); return; }
      if (e.key === 'Enter' && isPy && !e.shiftKey){          // keep the line's indent, one more after ':'
        var s0 = t.selectionStart, v0 = t.value, ls = v0.lastIndexOf('\n', s0 - 1) + 1;
        var ind = v0.slice(ls, s0).match(/^[ \t]*/)[0];
        if (/:\s*$/.test(v0.slice(ls, s0))) ind += '    ';
        e.preventDefault();
        t.setRangeText('\n' + ind, s0, t.selectionEnd, 'end');
        t.dispatchEvent(new Event('input', {bubbles: true}));
        return;
      }
      if (e.key !== 'Tab') return;
      e.preventDefault();
      t.setRangeText('    ', t.selectionStart, t.selectionEnd, 'end');
      t.dispatchEvent(new Event('input', {bubbles: true}));
    });
  }
  function hook(){
    document.querySelectorAll('.labkit-code > textarea:not([data-ed])').forEach(function(t){
      t.dataset.ed = 1; t.spellcheck = false; setup(t);
    });
  }
  // a plain button that opens the file picker of the upload widget beside it (no '(0)' counter on screen)
  document.addEventListener('click', function(e){
    var b = e.target.closest && e.target.closest('.labkit .picker button.pick');
    if (!b) return;
    var inp = b.closest('.picker').querySelector('input[type=file]');
    if (inp) inp.click();
  });
  document.addEventListener('click', function(e){
    var s = e.target.closest && e.target.closest('.labkit .shot[data-i]');
    if (!s) return;
    var inp = s.closest('.labkit').querySelector('.jump input');
    if (!inp) return;
    inp.value = s.dataset.i + ':' + Date.now();
    inp.dispatchEvent(new Event('input', {bubbles: true}));
  });
  setInterval(hook, 500);                      // new screens appear when a cell runs
  hook();
})();
</script>
'''


def script_line(e):
    """Line number inside the team's script for an error raised there (or None)."""
    if isinstance(e, SyntaxError) and e.filename == "<script>":
        return e.lineno
    lines = [f.lineno for f in traceback.extract_tb(e.__traceback__) if f.filename == "<script>"]
    return lines[-1] if lines else None


def err_text(e):
    line = script_line(e)
    msg = e.msg if isinstance(e, SyntaxError) else str(e)
    return f"{type(e).__name__}: {msg}" + (f"  (บรรทัด {line})" if line else "")



class Printed:
    """What the team's code prints (the last lines), for the output panel. Safe from several threads."""

    def __init__(self, keep=30):
        self.lines = collections.deque(maxlen=keep)
        self.n = 0

    def print(self, *args, sep=" ", end="\n", **_):
        text = sep.join(str(a) for a in args) + end
        for line in text.rstrip("\n").split("\n"):
            self.lines.append(line)
        self.n += 1



def jpeg(rgb, quality=80):
    ok, buf = cv2.imencode(".jpg", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, quality])
    return buf.tobytes()


_BLACK = base64.b64encode(jpeg(np.zeros((480, 640, 3), np.uint8), 50)).decode()   # the snapshot side before the first shot


def overlay_png(img, drawn):
    """What my_draw changed on the picture, as a PNG that is see-through elsewhere ('' = nothing drawn).
    Colab lays it over the browser's own live picture."""
    changed = np.any(drawn != img, axis=2)
    if not changed.any():
        return ""
    rgba = np.dstack([drawn, (changed * 255).astype(np.uint8)])
    ok, buf = cv2.imencode(".png", cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    return base64.b64encode(buf.tobytes()).decode()



COLAB_JS = r"""
<script>
(async () => {
  const ID = '%(id)s', FN = 'labkit.frame.' + ID, KEYS = %(keys)s, SERIAL = %(serial)s, LAZY = %(lazy)s;
  let root = null;
  for (let i = 0; i < 100 && !root; i++) { root = document.querySelector('.live[data-id="' + ID + '"]'); if (!root) await new Promise(r => setTimeout(r, 100)); }
  if (!root) return;
  const ovl = root.querySelector('img.ovl'), snap = root.querySelector('img.snap'), msg = root.querySelector('.live-msg'),
        pic = root.querySelector('img.pic'),
        pbtn = root.querySelector('.live-port'), cbtn = root.querySelector('.live-cam');
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const S = { lines: [], waiters: [], buf: '', cam: 'wait', port: 'wait' };
  const say = t => { msg.textContent = t; };
  // camera: the live picture comes straight from it and never waits for Python
  const INSIDE = /integrated|built-?in|facetime|internal|front|\bir\b|infrared|hello|macbook|imac|studio display|iphone|ipad|desk ?view|ในตัว|ด้านหน้า/i;
  // a Mac names its own camera 'MacBook Air Camera' or, in Thai, 'กล้อง MacBook Air'; iPhone = Continuity Camera
  // the camera on a USB cable first, the laptop's own if there is none (labels need the camera allowed once)
  const bestCam = async () => {
    const ds = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === 'videoinput' && d.deviceId);
    if (!ds.length) return null;
    const ext = ds.filter(d => !INSIDE.test(d.label));
    let saved = ''; try { saved = localStorage.getItem('labkit-camera') || ''; } catch (e) {}
    const mine = saved && ds.find(d => d.label === saved);          // the camera picked with the switch button
    const d = mine || ((ext.length === ds.length && ds.length > 1) ? ds[ds.length - 1] : (ext[0] || ds[0]));
    return { id: d.deviceId, ext: !!mine || ext.includes(d), n: ds.length, all: ds };
  };
  const v = S.video = root.querySelector('video');
  v.muted = true; v.playsInline = true; S.canvas = document.createElement('canvas');
  const camOpen = async (id, ext) => {
    S.camOpening = true;
    try {
      const size = { width: 640, height: 480 };
      const stream = await navigator.mediaDevices.getUserMedia({ video: id ? { ...size, deviceId: { exact: id } } : size });
      if (S.stream) S.stream.getTracks().forEach(t => t.stop());
      S.stream = stream; v.srcObject = stream; await v.play();
      const tr = stream.getVideoTracks()[0];
      S.camId = tr.getSettings().deviceId; S.camExt = !!ext; S.camLabel = tr.label || ''; S.cam = 'ok';
      tr.onended = () => { S.cam = 'lost'; };
    } catch (e) { if (S.cam !== 'lost') S.cam = String(e.message || e); }
    S.camOpening = false;
  };
  // plug and play: a camera that comes out is found again, a camera plugged in on a cable is taken over the laptop's
  const camCheck = async () => {
    if (S.camOpening) return;
    let b = null;
    try { b = await bestCam(); } catch (e) {}
    const live = S.stream && S.stream.getVideoTracks()[0].readyState === 'live';
    cbtn.style.display = (b && b.n > 1) ? 'block' : 'none';
    if (!b) { if (S.cam === 'ok' && !live) S.cam = 'lost'; return; }
    if (!live || (b.id !== S.camId && b.ext && !S.camExt)) await camOpen(b.id, b.ext);
    cbtn.title = S.camLabel;
  };
  // more than one camera: the button takes the next one and remembers it (by name) for the next time
  cbtn.onclick = async () => {
    let b = null;
    try { b = await bestCam(); } catch (e) {}
    if (!b || b.n < 2 || S.camOpening) return;
    const i = b.all.findIndex(d => d.deviceId === S.camId), d = b.all[(i + 1) %% b.all.length];
    try { localStorage.setItem('labkit-camera', d.label); } catch (e) {}
    await camOpen(d.deviceId, true);
    cbtn.title = S.camLabel;
  };
  // the camera opens when Python asks for it (LAZY: a lab that plays a video first never asks for the camera)
  const camStart = async () => {
    S.camStarted = true;
    await camOpen(null, false);             // asks for the camera the first time; then the right one is chosen
    if (S.cam === 'ok') await camCheck();
  };
  const camStop = () => {
    if (S.stream) S.stream.getTracks().forEach(t => t.stop());
    S.stream = null; S.camStarted = false; S.cam = 'wait'; v.srcObject = null;
  };
  try { navigator.mediaDevices.addEventListener('devicechange', () => { if (S.camStarted) camCheck(); }); } catch (e) {}
  if (!LAZY) await camStart();
  // serial (only in a lab that uses the Arduino)
  const pump = async (dev, gen) => {
    const dec = new TextDecoder();
    try {
      while (true) {
        const { value, done } = await S.reader.read();
        if (done) break;
        S.buf += dec.decode(value);
        let i;
        while ((i = S.buf.indexOf('\n')) >= 0) {
          const l = S.buf.slice(0, i).trim(); S.buf = S.buf.slice(i + 1);
          const w = S.waiters.shift(); if (w) w(l); else S.lines.push(l);
        }
      }
    } catch (e) {}
    if (S.gen !== gen) return;               // the pump of an earlier opening (the same port object comes back)
    S.writer = null; S.port = 'lost';         // the cable came out: plug() opens it again when it is back
    try { S.reader.releaseLock(); } catch (e) {}
    try { await dev.close(); } catch (e) {}
    S.dev = null;
  };
  const line = ms => new Promise(res => {
    if (S.lines.length) return res(S.lines.shift());
    const t = setTimeout(() => { S.waiters = S.waiters.filter(x => x !== f); res('TIMEOUT'); }, ms);
    const f = l => { clearTimeout(t); res(l); };
    S.waiters.push(f);
  });
  const send = async (cmd, ms) => {
    if (!S.writer || S.port !== 'ok') return 'ไม่ได้ต่อ Arduino';   // also while a board is starting up
    S.lines = [];
    try { await S.writer.write(new TextEncoder().encode(cmd + '\n')); } catch (e) { return 'ERR ' + e.message; }
    return await line(ms);
  };
  const openPort = async p => {
    if (S.opening || S.writer) return;
    S.opening = true;
    try {
      await p.open({ baudRate: 9600 });
      const gen = S.gen = (S.gen || 0) + 1;
      S.dev = p; S.buf = ''; S.lines = [];
      S.writer = p.writable.getWriter(); S.reader = p.readable.getReader(); pump(p, gen);
      pbtn.style.display = 'none';
      await line(3000);                      // an Uno restarts when its port opens, then says READY
      if (S.gen === gen && S.writer) S.port = 'ok';
    } catch (e) { S.writer = null; if (S.port !== 'lost') S.port = String(e.message || e); }
    S.opening = false;
  };
  // plug and play: a board this page was allowed before is opened again as soon as it is plugged back in
  const plug = async () => {
    if (S.writer || S.opening) return;
    try { const ps = await navigator.serial.getPorts(); if (ps.length) await openPort(ps[0]); } catch (e) {}
  };
  if (SERIAL) try { navigator.serial.addEventListener('connect', plug); } catch (e) {}
  const plugTimer = setInterval(() => { if (!document.body.contains(root)) clearInterval(plugTimer); else { if (SERIAL) plug(); if (S.cam === 'ok' || S.cam === 'lost') camCheck(); } }, 2000);
  if (!SERIAL) S.port = 'off';
  else try {
    const ports = await navigator.serial.getPorts();
    if (ports.length) await openPort(ports[0]);
    else {
      try { await navigator.serial.requestPort({ filters: [] }).catch(() => null); } catch (e) {}  // asks Colab for permission
      S.port = 'none'; pbtn.style.display = 'block';
    }
  } catch (e) {                            // Colab has not been allowed the USB port yet: this asks it (Accept, run again)
    S.port = 'perm';
    try { await navigator.serial.requestPort({ filters: [] }).catch(() => null); } catch (e2) {}
  }
  pbtn.onclick = async () => {
    try { const p = await navigator.serial.requestPort(); await openPort(p); } catch (e) { S.port = String(e.message || e); }
  };
  // the loop: picture + sensors to Python, commands back to the board. Up to 3 pictures are on their way at once,
  // so the trip to Colab and back (often most of a second) does not set the pace.
  let replies = [], cmds = [], inflight = 0, sent = 0, shown = 0, done = false, failed = 0;
  const apply = (n, d) => {
    if (!d) { done = true; return; }          // this screen was replaced by a newer one
    for (const c of d.cmds || []) cmds.push(c);
    if (n < shown) return;                     // an older answer that came late
    shown = n;
    if (d.ovl) { ovl.src = 'data:image/png;base64,' + d.ovl; ovl.style.visibility = 'visible'; }   // kept until the next one
    else ovl.style.visibility = 'hidden';
    if (d.snap) snap.src = 'data:image/jpeg;base64,' + d.snap;
    root.classList.toggle('snapmode', d.mode === 'snap');
    S.src = d.src; root.classList.toggle('pics', d.src === 'pics');   // pictures from Python instead of the camera
    if (LAZY && d.src === 'camera' && !S.camStarted) camStart();
    if (LAZY && d.src === 'pics' && S.camStarted && !S.camOpening) camStop();
    if (d.pic) pic.src = 'data:image/jpeg;base64,' + d.pic;
    say(d.msg || '');
  };
  while (!done && document.body.contains(root)) {
    while (cmds.length) { const c = cmds.shift(); replies.push([c, await send(c, 2000)]); }
    if (inflight >= 3) { await sleep(15); continue; }
    if (Date.now() - failed < 1000) { await sleep(200); continue; }   // Python did not answer: try again slowly
    let b64 = '';
    if (S.cam === 'ok' && S.video.videoWidth && S.src !== 'pics') {
      const v = S.video, c = S.canvas;
      c.width = 640; c.height = Math.round(640 * v.videoHeight / v.videoWidth);
      c.getContext('2d').drawImage(v, 0, 0, c.width, c.height);
      b64 = c.toDataURL('image/jpeg', 0.75).split(',')[1];
    }
    const sens = {};
    if (SERIAL && S.port === 'ok') for (const k of KEYS) { const r = (await send('READ ' + k, 500)).split(' '); sens[k] = (r.length === 2 && r[0] === k) ? parseInt(r[1]) : null; }
    const n = ++sent, rep = replies; replies = [];
    inflight++;
    google.colab.kernel.invokeFunction(FN, [b64, sens, rep, S.cam, S.port, (S.camExt ? 'usb' : 'inside') + '|' + (S.camLabel || '')], {})
      .then(res => apply(n, res.data['application/json']))
      .catch(e => { failed = Date.now(); say('ต่อกับ Python ไม่ได้ (Colab หลุด?) — รันเซลล์นี้ใหม่'); })
      .finally(() => { inflight--; });
    await sleep(b64 ? 60 : (S.src === 'pics' ? 100 : 300));
  }
  if (S.stream) S.stream.getTracks().forEach(t => t.stop());
  try { await S.reader.cancel(); S.reader.releaseLock(); S.writer.releaseLock(); } catch (e) {}
})();
</script>
"""

BLACK = base64.b64encode(jpeg(np.zeros((480, 640, 3), np.uint8), 50)).decode()


def picker(text, accept, multiple=False, icon="ic-open"):
    """A button that opens a file picker: (the box to put on screen, the FileUpload to observe)."""
    up = W.FileUpload(accept=accept, multiple=multiple)
    b = button(text, icon=icon)
    b.add_class("pick")
    box = W.HBox([b, up])
    box.add_class("picker")
    return box, up
