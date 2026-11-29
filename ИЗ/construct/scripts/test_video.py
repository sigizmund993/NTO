import sys; sys.path.insert(0,'/home/semen_baki/NTO/ИЗ/construct/scripts')
import video
SP="/tmp/claude-1005/-home-semen-baki--claude-spares-spare-2wr1s7/0abca52d-d765-47b1-a39e-0f830dac5262/scratchpad/vid/"
import os; os.makedirs(SP,exist_ok=True)
video.make_stills()
video.sc.text("", (24, 22), 22, key='cap')
for j,(dur,f,cap,keys,cam,clipon) in enumerate(video.segs):
    for t in (0.3,0.75):
        video.vis(set(keys)); video.set_clip(clipon); video.sc.text(cap,key='cap')
        video.apply_state(f(t)); p,fo=cam(t); video.sc.camera(p,fo); video.sc.save(SP+f"s{j}_{int(t*100)}.png")
