import sys; sys.path.insert(0,'/home/semen_baki/NTO/ИЗ/construct/scripts')
import gost, pz
from matplotlib.backends.backend_pdf import PdfPages
gost.PREVIEW_DIR="/tmp/claude-1005/-home-semen-baki--claude-spares-spare-2wr1s7/0abca52d-d765-47b1-a39e-0f830dac5262/scratchpad/pz"
import os; os.makedirs(gost.PREVIEW_DIR,exist_ok=True)
for f in os.listdir(gost.PREVIEW_DIR): os.remove(gost.PREVIEW_DIR+"/"+f)
gost._PCOUNT=0
with PdfPages(gost.PREVIEW_DIR+"/pz.pdf") as pdf:
    n=pz.build(pdf, "/home/semen_baki/NTO/ИЗ/construct/out/img/")
print("pages",n)
