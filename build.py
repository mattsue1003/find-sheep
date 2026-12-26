#!/usr/bin/env python3
# src.html + art/sprites.json → index.html　（圖片在 img/）
import json,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
S=lambda name,bg,gy0,avoid=(),night=0:dict(name=name,bg='img/%s.webp'%bg,gy0=gy0,gy1=884,gx0=20,gx1=1580,avoid=list(avoid),night=night)
D=dict(base=190,sprites=json.load(open('art/sprites.json')),scenes=[
 S('年貨大街','bg',452,[[0,690,215,900],[1395,720,1600,900]]),
 S('廟口','bg2',440),S('年節花市','bg3',478),S('夜晚老街','bg4',436,night=1),
 S('三合院','bg5',432),S('火車站前','bg6',424),S('漁港市集','bg7',446),S('公園春節市集','bg8',440)])
open('index.html','w').write(open('src.html').read().replace('__DATA__',json.dumps(D,ensure_ascii=False,separators=(',',':'))))
print('ok',len(D['sprites']),'sprites',len(D['scenes']),'scenes')
