"""Build Figures 3, 6 and 8 and Supplementary Figure S3 from the archived tables.

Run from the project root with Python, Pillow, ReportLab and Poppler's pdftoppm.
The PDFs retain vector text and markers. Use the PNGs for the Word manuscript.
"""
import csv
import math
import shutil
import subprocess
from pathlib import Path

import reportlab
from PIL import Image
from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "figures"
WIDTH = 456
INK, MUTED, GRID = "#18252C", "#475B65", "#D8E0E2"
XCOL, YCOL = "#19529B", "#A64017"
FE, THEORY = "#20528B", "#A03A19"
FONT = Path(reportlab.__file__).resolve().parent / "fonts"
for name, filename in (("Chart", "Vera.ttf"), ("ChartBold", "VeraBd.ttf")):
    pdfmetrics.registerFont(TTFont(name, str(FONT / filename)))

def data(name):
    with (ROOT / "data" / name).open(newline="", encoding="utf-8-sig") as inp:
        return list(csv.DictReader(inp))

def put(c, x, y, txt, align="left", size=8.4, color=INK, bold=False):
    c.setFont("ChartBold" if bold else "Chart", size)
    c.setFillColor(HexColor(color))
    method = {"left": c.drawString, "right": c.drawRightString, "center": c.drawCentredString}
    method[align](x, y, txt)

def line(c, points, color=INK, width=.65, dash=()):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(width)
    c.setDash(dash)
    path = c.beginPath()
    path.moveTo(*points[0])
    for pt in points[1:]:
        path.lineTo(*pt)
    c.drawPath(path, stroke=1, fill=0)
    c.setDash()

def mark(c, x, y, kind, color, radius=2.5, hollow=False):
    c.setStrokeColor(HexColor(color))
    c.setFillColor(white if hollow else HexColor(color))
    c.setLineWidth(.95)
    if kind == "circle":
        c.circle(x, y, radius, stroke=1, fill=1)
    else:
        verts = [(x,y+radius),(x+radius,y),(x,y-radius),(x-radius,y)]
        pp=c.beginPath()
        pp.moveTo(*verts[0])
        for vertex in verts[1:]:
            pp.lineTo(*vertex)
        pp.close()
        c.drawPath(pp, fill=1, stroke=1)

def linear(val, limits, span):
    lo, hi=limits
    start, end=span
    return start+(end-start)*(val-lo)/(hi-lo)

def logscale(v, limits, span):
    return linear(math.log10(v), tuple(math.log10(x) for x in limits), span)

def ylabel(c,x,y,text):
    c.saveState()
    c.translate(x,y)
    c.rotate(90)
    put(c,0,0,text,"center",9)
    c.restoreState()

def ygrid(c,left,right,bottom,top,lim,yticks,labels=True):
    for tick in yticks:
        pos=linear(tick,lim,(bottom,top))
        line(c,[(left,pos),(right,pos)],GRID,.55)
        if labels:
            put(c,left-5,pos-3,f"{tick:g}","right")
    line(c,[(left,bottom),(right,bottom)])
    line(c,[(left,bottom),(left,top)])

def xtick(c, x, y, label):
    line(c,[(x,y),(x,y-3)])
    put(c,x,y-13,label,"center")

def new(name,height):
    return canvas.Canvas(str(ASSETS/(name+".pdf")),pagesize=(WIDTH,height), pageCompression=1)

def finish(c, name):
    c.showPage()
    c.save()
    poppler=shutil.which("pdftoppm")
    if not poppler:
        raise RuntimeError("pdftoppm must be available for the Word illustration.")
    subprocess.run([poppler,"-r","300","-singlefile","-png",str(ASSETS/(name+".pdf")),str(ASSETS/name)],check=True)

def axial():
    records=data("Stress_Concentration_Modulus_Ratio_Data.csv")
    assert len(records)==16
    c=new("axial",180)
    z0,z1=37,146
    limits=(.8,4.45)
    fy=lambda k:linear(k,limits,(z0,z1))
    colors={"X":XCOL,"Y":YCOL}
    styles={"X":"circle","Y":"diamond"}
    ygrid(c,38,100,z0,z1,limits,(1,2,3,4))
    ygrid(c,126,443,z0,z1,limits,(1,2,3,4),False)
    ylabel(c,11,92,"Midplane axial concentration")
    put(c,37,161,"(a)  Open hole",bold=True,size=9.2)
    put(c,126,161,"(b)  Bonded plugs",bold=True,size=9.2)
    for axis,pos in (("X",53),("Y",85)):
        ctrl=next(r for r in records if r["case"]=="H_"+axis)
        mark(c,pos,fy(float(ctrl["Km"])),styles[axis],colors[axis],3)
        xtick(c,pos,z0,axis)
    axislim=(.017,65)
    fx=lambda val:logscale(val,axislim,(126,443))
    line(c,[(fx(1),z0),(fx(1),z1)],MUTED,.65,(3,2))
    for v,txt in [(.02,"0.02"),(.1,"0.1"),(1,"1"),(10,"10"),(50,"50")]:
        xtick(c,fx(v),z0,txt)
    for axis in ("X","Y"):
        a=sorted((r for r in records if float(r["ratio"])>0 and r["case"].endswith(axis)),key=lambda r:float(r["ratio"]))
        assert len(a)==7
        pts=[(fx(float(r["ratio"])),fy(float(r["Km"]))) for r in a]
        line(c,pts,colors[axis],1.2,() if axis=="X" else (4,2))
        for pt in pts:
            mark(c,*pt,styles[axis],colors[axis],2.3 if axis=="X" else 2.7)
    for pos,axis,text in ((266,"X","X   fibre-parallel"),(357,"Y","Y   fibre-transverse")):
        mark(c,pos,164,styles[axis],colors[axis])
        put(c,pos+7,161,text,size=8.1)
    put(c,285,6,"Plug-to-plate axial modulus ratio (log scale)","center",9)
    finish(c,"axial")

ANCHORS = [(0.0,"#420E50"),(.2,"#433E85"),(.4,"#276E8B"),(.6,"#188574"),(.8,"#60BA65"),(1.0,"#F4E552")]
def palette(t):
    x=max(0,min(1,t))
    for (a,c1),(b,c2) in zip(ANCHORS,ANCHORS[1:]):
        if x<=b:
            u=(x-a)/(b-a)
            return tuple(round(int(c1[i:i+2],16)*(1-u)+int(c2[i:i+2],16)*u) for i in (1,3,5))
    raise AssertionError

def heatmap():
    rr=data("Midplane_Interface_Stress_Data.csv")
    c=new("angular-axial-map",181)
    y0=40
    cell_h=12.7
    nrows=7
    top=y0+nrows*cell_h
    w=166
    mods=[.1,.5,1.38699768750038,1.51,4.22900346320751,10.,70.]
    for panel,(axis,left) in enumerate((("X",52),("Y",272))):
        put(c,left,155,("(a)  X, fibre-parallel" if axis=="X" else "(b)  Y, fibre-transverse"),size=9.4,bold=True)
        groups=sorted({float(r["E_plug_GPa"]) for r in rr if r["orientation"]==axis})
        assert len(groups)==7
        for k,(mod,expected) in enumerate(zip(groups,mods)):
            assert abs(mod-expected)<.002
            a=sorted((r for r in rr if r["orientation"]==axis and float(r["E_plug_GPa"])==mod),key=lambda x:float(x["theta_deg"]))
            assert len(a)==112
            angles=[float(r["theta_deg"]) for r in a]
            vals=[float(r["sigma_xx_over_sigma_nom"]) for r in a]
            assert angles[0]==0 and angles[-1]<360 and min(vals)>=0 and max(vals)<=4
            # A circular nearest-node rule preserves the nonuniform angular sampling.
            bounds=[0]+[(angles[i]+angles[i+1])/2 for i in range(111)]+[(angles[-1]+360)/2,360.]
            cells=vals+[vals[0]]
            im=Image.new("RGB",(1660,1))
            pix=[]
            j=0
            for px in range(im.width):
                angle=(px+.5)*360/im.width
                while angle>=bounds[j+1]: j+=1
                pix.append(palette(cells[j]/4))
            im.putdata(pix)
            y=top-(k+1)*cell_h
            c.drawImage(ImageReader(im),left,y+.28,width=w,height=cell_h-.56)
            put(c,left-4,y+cell_h/2-2.9,f"{mod:.3f}".rstrip("0").rstrip("."),"right",8.0)
        for a in (0,90,180,270,360):
            xtick(c,left+w*a/360,y0,str(a))
        put(c,left+w/2,9,"Angle from global +x (degrees)","center",8.7)
    ylabel(c,10,(top+y0)/2,"Plug modulus (GPa)")
    # Shared scale is horizontal. Integer tick positions are explicit.
    sx,sw=312,104
    grad=Image.new("RGB",(512,1))
    grad.putdata([palette(i/511) for i in range(512)])
    c.drawImage(ImageReader(grad),sx,138,width=sw,height=5.4)
    put(c,sx-8,137,"Axial / nominal stress","right",8.2)
    for t in (0,1,2,3,4):
        x=sx+t*sw/4
        line(c,[(x,143.5),(x,145.5)],INK,.45)
        put(c,x,147,str(t),"center",7.5)
    finish(c,"angular-axial-map")

def benchmark():
    rr=data("Benchmark_Summary.csv")
    c=new("benchmark",180)
    z0,z1=36,136
    ylim=(0,4.5)
    fy=lambda v:linear(v,ylim,(z0,z1))
    ytick=(0,1,2,3,4)
    ylabel(c,9,85,"Peak hoop stress / nominal stress")
    for panel,(axis,left) in enumerate((("X",29),("Y",251))):
        right=left+193
        ygrid(c,left,right,z0,z1,ylim,ytick)
        split=left+28
        line(c,[(split,z0),(split,z1)],MUTED,.6,(2,2))
        cx=left+12
        ctrl=next(r for r in rr if r["case"]=="H_"+axis)
        xtick(c,cx,z0,"Hole")
        fx=lambda v:logscale(v,(.017,67),(split+8,right))
        for tick,label in ((.02,"0.02"),(.1,"0.1"),(1,"1"),(10,"10"),(50,"50")):
            xtick(c,fx(tick),z0,label)
        a=[r for r in rr if r["axis"]==axis and float(r["ratio"])>0]
        assert len(a)==7
        pairs=[(cx,float(ctrl["abaqus_at_90"]),float(ctrl["analytical_at_90"]))]+[(fx(float(r["ratio"])),float(r["abaqus_nodal_max"]),float(r["analytical_max"])) for r in a]
        for x,fe,theory in pairs:
            mark(c,x,fy(fe),"circle",FE,3.0,True)
            mark(c,x,fy(theory),"diamond",THEORY,1.55)
        stiffest=max(a,key=lambda r:float(r["Ep_GPa"]))
        put(c,right-3,123,"70 GPa plug",align="right",size=8.0,bold=True)
        put(c,right-3,112,"FE %.4f" % float(stiffest["abaqus_nodal_max"]),align="right",size=8.0,color=FE)
        put(c,right-3,102,"Analytical %.4f" % float(stiffest["analytical_max"]),align="right",size=8.0,color=THEORY)
        put(c,left,144,"(a)  X, fibre-parallel" if panel==0 else "(b)  Y, fibre-transverse",bold=True,size=9.25)
    for pos,color,kind,txt in [(148,FE,"circle","Finite plate, FE"),(259,THEORY,"diamond","Infinite plate, analytical")]:
        mark(c,pos,167,kind,color,3 if kind=="circle" else 1.8,kind=="circle")
        put(c,pos+7,164,txt,size=8.6)
    put(c,229,6,"Plug-to-plate axial modulus ratio (log scale for filled holes)","center",9)
    finish(c,"benchmark")

def convergence():
    rr={r["mesh"]:float(r["Km"]) for r in data("Followup_metrics.csv") if r["case"]=="P139_Y"}
    assert len(rr)==6
    pairs=[("M24Z6","M28Z6","in-plane; 0.50 mm",XCOL),
           ("M28Z10","M32Z10","in-plane; 0.30 mm",XCOL),
           ("M28Z6","M28Z10","0.50 to 0.30 mm",YCOL),
           ("M28Z10","M28Z14E","0.30 to 0.10 mm",YCOL),
           ("M28Z14E","M28Z18E","0.10 to 0.06 mm",YCOL)]
    c=new("p139-convergence",174)
    lo,hi=1e-5,.1
    left,right=225,429
    fx=lambda v:logscale(v,(lo,hi),(left,right))
    rows_y=[126,107,78,59,40]
    for val,lab in ((1e-5,"0.00001"),(.0001,"0.0001"),(.001,"0.001"),(.01,"0.01"),(.1,"0.1")):
        xx=fx(val)
        line(c,[(xx,33),(xx,137)],GRID,.5)
        xtick(c,xx,32,lab)
    line(c,[(left,32),(right,32)])
    put(c,4,150,"Compared meshes",size=9.2,bold=True)
    put(c,122,150,"Outer layer / refinement",size=8.3,bold=True)
    line(c,[(4,93),(438,93)],GRID,.55)
    for i,((a,b,descr,color),y) in enumerate(zip(pairs,rows_y)):
        diff=100*abs(rr[b]-rr[a])/abs(rr[b])
        x=fx(diff)
        put(c,4,y-3,f"{a} to {b}",size=8.5)
        put(c,122,y-3,descr,size=8.15,color=MUTED)
        mark(c,x,y,"circle" if i<2 else "diamond",color,2.9)
        near_right=x>right-38
        put(c,x-6 if near_right else x+6,y+3,f"{diff:.3g}","right" if near_right else "left",8.0,color)
    put(c,328,2,"Absolute change in Km (% of finer result, log scale)","center",8.9)
    finish(c,"p139-convergence")

if __name__ == "__main__":
    axial()
    heatmap()
    benchmark()
    convergence()

