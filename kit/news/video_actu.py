"""Info Patrimoine — vidéo « L'actu éco du matin » (1080x1920, voix off, visuels animés).
usage: python3 video_actu.py spec.json out.mp4
spec = {"date_txt": "Lundi 30 novembre 2026", "n_infos": 6, "intro_audio": "0.mp3", "outro_audio": "7.mp3",
        "scenes": [{"audio": "1.mp3", "photo": ..., "dark": .., "credit": .., "visual_spec": {...},
                    "title": .., "facts": [..3], "source": ..}, ...]}
"""
import sys, json, subprocess, math
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/claude/news")
import news_post as NP
from news_post import S, F, GOLD, WHITE, MUTED, NAVY0

W, H, FPS = 1080, 1920, 30
GAP = 0.6          # silence entre deux scènes (s)

def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3

def blank(): return Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
def down(img): return img.resize((W, H), Image.LANCZOS)

def layer(fn):
    im = blank(); fn(im); return down(im)

def build_scene_layers(sc):
    L = {}
    big = NP.photo_bg(sc["photo"], int(W * 1.08), int(H * 1.08), sc.get("dark", 0.55)) if sc.get("photo") \
        else NP.bg(int(W * 1.08), int(H * 1.08), glow=(0.55, 0.4))
    L["bg"] = big.convert("RGB")
    vs = sc["visual_spec"]
    L["vis"] = layer(lambda im: NP.draw_visual(im, vs, dy=190))
    L["kind"] = vs["visual"]
    L["logo"] = layer(lambda im: NP.logo(im, 64, 150, 130))
    holder = {}
    def t(im): holder["y"] = NP.headline(im, sc["title"], 80, 1500, 920, sc.get("size", 70))
    L["title"] = layer(t)
    L["facts"] = []
    for i, kf in enumerate(sc.get("facts", [])):
        def f(im, i=i, kf=kf):
            d = ImageDraw.Draw(im); yy = 1560 + i * 62
            d.ellipse([84 * S, (yy - 8) * S, 100 * S, (yy + 8) * S], fill=GOLD + (255,))
            d.text((122 * S, yy * S), kf, font=F("M", 36 * S), fill=WHITE + (240,), anchor="lm")
        L["facts"].append(layer(f))
    def src(im):
        d = ImageDraw.Draw(im)
        d.text((80 * S, 1790 * S), sc.get("source", ""), font=F("M", 26 * S), fill=MUTED + (255,), anchor="lm")
        NP.credit(im, W, H, sc.get("credit", ""))
    L["src"] = layer(src)
    return L

def with_alpha(img, a):
    if a >= 1: return img
    r = img.copy(); al = r.getchannel("A").point(lambda v: int(v * a)); r.putalpha(al); return r

def wipe(img, frac, direction):
    """révèle progressivement le calque (gauche→droite, haut→bas ou depuis le centre)."""
    if frac >= 1: return img
    m = Image.new("L", img.size, 0); d = ImageDraw.Draw(m)
    if direction == "lr": d.rectangle([0, 0, int(W * frac), H], fill=255)
    elif direction == "tb": d.rectangle([0, 0, W, int(H * frac)], fill=255)
    else:
        r = int(1400 * frac); d.ellipse([W // 2 - r, 900 - r, W // 2 + r, 900 + r], fill=255)
    r2 = img.copy(); a = np.minimum(np.asarray(img.getchannel("A")), np.asarray(m)); r2.putalpha(Image.fromarray(a)); return r2

WIPE = {"ranking": "lr", "bars": "lr", "line": "lr", "timeline": "lr", "versus": "lr", "progress": "lr", "ticker": "tb",
        "receipt": "tb", "stat3": "tb", "quote": "tb"}

def scale_about(img, s, cy=900):
    if abs(s - 1) < 1e-3: return img
    w, h = int(W * s), int(H * s); r = img.resize((w, h), Image.BILINEAR)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(r, (int(W / 2 - w / 2), int(cy - cy * s)), r); return out

def bg_frame(L, u):
    big = L["bg"]; bw, bh = big.size
    z = 1.0 + 0.06 * u                       # Ken Burns lent
    cw = int(bw / z); ch = int(bh / z)
    x = (bw - cw) // 2; y = (bh - ch) // 2
    return big.crop((x, y, x + cw, y + ch)).resize((W, H), Image.BILINEAR).convert("RGBA")

def progress_bar(fr, gt, total):
    ov = Image.new("RGBA", (W, 8), (255, 255, 255, 40)); d = ImageDraw.Draw(ov)
    d.rectangle([0, 0, int(W * gt / total), 8], fill=GOLD + (255,))
    fr.alpha_composite(ov, (0, 0))

def scene_frame(L, t, D):
    u = t / D
    fr = bg_frame(L, u)
    fr.alpha_composite(L["logo"])
    # visuel
    a = ease((t - 0.15) / 0.7)
    if a > 0:
        v = L["vis"]; k = L["kind"]
        if k in WIPE: v = wipe(v, ease((t - 0.15) / 1.1), WIPE[k])
        else: v = scale_about(v, 0.9 + 0.1 * a)
        fr.alpha_composite(with_alpha(v, a))
    # titre
    a = ease((t - 0.45) / 0.6)
    if a > 0:
        ti = with_alpha(L["title"], a); off = int(40 * (1 - a))
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tmp.paste(ti, (0, off), ti); fr.alpha_composite(tmp)
    # puces, l'une après l'autre
    n = len(L["facts"])
    for i, fl in enumerate(L["facts"]):
        t0 = 1.6 + i * max(1.2, (D - 4.0) / max(n, 1))
        a = ease((t - t0) / 0.5)
        if a > 0:
            tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fl2 = with_alpha(fl, a)
            tmp.paste(fl2, (int(-40 * (1 - a)), 0), fl2); fr.alpha_composite(tmp)
    a = ease((t - 0.9) / 0.6)
    if a > 0: fr.alpha_composite(with_alpha(L["src"], a))
    return fr

# ---------- intro / outro ----------
def build_card_layers(lines_spec):
    L = {"bg": NP.bg(int(W * 1.08), int(H * 1.08), glow=(0.5, 0.42)).convert("RGB")}
    def lg(im):
        lgo = NP.MT.logo(300 * S)
        if lgo is not None: im.alpha_composite(lgo, (int((W / 2 - 150) * S), int(560 * S)))
    L["logo"] = layer(lg)
    L["lines"] = []
    for (txt, size, col, y, w) in lines_spec:
        def f(im, txt=txt, size=size, col=col, y=y, w=w):
            ImageDraw.Draw(im).text((W / 2 * S, y * S), txt, font=F(w, size * S), fill=col + (255,), anchor="mm")
        L["lines"].append(layer(f))
    L["bar"] = layer(lambda im: ImageDraw.Draw(im).rectangle([(W / 2 - 60) * S, 1010 * S, (W / 2 + 60) * S, 1026 * S], fill=GOLD + (255,)))
    return L

def card_frame(L, t, D):
    fr = bg_frame(L, t / D)
    a = ease(t / 0.7)
    fr.alpha_composite(with_alpha(scale_about(L["logo"], 0.8 + 0.2 * a, cy=710), a))
    a = ease((t - 0.4) / 0.5)
    if a > 0: fr.alpha_composite(with_alpha(wipe(L["bar"], a, "c"), a))
    for i, ln in enumerate(L["lines"]):
        a = ease((t - 0.6 - 0.25 * i) / 0.6)
        if a > 0:
            tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); l2 = with_alpha(ln, a)
            tmp.paste(l2, (0, int(50 * (1 - a))), l2); fr.alpha_composite(tmp)
    return fr

def main(spec_path, out):
    spec = json.load(open(spec_path))
    segs = []   # (kind, layers, audio, D)
    intro = build_card_layers([("L'ACTU ÉCO", 96, WHITE, 1110, "XB"), (spec["date_txt"], 46, GOLD, 1210, "B"),
                               (f"{spec['n_infos']} infos à retenir", 40, MUTED, 1290, "M")])
    segs.append(("card", intro, spec["intro_audio"]))
    for sc in spec["scenes"]: segs.append(("scene", build_scene_layers(sc), sc["audio"]))
    outro = build_card_layers([("À demain !", 96, WHITE, 1110, "XB"), ("Abonne-toi à Info Patrimoine", 44, GOLD, 1210, "B"),
                               ("pour ne rien rater de l'actu éco", 38, MUTED, 1285, "M")])
    segs.append(("card", outro, spec["outro_audio"]))
    LEAD = 0.35
    durs = [LEAD + dur(a) + GAP for _, _, a in segs]; durs[-1] += 0.8
    total = sum(durs)
    # audio : chaque clip décalé à son début de scène
    starts = np.cumsum([0] + durs[:-1])
    inputs, filt = [], []
    for i, ((_, _, a), st) in enumerate(zip(segs, starts)):
        inputs += ["-i", a]; ms = int((st + LEAD) * 1000)
        filt.append(f"[{i}:a]aresample=44100,adelay={ms}|{ms}[a{i}]")
    filt.append("".join(f"[a{i}]" for i in range(len(segs))) + f"amix=inputs={len(segs)}:normalize=0,apad,atrim=0:{total:.3f}[aout]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filt), "-map", "[aout]",
                    "-c:a", "pcm_s16le", "_voice.wav"], check=True)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", "_voice.wav", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out],
                         stdin=subprocess.PIPE)
    prev = None; gt = 0.0; XF = int(0.35 * FPS)
    for si, ((kind, L, _), D) in enumerate(zip(segs, durs)):
        nf = int(round(D * FPS))
        for k in range(nf):
            t = k / FPS
            fr = card_frame(L, t, D) if kind == "card" else scene_frame(L, t, D)
            if prev is not None and k < XF:
                fr = Image.blend(prev, fr, ease(k / XF))
            progress_bar(fr, gt + t, total)
            last = fr
            p.stdin.write(fr.convert("RGB").tobytes())
        prev = last; gt += D
        print(f"scène {si} : {D:.1f}s", flush=True)
    p.stdin.close(); p.wait()
    print("total", round(total, 1), "s")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
