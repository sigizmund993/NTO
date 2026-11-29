# -*- coding: utf-8 -*-
"""Полная сборка: STEP, PDF (спецификация, СБ, детали, МЧ, ПЗ), MP4, ZIP.
Запуск: QT_QPA_PLATFORM=offscreen freecadcmd -c "STAGES=[...]; exec(open('.../build_all.py').read())" """
import sys, os, json, zipfile, importlib
sys.path.insert(0, '/home/semen_baki/NTO/ИЗ/construct/scripts')
import config; importlib.reload(config)
import gost
gost.TB['dev'] = config.FIO
gost.TB['date'] = ""
OUTD = "/home/semen_baki/NTO/ИЗ/construct/out"
FINAL = OUTD + "/final"; os.makedirs(FINAL, exist_ok=True); os.makedirs(OUTD + "/img", exist_ok=True)
STEPF = FINAL + f"/Модель_{config.PID}_.step"
PDFF = FINAL + f"/Конструкторская_документация_{config.PID}_.pdf"
MP4F = FINAL + f"/Демонстрация_{config.PID}_.mp4"
ZIPF = OUTD + f"/{config.PID}.zip"
STAGES = globals().get('STAGES', ['video', 'pdf', 'zip'])
import model, balance
bal = balance.compute()
H1, H2 = round(bal['H1']), round(bal['H2'])
if 'video' in STAGES:
    import video
    video.make_stills()
    n = video.run(MP4F)
    print("video frames", n)
if 'pdf' in STAGES:
    from matplotlib.backends.backend_pdf import PdfPages
    import drawings, asmdraw, pz
    gost.PREVIEW_DIR = None
    m = json.load(open('/home/semen_baki/NTO/ИЗ/construct/scripts/mass.json'))
    m_grip = sum(r['m'] for r in m['rows'] if r['key'] not in ('scr_m5', 'wash_m5'))
    with PdfPages(PDFF) as pdf:
        d = pdf.infodict(); d['Title'] = "Захват адаптивный ТНПА - конструкторская документация"; d['Author'] = config.FIO
        asmdraw.dw_spec(pdf)
        asmdraw.dw_assembly(pdf, m_grip)
        drawings.dw_base(pdf); drawings.dw_plate(pdf, True); drawings.dw_plate(pdf, False); drawings.dw_jaw(pdf)
        drawings.dw_screw(pdf); drawings.dw_nut(pdf, False); drawings.dw_nut(pdf, True); drawings.dw_rod(pdf)
        drawings.dw_bushing(pdf); drawings.dw_gear(pdf, True); drawings.dw_gear(pdf, False); drawings.dw_spring(pdf)
        drawings.dw_adapter(pdf); drawings.dw_foam(pdf, H1, H2, bal['Zf'])
        asmdraw.dw_mount(pdf, bal, H1, H2)
        pz.build(pdf, OUTD + "/img/")
    print("pdf ok")
if 'zip' in STAGES:
    with zipfile.ZipFile(ZIPF, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in (PDFF, STEPF, MP4F):
            z.write(f, os.path.basename(f))
    print("zip ok", ZIPF)
