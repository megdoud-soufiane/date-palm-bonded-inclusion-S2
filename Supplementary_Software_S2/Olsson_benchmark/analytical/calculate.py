import csv, json, math
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
CASES = [('Open hole',52.5,.31,0.,.41),('Published low load',52.5,.31,7.4,.41),('Measured tensile host',54.3,.31,7.4,.41),('Nominal bulk plug',52.5,.31,11.7,.30),('Plug nu 0.30',52.5,.31,7.4,.30),('Plug nu 0.45',52.5,.31,7.4,.45),('Plug E -10%',52.5,.31,6.66,.41),('Plug E +10%',52.5,.31,8.14,.41)]

def closed(E, nu, ep, vp):
    m=ep/E
    b2=.5*((1-vp)-(1-nu)*m)/((1-vp)+(1+nu)*m)
    b3=1.5*((1+vp)-(1+nu)*m)/((1+vp)+(3-nu)*m)
    sx=1+b2+b3; sy=-b2+b3/3
    return m,b2,b3,sx-nu*sy,sx

def hill(E, nu, ep, vp):
    S=np.array([[1/E,-nu/E,0],[-nu/E,1/E,0],[0,0,2*(1+nu)/E]])
    C=np.linalg.inv(S); a=np.arange(4096)*2*np.pi/4096
    x,y=np.cos(a),np.sin(a); B=np.zeros((len(a),3,2)); B[:,0,0]=x; B[:,1,1]=y; B[:,2,0]=y; B[:,2,1]=x
    bt=B.swapaxes(1,2); P=np.mean(B@np.linalg.inv(bt@C@B)@bt,axis=0)
    Cp=ep/(1-vp*vp)*np.array([[1,vp,0],[vp,1,0],[0,0,(1-vp)/2]])
    e=np.linalg.solve(np.eye(3)+P@(Cp-C), S@np.array([1.,0,0])); sp=Cp@e
    # At theta=90 degrees traction continuity supplies sigma_yy on the host;
    # tangential strain continuity supplies epsilon_xx on the host.
    exx=(e[0]); sy=sp[1]; sx=E*exx+nu*sy
    return exx*E,sx,sy

def width(D,W,m):
    z=D/W; return ((2+(1-z)**3)/(3*(1-z)))**((1-m**.722)**2.56)

result=[]
for name,E,nu,ep,vp in CASES:
    m,b2,b3,k,ks=closed(E,nu,ep,vp); independent,_,_=hill(E,nu,ep,vp)
    assert abs(k-independent)<1e-9,(name,k,independent)
    y=width(20,99.4,m); obs=3.0 if ep==0 else 2.2
    result.append(dict(case=name,E_host_GPa=E,nu_host=nu,E_plug_GPa=ep,nu_plug=vp,ratio=m,b2=b2,b3=b3,K_strain_infinite=k,K_stress_infinite=ks,Y_20=y,K_strain_estimated_finite=k*y,experiment_normalized=obs,difference_percent=100*(k/obs-1),independent_K=independent))
assert abs(result[0]['K_strain_infinite']-3)<1e-12
assert abs(closed(52.5,.31,52.5,.31)[3]-1)<1e-12
with (OUT/'results.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=result[0]);w.writeheader();w.writerows(result)
print(json.dumps(result,indent=2))
