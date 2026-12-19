"""Logos vetorizados (potrace) -> poligonos shapely (x para a direita, y para cima), largura 1."""
import os, numpy as np, potrace
from PIL import Image
from shapely.geometry import Polygon
from shapely.ops import unary_union

FONTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'mecanica-e-firmware-v1', 'logo', 'fontes')

def _mask_seta():
    from psd_tools import PSDImage
    img = PSDImage.open(os.path.join(FONTES, 'SETA_Logo-01.psd')).composite().convert('RGBA')
    a = np.array(img).astype(float); ink = ((a[..., 2] - a[..., 0]) > 40) & (a[..., 3] > 127)
    return ink
def _mask_ufmt():
    im = Image.open(os.path.join(FONTES, 'ufmt-logo.png')).convert('RGBA')
    im = im.resize((im.width*6, im.height*6), Image.LANCZOS)
    a = np.array(im).astype(float); ink = ((a[..., 2] - a[..., 0]) > 60) & (a[..., 3] > 127)
    return ink

def _bez(p0, c1, c2, p1, n=12):
    t = np.linspace(0, 1, n)[1:, None]
    return (1-t)**3*p0 + 3*(1-t)**2*t*c1 + 3*(1-t)*t**2*c2 + t**3*p1

def polys(name):
    ink = _mask_seta() if name == 'seta' else _mask_ufmt()
    ys, xs = np.where(ink)
    m = np.pad(ink[ys.min():ys.max()+1, xs.min():xs.max()+1], 4)
    H, W = m.shape
    path = potrace.Bitmap(~m).trace(turdsize=80, alphamax=1.0, opticurve=True, opttolerance=0.2)
    rings = []
    for c in path:
        pts = [np.array([c.start_point.x, c.start_point.y])]
        cur = pts[0]
        for seg in c:
            if seg.is_corner:
                pts += [np.array([seg.c.x, seg.c.y]), np.array([seg.end_point.x, seg.end_point.y])]
            else:
                pts += list(_bez(cur, np.array([seg.c1.x, seg.c1.y]), np.array([seg.c2.x, seg.c2.y]), np.array([seg.end_point.x, seg.end_point.y])))
            cur = np.array([seg.end_point.x, seg.end_point.y])
        P = np.array(pts); P[:, 1] = H - P[:, 1]          # y para cima
        rings.append(Polygon(P).buffer(0))
    g = rings[0]
    for r in rings[1:]: g = g.symmetric_difference(r)      # regra par-impar
    minx, miny, maxx, maxy = g.bounds
    from shapely import affinity
    g = affinity.translate(g, -(minx+maxx)/2, -(miny+maxy)/2)
    g = affinity.scale(g, 1/(maxx-minx), 1/(maxx-minx), origin=(0, 0))
    return g.simplify(0.0004)   # largura 1
