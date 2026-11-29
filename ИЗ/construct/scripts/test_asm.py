import sys; sys.path.insert(0,'/home/semen_baki/NTO/ИЗ/construct/scripts')
import importlib, gost, asmdraw, balance
importlib.reload(gost); importlib.reload(asmdraw)
from matplotlib.backends.backend_pdf import PdfPages
gost.PREVIEW_DIR="/tmp/claude-1005/-home-semen-baki--claude-spares-spare-2wr1s7/0abca52d-d765-47b1-a39e-0f830dac5262/scratchpad/prev"
gost._PCOUNT=50
bal=balance.compute()
with PdfPages(gost.PREVIEW_DIR+"/asm.pdf") as pdf:
    if 'asm' in WHAT: asmdraw.dw_assembly(pdf, 0.52)
    if 'mount' in WHAT: asmdraw.dw_mount(pdf, bal, 48, 36)
    if 'spec' in WHAT: asmdraw.dw_spec(pdf)
