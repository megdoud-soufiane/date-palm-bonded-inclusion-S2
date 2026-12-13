"""Render manuscript Figure 4 from its fourteen archived FE profiles.

The two vector surfaces use one orthographic camera, logarithmic modulus
coordinate and quantitative colour scale. Only the seven original profiles
are traced in dark ink. Vertices at 360 degrees repeat the 0-degree node
to close the circular profile. Intermediate strips are display interpolation.
"""
from collections import defaultdict
import csv
import math
import shutil
import subprocess
from pathlib import Path

from reportlab.lib.colors import HexColor
from build_quantitative_figures import ASSETS, ROOT, new, put, line

WIDTH, HEIGHT = 456, 224
INK, PROFILE, MESH = "#17222F", "#142B3B", "#32596B"
GRID = "#CFD8E0"
# Ordered by stress. Stops use fixed ratios for both orientations.
STOPS = [(0, "#303078"), (.65, "#2156A2"), (1.25, "#1579B0"),
         (1.9, "#008E91"), (2.55, "#37A571"), (3.25, "#A6BF3D"),
         (4, "#F4B72B")]
RGB = [(v, HexColor(col).rgb()) for v, col in STOPS]
ANGLE_TICKS = (0, 90, 180, 270, 360)
MOD_TICKS = (.1, 1, 10, 70)

def load_data():
    groups = defaultdict(lambda: defaultdict(list))
    with (ROOT/"data"/"Midplane_Interface_Stress_Data.csv").open(encoding="utf-8-sig",newline="") as stream:
        for r in csv.DictReader(stream):
            assert r["mesh"]=="M28Z10" and float(r["z_mm"])==0 and float(r["sigma_nom_MPa"])==1
            s=float(r["sigma_xx_over_sigma_nom"])
            assert math.isclose(s,float(r["sigma_xx_composite_MPa"])/float(r["sigma_nom_MPa"]))
            assert 0 <= s <= 4
            groups[r["orientation"]][float(r["E_plug_GPa"])].append((float(r["theta_deg"]),s))
    assert set(groups)=={"X","Y"} and sorted(groups["X"])==sorted(groups["Y"])
    angles=None
    for rows in groups.values():
        assert len(rows)==7
        for a in rows.values():
            a.sort()
            current=[t for t,_ in a]
            assert len(set(current))==len(current)==112 and current[0]==0 and current[-1]<360
            if angles is None: angles=current
            assert current==angles
            a.append((360.0,a[0][1]))
    return groups

def colour(value):
    for (v0,c0),(v1,c1) in zip(RGB,RGB[1:]):
        if value<=v1:
            t=max(0,(value-v0)/(v1-v0))
            return tuple(a+(b-a)*t for a,b in zip(c0,c1))
    return RGB[-1][1]

def quadrilateral(c,coords,rgb):
    path=c.beginPath()
    path.moveTo(*coords[0])
    for xy in coords[1:]:path.lineTo(*xy)
    path.close()
    c.setFillColorRGB(*rgb)
    c.setStrokeColorRGB(*rgb)
    c.setLineWidth(.11)
    c.drawPath(path,stroke=1,fill=1)

def rotated(c,x,y,angle,text,fontsize):
    c.saveState();c.translate(x,y);c.rotate(angle)
    put(c,0,0,text,"center",fontsize,INK,True)
    c.restoreState()

def panel(c,left,axis,rows):
    # Angles increase to the right, while log-modulus recedes into the page.
    def proj(angle,depth,stress):
        a=angle/360
        return (left+125*a+42*depth,61-6*a+37*depth+24.5*stress)
    def depth(ep):
        return math.log10(ep/.1)/math.log10(70/.1)
    side="(a)   X   Fibre-parallel" if axis=="X" else "(b)   Y   Fibre-transverse"
    put(c,left-16,208,side,size=10.8,bold=True)
    for z in range(5):
        line(c,[proj(0,0,z),proj(0,1,z),proj(360,1,z)],GRID,.48)
    for angle in ANGLE_TICKS:
        line(c,[proj(angle,0,0),proj(angle,1,0),proj(angle,1,4)],GRID,.42)
    for mod in MOD_TICKS:
        y=depth(mod)
        line(c,[proj(0,y,0),proj(360,y,0)],GRID,.42)
    ordered=sorted(rows)
    tt=[t for t,_ in rows[ordered[0]]]
    vals=[[s for _,s in rows[m]] for m in ordered]
    # Render from the far wall towards the reader so nearer parts hide farther ones.
    corner_guides=[i for i,t in enumerate(tt) if abs(t/45-round(t/45))<1e-6]
    def path_for_profile(level):
        return [proj(t,depth(ordered[level]),z) for t,z in zip(tt,vals[level])]
    line(c,path_for_profile(6),PROFILE,.73)
    subdivisions=16
    for level in range(5,-1,-1):
        yf,yb=depth(ordered[level]),depth(ordered[level+1])
        lo,hi=vals[level],vals[level+1]
        for k in range(subdivisions-1,-1,-1):
            f0,f1=k/subdivisions,(k+1)/subdivisions
            y0,y1=yf+f0*(yb-yf),yf+f1*(yb-yf)
            lower=[v+(u-v)*f0 for v,u in zip(lo,hi)]
            upper=[v+(u-v)*f1 for v,u in zip(lo,hi)]
            for j in range(len(tt)-1):
                z0,z1,z2,z3=lower[j],lower[j+1],upper[j+1],upper[j]
                quadrilateral(c,[proj(tt[j],y0,z0),proj(tt[j+1],y0,z1),
                                 proj(tt[j+1],y1,z2),proj(tt[j],y1,z3)],
                              colour((z0+z1+z2+z3)/4))
            for j in corner_guides:
                line(c,[proj(tt[j],y0,lower[j]),proj(tt[j],y1,upper[j])],MESH,.32)
        line(c,path_for_profile(level),PROFILE,.7)
    for target in (90,270):
        j=next(i for i,t in enumerate(tt) if abs(t-target)<1e-6)
        z=vals[0][j]
        c.setFillColorRGB(*colour(z))
        c.setStrokeColor(HexColor(INK))
        c.setLineWidth(.58)
        c.circle(*proj(tt[j],0,z),1.45,fill=1,stroke=1)
    line(c,[proj(0,0,4),proj(0,0,0),proj(360,0,0),proj(360,1,0)],INK,1.17)
    for z in range(5):
        x,y=proj(0,0,z)
        line(c,[(x-2.8,y),(x,y)],INK,.8)
        put(c,x-4.5,y-2.6,str(z),"right",8.3,INK,True)
    for angle in ANGLE_TICKS:
        x,y=proj(angle,0,0)
        line(c,[(x,y),(x-.9,y-2.8)],INK,.8)
        put(c,x-.8,y-11.5,str(angle),"center",8.1,INK,True)
    for mod in MOD_TICKS:
        x,y=proj(360,depth(mod),0)
        line(c,[(x,y),(x+2.3,y-.85)],INK,.8)
        put(c,x+5.5,y-1.5,f"{mod:g}",size=8.1,color=INK,bold=True)
    rotated(c,left-17,110,90,"Axial stress ratio",8.9)
    put(c,left+59,30.5,"Interface angle (degrees)","center",8.9,INK,True)
    rotated(c,left+163,57,41.4,"Modulus (GPa)",8.6)

def render():
    ds=load_data()
    c=new("angular-axial",HEIGHT)
    c.setTitle("Composite-side midplane axial stress around the bonded inclusion")
    c.setLineJoin(1)
    panel(c,30,"X",ds["X"])
    panel(c,258,"Y",ds["Y"])
    x,y,w,h=208,13,116,5.5
    for i in range(256):
        c.setFillColorRGB(*colour(4*(i+.5)/256))
        c.rect(x+w*i/256,y,w/256+.03,h,fill=True,stroke=False)
    c.setStrokeColor(HexColor(INK));c.setLineWidth(.48)
    c.rect(x,y,w,h,fill=False,stroke=True)
    put(c,x-9,y+.2,"Axial / nominal stress","right",8.3,INK,True)
    for n in range(5):
        xx=x+n*w/4
        line(c,[(xx,y),(xx,y-2.0)],INK,.6)
        put(c,xx,y-10,str(n),"center",7.8,INK,True)
    c.showPage();c.save()
    pdf=ASSETS/"angular-axial.pdf"
    subprocess.run([shutil.which("pdftoppm") or "pdftoppm","-r","600","-singlefile",
                    "-png",str(pdf),str(pdf.with_suffix(""))],check=True)

if __name__=="__main__":
    render()

