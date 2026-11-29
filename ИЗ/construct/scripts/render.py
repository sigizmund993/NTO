# -*- coding: utf-8 -*-
"""Рендер набора тел FreeCAD через VTK (offscreen)."""
import vtk
from vtk.util import numpy_support as ns
import numpy as np


def shape_to_polydata(shape, tol=0.08):
    verts, tris = shape.tessellate(tol)
    pts = vtk.vtkPoints()
    pts.SetData(ns.numpy_to_vtk(np.array([[v.x, v.y, v.z] for v in verts], dtype=np.float64), deep=True))
    cells = vtk.vtkCellArray()
    if len(tris):
        arr = np.hstack([np.full((len(tris), 1), 3), np.array(tris)]).astype(np.int64).ravel()
        cells.SetCells(len(tris), ns.numpy_to_vtkIdTypeArray(arr, deep=True))
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(cells)
    nrm = vtk.vtkPolyDataNormals(); nrm.SetInputData(pd); nrm.SetFeatureAngle(35); nrm.SplittingOn(); nrm.Update()
    return nrm.GetOutput()


class Scene:
    def __init__(self, w=1280, h=720, bg=(1, 1, 1)):
        self.ren = vtk.vtkRenderer()
        self.ren.SetBackground(*bg)
        self.ren.SetBackground2(0.82, 0.88, 0.95); self.ren.GradientBackgroundOn()
        self.win = vtk.vtkRenderWindow(); self.win.SetOffScreenRendering(1)
        self.win.AddRenderer(self.ren); self.win.SetSize(w, h); self.win.SetMultiSamples(8)
        self.actors = {}
        lk = vtk.vtkLightKit(); lk.AddLightsToRenderer(self.ren)

    def add(self, key, polydata, color, opacity=1.0, edges=False):
        m = vtk.vtkPolyDataMapper(); m.SetInputData(polydata)
        a = vtk.vtkActor(); a.SetMapper(m)
        p = a.GetProperty(); p.SetColor(*color[:3]); p.SetOpacity(opacity)
        p.SetSpecular(0.25); p.SetSpecularPower(25); p.SetDiffuse(0.85); p.SetAmbient(0.15)
        if edges:
            p.EdgeVisibilityOn(); p.SetEdgeColor(0.2, 0.2, 0.2)
        self.ren.AddActor(a); self.actors[key] = a
        return a

    def set_matrix(self, key, M):
        """M - 4x4 numpy"""
        vm = vtk.vtkMatrix4x4()
        for i in range(4):
            for j in range(4):
                vm.SetElement(i, j, float(M[i][j]))
        self.actors[key].SetUserMatrix(vm)

    def camera(self, pos, focal, up=(0, 1, 0), view_angle=30, parallel_scale=None):
        c = self.ren.GetActiveCamera()
        c.SetPosition(*pos); c.SetFocalPoint(*focal); c.SetViewUp(*up); c.SetViewAngle(view_angle)
        if parallel_scale:
            c.ParallelProjectionOn(); c.SetParallelScale(parallel_scale)
        self.ren.ResetCameraClippingRange()

    def text(self, s, pos=(20, 20), size=26, color=(0.1, 0.1, 0.1), key='text'):
        if key in self.actors:
            self.actors[key].SetInput(s); return
        t = vtk.vtkTextActor(); t.SetInput(s); t.SetPosition(*pos)
        tp = t.GetTextProperty(); tp.SetFontSize(size); tp.SetColor(*color)
        tp.SetFontFamily(vtk.VTK_FONT_FILE)
        tp.SetFontFile("/home/semen_baki/opt/freecad/squashfs-root/usr/share/Mod/TechDraw/Resources/fonts/osifont-lgpl3fe.ttf")
        self.ren.AddActor2D(t); self.actors[key] = t

    def save(self, fn):
        self.win.Render()
        w2i = vtk.vtkWindowToImageFilter(); w2i.SetInput(self.win); w2i.ReadFrontBufferOff(); w2i.Update()
        wr = vtk.vtkPNGWriter(); wr.SetFileName(fn); wr.SetInputConnection(w2i.GetOutputPort()); wr.Write()

    def grab(self):
        self.win.Render()
        w2i = vtk.vtkWindowToImageFilter(); w2i.SetInput(self.win); w2i.ReadFrontBufferOff(); w2i.Update()
        img = w2i.GetOutput()
        w, h, _ = img.GetDimensions()
        a = ns.vtk_to_numpy(img.GetPointData().GetScalars()).reshape(h, w, -1)
        return np.flipud(a)[:, :, :3].copy()
