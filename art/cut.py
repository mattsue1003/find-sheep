#!/usr/bin/env python3
"""白底角色表 → 去背紙片 img/*.webp ＋ art/sprites.json；背景裁成 16:9。 python3 art/cut.py"""
import os, json, colorsys
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi
os.chdir(os.path.dirname(os.path.abspath(__file__)))
OUT = '../img/'
# (名稱, 種類, 身高係數, 可當加碼目標)
S = {
 'A': [('小羊','sheep',.64,0)]*4 + [('小白狗','decoy',.44,0),('白貓','decoy',.38,0),('戴白毛帽的小男孩','decoy',.68,0),('抱兔子玩偶的小女孩','decoy',.66,0)],
 'B': [('提菜籃的阿嬤','person',.92,0),('提茄芷袋的阿公','person',.96,1),('牽女兒的媽媽','person',1,0),('抱橘子箱的大哥哥','person',1,1),('拿糖葫蘆的小男孩','person',.68,1),('拿風車的小女孩','person',.66,1),('拄拐杖的阿公','person',.94,1),('推菜籃車的阿嬤','person',.9,1)],
 'C': [('肩上坐著兒子的爸爸','person',1.3,1),('財神爺','person',1.05,1),('舞獅','person',1,1),('拍照的背包客','person',1,1),('坐輪椅的阿嬤和孫女','person',1,1),('拿掃把的志工','person',1,0),('吃香腸的大叔','person',1,1),('抱年貨的小姐','person',.98,0)],
 'D': [('提燈籠的小男孩','person',.68,1),('牽手的情侶','person',1,0),('推嬰兒車的爸爸','person',1,1),('寫春聯的老先生','person',.8,1),('賣菜的阿姨','person',.95,0),('外送員','person',1,1),('遛柴犬的小姐','person',.98,1),('吹哨子的指揮員','person',1,0)],
 'F': [('小羊','sheep',.64,0),('小羊','sheep',.64,0),('小羊','sheep',.64,0),('小羊','sheep',.47,0),('小羊','sheep',.66,0),('小羊','sheep',.66,0),('小羊','sheep',.64,0),('小羊','sheep',.5,0)],
 'E': [('橘子箱','prop',.7,0),('金桔盆栽','prop',.85,0),('燈籠架','prop',1.15,0),('糖葫蘆車','prop',1.05,0),('春聯小桌','prop',.62,0),('蒸籠攤','prop',.8,0),('臘肉架','prop',1.05,0),('糖果桶','prop',.6,0)],
}
def cells(path, holes=False):
    im = Image.open(path).convert('RGB'); a = np.asarray(im).astype(np.int16)
    mx, mn = a.max(2), a.min(2)
    bgish = (mn > 222) & ((mx - mn) < 20)
    lab, n = ndi.label(bgish)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    fg = ndi.binary_fill_holes(ndi.binary_opening(~np.isin(lab, list(border)), iterations=1))
    if holes:   # 道具：框架中間的大片白底挖空
        inner = bgish & fg; l3, n3 = ndi.label(inner); sz = ndi.sum(inner, l3, range(1, n3 + 1))
        fg &= ~np.isin(l3, [i + 1 for i, s in enumerate(sz) if s > 1500])
    lab2, n2 = ndi.label(ndi.binary_dilation(fg, iterations=5))
    Hh, Ww = fg.shape; out = [np.zeros_like(fg) for _ in range(8)]
    for i, sl in enumerate(ndi.find_objects(lab2)):
        m = (lab2[sl] == i + 1)
        if m.sum() < 900: continue
        cy, cx = ndi.center_of_mass(m); cy += sl[0].start; cx += sl[1].start
        c = int(cy >= Hh / 2) * 4 + min(3, int(cx / (Ww / 4)))
        out[c][sl] |= m & fg[sl]
    return np.asarray(im), out
def save(rgb, m, name, maxh=460):
    ys, xs = np.where(m); p = 8
    y0, y1, x0, x1 = max(0, ys.min() - p), ys.max() + p, max(0, xs.min() - p), xs.max() + p
    m = m[y0:y1, x0:x1]; rgb = rgb[y0:y1, x0:x1].copy()
    rim = ndi.binary_dilation(m, iterations=3); rgb[rim & ~m] = (253, 250, 242)
    al = Image.fromarray((rim * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8))
    o = Image.fromarray(rgb).convert('RGBA'); o.putalpha(al)
    if o.height > maxh: o = o.resize((round(o.width * maxh / o.height), maxh), Image.LANCZOS)
    o.save(OUT + name + '.webp', quality=86, method=6); return o.size
def recolor(rgb, m, hue):
    """把大片的紅色（圍巾）換成別的顏色"""
    f = rgb.astype(np.float32) / 255; r, g, b = f[..., 0], f[..., 1], f[..., 2]
    mx, mn = f.max(2), f.min(2); sat = (mx - mn) / np.maximum(mx, 1e-3)
    red = m & (r == mx) & (sat > .6) & (mx > .52) & (np.abs(g - b) < .2) & (g < r * .5)
    red = ndi.binary_closing(red, iterations=2)
    lab, n = ndi.label(red); sizes = ndi.sum(red, lab, range(1, n + 1))
    red = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > 700])
    out = rgb.copy(); c = f[red]; v = c.max(1); sa = (v - c.min(1)) / np.maximum(v, 1e-3)
    tgt = np.array(colorsys.hsv_to_rgb(hue, 1, 1), np.float32)          # 同明度、同彩度換色相
    out[red] = np.clip((v[:, None] * (1 - sa[:, None] * .95 * (1 - tgt))) * 255, 0, 255).astype(np.uint8)
    return out
import sys
old = json.load(open('sprites.json')) if os.path.exists('sprites.json') else []
ONLY = sys.argv[1] if len(sys.argv) > 1 else ''   # 例：python3 art/cut.py F 只重切 F 表
meta = []
for k, names in S.items():
    if ONLY and k not in ONLY: meta += [m for m in old if m['id'][0] == k.lower()]; continue
    if not os.path.exists(f'sheet{k}.png'): print('skip', k); continue
    rgb, ms = cells(f'sheet{k}.png', k == 'E')
    for i, (nm, kind, kf, star) in enumerate(names):
        if ms[i].sum() < 3000: print('!! empty', k, i + 1, nm); continue
        id = f'{k.lower()}{i+1}'; w, h = save(rgb, ms[i], id)
        meta.append(dict(id=id, f=f'img/{id}.webp', w=w, h=h, name=nm, kind=kind, k=kf, star=star))
        if kind == 'sheep':
            for tag, hue, cn in (('b', .6, '圍藍圍巾的小羊'), ('p', .78, '圍紫圍巾的小羊')):
                if (i + (tag == 'p')) % 2 or (k == 'F' and i not in (3, 4, 5)): continue
                w, h = save(recolor(rgb, ms[i], hue), ms[i], id + tag)
                meta.append(dict(id=id + tag, f=f'img/{id}{tag}.webp', w=w, h=h, name=cn, kind='fake', k=kf, star=0))
        print(id, nm, w, h)
for nm, Y0 in (('bg', 56),) + tuple(('bg%d' % i, 80) for i in range(2, 9)):
    if os.path.exists(nm + '.png') and not (ONLY and os.path.exists(OUT + nm + '.webp')):
        Image.open(nm + '.png').convert('RGB').crop((0, Y0, 1536, Y0 + 864)).resize((1600, 900), Image.LANCZOS).save(OUT + nm + '.webp', quality=84, method=4)
json.dump(meta, open('sprites.json', 'w'), ensure_ascii=False, indent=0)
# 檢查用：全部貼在深色底
W = 1500; x = y = 10; rowh = 0; chk = Image.new('RGB', (W, 2600), (60, 70, 90))
for s in meta:
    im = Image.open('../' + s['f']); im = im.resize((round(im.width * 230 / im.height), 230))
    if x + im.width > W: x = 10; y += rowh + 10; rowh = 0
    chk.paste(im, (x, y), im); x += im.width + 10; rowh = max(rowh, im.height)
chk.crop((0, 0, W, y + rowh + 10)).save('check.jpg', quality=80)
