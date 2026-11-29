import sys; sys.path.insert(0,'/home/semen_baki/NTO/ИЗ/construct/scripts')
import importlib, gost, drawings
importlib.reload(gost); importlib.reload(drawings)
from matplotlib.backends.backend_pdf import PdfPages
gost.PREVIEW_DIR="/tmp/claude-1005/-home-semen-baki--claude-spares-spare-2wr1s7/0abca52d-d765-47b1-a39e-0f830dac5262/scratchpad/prev"
import os; os.makedirs(gost.PREVIEW_DIR,exist_ok=True); gost._PCOUNT=0
with PdfPages(gost.PREVIEW_DIR+"/test.pdf") as pdf:
    for fn in FUNCS: getattr(drawings,fn)(pdf)
