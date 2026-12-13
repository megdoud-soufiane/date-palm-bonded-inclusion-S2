"""Approximate 1D observation operator, not the original 2D DIC algorithm."""
import csv, json
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
cases={'hole_base':'hole_surface.csv','plug_base':'plug_surface.csv','hole_fine':'refined/HOLE_FINE_surface.csv','plug_fine':'refined/PLUG_FINE_surface.csv','hole_n32z14':'N32Z14/HOLE_N32Z14_SOLVE_surface.csv','plug_n32z14':'N32Z14/PLUG_N32Z14_SOLVE_surface.csv'}
out={}
for name,path in cases.items():
    with (P/path).open(newline='') as f: rows=list(csv.DictReader(f))
    curves=[]
    for sign in [-1,1]:
        for zsign in [-1,1]:
            v=sorted((abs(float(r['y_mm'])),float(r['E11_mean_host'])) for r in rows if float(r['y_mm'])*sign>0 and float(r['z_mm'])*zsign>0)
            curves.append((np.array([x for x,_ in v]),np.array([y for _,y in v])))
    metrics={}
    for window in [0.,0.5,1.3]:
        # Use a fixed common range. Endpoints stay outside the bore for all windows.
        y=np.linspace(10.65,49.0,384); offs=np.linspace(-window/2,window/2,41) if window else [0.]
        vals=np.mean([np.mean([np.interp(y+o,x,v) for o in offs],axis=0) for x,v in curves],axis=0)
        q=10/y; X=np.column_stack((np.ones_like(q),q*q,q**4)); coef=np.linalg.lstsq(X,vals,rcond=None)[0]
        a,b,c=coef; edge=a+b+c
        metrics[str(window)]={'fit_farfield':float(a),'fit_edge':float(edge),'fit_K':float(edge/a),'nominal_K':float(edge/(160/52500.)),'fit_residual_rms_microstrain':float(np.sqrt(np.mean((X@coef-vals)**2))*1e6),'sample_range_mm':[10.65,49.0],'window_mm':window}
    out[name]=metrics
(P/'N32Z14'/'measurement_matching_three_meshes.json').write_text(json.dumps(out,indent=2)); print(json.dumps(out,indent=2))
