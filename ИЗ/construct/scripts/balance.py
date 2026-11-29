# -*- coding: utf-8 -*-
"""Расчёт гидростатической балансировки. Координаты - СК ТНПА (Y вверх, Z в нос), B=(0,40,0)."""
import json
RHO_W, RHO_F, G = 1000.0, 70.0, 9.81
B = (0.0, 40.0, 0.0)
FOAM_X, FOAM_W, FOAM_L, FOAM_Y0 = 67.5, 60.0, 70.0, 92.0
def compute(mass_json="/home/semen_baki/NTO/ИЗ/construct/scripts/mass.json"):
    d = json.load(open(mass_json))
    M, Vg, cg, cb = d['M'], d['V'], d['cg'], d['cb']
    Ft = M * G; Fa = RHO_W * Vg * G; W = Ft - Fa
    # моменты относительно B (мм*Н): тангаж - плечи по Z, крен - плечи по X
    Mp = Ft * (cg[2] - B[2]) - Fa * (cb[2] - B[2])
    Mr = Ft * (cg[0] - B[0]) - Fa * (cb[0] - B[0])
    q = (RHO_W - RHO_F) * G            # подъёмная сила 1 м3 пенопласта в воде, Н/м3
    Ff = W                              # суммарная нетто-подъёмная сила блоков
    Vf = Ff / q
    Zf = Mp / Ff + B[2]
    dF = Mr / FOAM_X                    # F1 - F2
    F1 = (Ff + dF) / 2; F2 = (Ff - dF) / 2
    V1 = F1 / q; V2 = F2 / q
    H1 = V1 * 1e9 / (FOAM_W * FOAM_L); H2 = V2 * 1e9 / (FOAM_W * FOAM_L)
    return dict(M=M, Vg=Vg, cg=cg, cb=cb, Ft=Ft, Fa=Fa, W=W, Mp=Mp, Mr=Mr, q=q, Vf=Vf, Zf=Zf,
                F1=F1, F2=F2, V1=V1, V2=V2, H1=H1, H2=H2, Lnos=Mp / W)
if __name__ == "__main__":
    for k, v in compute().items(): print(k, v)
