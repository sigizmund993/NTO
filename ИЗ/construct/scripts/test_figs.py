import sys; sys.path.insert(0,'/home/semen_baki/NTO/ИЗ/construct/scripts')
import gost, figs, pz, balance
from gost import Sheet
from matplotlib.backends.backend_pdf import PdfPages
SP="/tmp/claude-1005/-home-semen-baki--claude-spares-spare-2wr1s7/0abca52d-d765-47b1-a39e-0f830dac5262/scratchpad/"
gost.PREVIEW_DIR=SP+"figs"; import os; os.makedirs(gost.PREVIEW_DIR,exist_ok=True); gost._PCOUNT=0
bal=balance.compute()
with PdfPages(SP+"figs/f.pdf") as pdf:
    sh=Sheet("A4",title_form=3,desig="test",sheet=1)
    for (fn,y,h) in ((figs.fig_states,220,50),(figs.fig_dock,140,72),(pz.fig_mount,55,72)):
        sh.rect(25,y,200,y+h,w=0.1); fn(sh,25,y,175,h)
    sh.save(pdf)
    sh=Sheet("A4",title_form=3,desig="test",sheet=2)
    sh.rect(25,150,200,248,w=0.1); figs.fig_hydro(sh,25,150,175,98,bal)
    sh.save(pdf)
