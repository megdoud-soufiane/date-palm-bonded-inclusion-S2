from pathlib import Path
from collections import Counter
import csv, json, math
import numpy as np
def rows(name):
    with Path('data',name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
bycase=lambda rows:{r['case']:r for r in rows}
primary=bycase(rows('Primary_comparison.csv'))
mod=bycase(rows('Stress_Concentration_Modulus_Ratio_Data.csv'))
benchmark=bycase(rows('Benchmark_Summary.csv'))
angles=rows('Midplane_Interface_Stress_Data.csv')
counts=Counter(r['case'] for r in angles)
assert len(primary)==len(counts)==14 and set(counts.values())=={112}
for k in primary:
    profile=[r for r in angles if r['case']==k]
    assert len(set(r['theta_deg'] for r in profile))==112
    h=max(float(r['sigma_xx_over_sigma_nom']) for r in profile)
    assert abs(h-float(primary[k]['Kt_boundary_mid']))<1e-9
    K=float(primary[k]['Kt_composite_mid_global'])
    assert abs(K-float(mod[k]['Km']))<1e-8
    delta=100*(1-K/float(mod['H_'+k[-1]]['Km']))
    assert abs(delta-float(primary[k]['reduction_global_vs_H_percent']))<1e-6
for ax in 'XY':
    key=min((k for k in primary if k[-1]==ax),key=lambda k:float(mod[k]['Km']))
    pos=json.loads(primary['P70_'+ax]['global_peak_xyz_mm'])
    radius=math.hypot(pos[0]-75,pos[1]);print(ax,key,mod[key]['Km'],mod['H_'+ax]['Km'],radius-3.05)
bdisp={k:100*abs(float(benchmark[k]['analytical_max'])/float(benchmark[k]['abaqus_nodal_max'])-1) for k in primary}
peak=max(bdisp,key=bdisp.get)
print('Peak hoop discrepancy',peak,bdisp[peak])
print('Local 90 degree discrepancy P70_X',100*abs(float(benchmark[peak]['analytical_at_90'])/float(benchmark[peak]['abaqus_at_90'])-1))
assert round(bdisp[peak],2)==6.31
phase=np.arange(4096)*2*np.pi/4096
mx,my=np.cos(phase),np.sin(phase)
B=np.zeros((len(phase),3,2));B[:,0,0]=mx;B[:,1,1]=my;B[:,2,0]=my;B[:,2,1]=mx
bt=B.swapaxes(1,2)
theta=np.deg2rad(np.arange(7200)/20);x,y=np.cos(theta),np.sin(theta)
nn=np.array([x*x,y*y,x*y]).T;tt=np.array([y*y,x*x,-x*y]).T
nt=np.array([-2*x*y,2*x*y,x*x-y*y]).T
s1,s2,gs,nu=4.22900346,1.38699769,0.55385667,0.30689556
maxerr=0.
for ax in 'XY':
    sx,sy=(s1,s2) if ax=='X' else (s2,s1)
    S=np.array([[1/sx,-nu/s1,0],[-nu/s1,1/sy,0],[0,0,1/gs]])
    C=np.linalg.inv(S);P=np.mean(B@np.linalg.inv(bt@C@B)@bt,axis=0)
    sinf=np.array([1.,0,0]); einf=S@sinf
    for k,r in benchmark.items():
        if k[-1]!=ax:continue
        ep=float(r['Ep_GPa'])
        Cp=ep/(1-0.30**2)*np.array([[1,0.3,0],[0.3,1,0],[0,0,(1-0.3)/2]])
        e=np.linalg.solve(np.eye(3)+P@(Cp-C),einf);sl=Cp@e
        sn=x*x*sl[0]+y*y*sl[1]+2*x*y*sl[2]
        tau=x*y*(sl[1]-sl[0])+(x*x-y*y)*sl[2]
        sbase=sn[:,None]*nn+tau[:,None]*nt
        h=((tt@e)-np.einsum('ni,ni->n',tt,sbase@S.T))/np.einsum('ni,ni->n',tt,tt@S.T)
        maxerr=max(maxerr,abs(h.max()-float(r['analytical_max'])), abs(h[1800]-float(r['analytical_at_90'])))
print('Independent planar computation, maximum absolute difference in peak or 90deg ratio',maxerr); assert maxerr<2e-6
follow=[r for r in rows('Followup_metrics.csv') if r['case']=='P139_Y']
change=[r for r in rows('Followup_changes.csv') if r['case']=='P139_Y']
km=[float(r['Km']) for r in follow]; assert len(follow)==6 and len(change)==5
print('P139_Y mesh extrema and max change',min(km),max(km),max(abs(float(r['Km_change_percent'])) for r in change))
trials=rows('Pilot_section_forces.csv')
print('Max section error (%)',max(abs(float(r['section_Fx_N'])/108-1)*100 for r in trials))
values=[r for r in rows('Method_metrics.csv') if r['face']=='top' and r['metric']=='shear_mean']
for m in ['radial','nodal']:
    print('Max side discrepancy',m,max(float(r['profile_gap_pct_of_matrix_peak']) for r in values if r['method']==m))
res=bycase([r for r in rows('Followup_changes.csv') if r['coarse']=='M28Z14E' and r['fine']=='M28Z18E'])
print('Outer-layer shear changes',[(k,r['avg_edge_shear_change_percent']) for k,r in res.items()])
print('Coupons mean/sample SD',np.mean([1.387,1.382,1.368,1.379,1.376]),np.std([1.387,1.382,1.368,1.379,1.376],ddof=1),'reciprocal poisson=',nu*s2/s1)

