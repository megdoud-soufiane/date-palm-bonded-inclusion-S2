"""Generate editable tables from the archived concentration, mesh and patch records."""
import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"
SECTIONS=ROOT/"sections"
MESHES=("M24Z6","M28Z6","M28Z10","M32Z10","M28Z14E","M28Z18E")
PILOTS=("P01_X","P70_Y")

def rows(name):
    with (DATA/name).open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))

def fmt(r,k,n=4):
    return f"{float(r[k]):.{n}f}"

def esc(s):
    return s.replace("_",r"\_")

def tab(name,head,body):
    lines=[r"\begin{tabular}{l"+"r"*(len(head)-1)+"}",r"\toprule"," & ".join(head)+r" \\",r"\midrule"]
    for row in body:
        assert len(row)==len(head)
        lines.append(" & ".join(row)+r" \\")
    lines.extend([r"\bottomrule",r"\end{tabular}"])
    (SECTIONS/(name+".tex")).write_text("\n".join(lines)+"\n",encoding="utf-8")

def generate():
    k={r["case"]:float(r["Km"]) for r in rows("Stress_Concentration_Modulus_Ratio_Data.csv")}
    h={r["case"]:r for r in rows("Benchmark_Summary.csv")}
    body=[]
    for stem in ("H","P01","P05","P139","P151","P423","P10","P70"):
        c=[stem+"_"+o for o in "XY"]
        row=["Open hole" if stem=="H" else fmt(h[c[0]],"Ep_GPa",3)]
        row += [f"{k[i]:.4f}" for i in c]
        row += [f"{100*(1-k[i]/k['H_'+i[-1]]):.2f}" for i in c]
        row += [fmt(h[i],"abaqus_at_90") for i in c]
        row += ["---" if stem=="H" else fmt(h[i],"abaqus_nodal_max") for i in c]
        body.append(row)
    tab("primary_table",[r"$E_p$",r"$K_m^X$",r"$K_m^Y$",r"$\Delta_X$",r"$\Delta_Y$",
                         r"$h_{90}^X$",r"$h_{90}^Y$",r"$H_{\max}^X$",r"$H_{\max}^Y$"],body)
    records={r["mesh"]:r for r in rows("Followup_metrics.csv") if r["case"]=="P139_Y"}
    tab("mesh_table",["Mesh","Nodes","Elements",r"$h_z$ (mm)",r"$K_m$"],
        [[m,records[m]["nodes"],records[m]["elements"],fmt(records[m],"edge_layer_mm",2),fmt(records[m],"Km",6)] for m in MESHES])
    rr=rows("Method_metrics.csv")
    recovery={(r["case"],r["mesh"],r["method"],r["metric"]):r for r in rr if r["face"]=="top"}
    trial=rows("Pilot_section_forces.csv")
    def view(m):
        return "J1" if m.startswith("J1") else m
    res=[]; mismatch=[]
    for r in trial:
        case,mesh=r["case"],r["mesh"]
        def gap(method,metric,dec):
            return fmt(recovery[case,mesh,method,metric],"profile_gap_pct_of_matrix_peak",dec)
        display=[fmt(r,"Km",4),fmt(r,"section_Fx_N",3),fmt(r,"relative_error_percent",5)]
        res.append([esc(case),view(mesh),*display,gap("radial","shear_mean",2),gap("nodal","shear_mean",6)])
        mismatch.append([esc(case),view(mesh),gap("radial","positive_normal",2),gap("nodal","positive_normal",6),gap("radial","shear_mean",2),gap("nodal","shear_mean",6)])
    tab("pilot_table",["Case","Mesh",r"$K_m$",r"$F_x$ (N)","Error (\\%)","Proj. (\\%)",r"$\bar B$ (\%)"],res)
    tab("mismatch_table",["Case","Mesh",r"$t_n^+$ proj.",r"$t_n^+$ $\bar B$","Shear proj.",r"Shear $\bar B$"],mismatch)
    changes={r["case"]:r for r in rows("Followup_changes.csv") if r["coarse"]=="M28Z14E" and r["fine"]=="M28Z18E"}
    tab("last_edge_table",["Case","Edge normal","Edge shear","0.60 mm normal","0.60 mm shear"],
        [[esc(case)]+[fmt(changes[case],key,4) for key in ("avg_edge_normal_change_percent","avg_edge_shear_change_percent","avg_s06_normal_change_percent","avg_s06_shear_change_percent")] for case in ("P139_Y","P01_X","P70_Y")])
    at=[r for r in rows("Same_centre_method_comparison.csv") if r["mesh"]=="J1_M32Z18E" and r["face"]=="top" and r["metric"] in ("positive_normal","shear_mean")]
    body=[]
    for r in at:
        case,mesh,metric=r["case"],r["mesh"],r["metric"]
        row=[esc(case),"Tension" if metric=="positive_normal" else "Mean shear",fmt(r,"projection_peak_theta_deg",1),fmt(r,"projection_MPa",5),fmt(recovery[case,mesh,"radial",metric],"plug_same_centre_MPa",5),fmt(r,"bbar_same_centre_MPa",5),fmt(r,"bbar_peak_MPa",5)]
        body.append(row)
    tab("centre_table",["Case","Metric",r"$\theta$ (deg)","Plate","Plug",r"$\bar B$ here",r"$\bar B$ peak"],body)
    body=[]
    for case in PILOTS:
        values=[]
        for metric in ("positive_normal","shear_mean","shear_rms"):
            a,b=(float(recovery[case,m,"nodal",metric]["matrix_peak_MPa"]) for m in ("M32Z10","J1_M32Z18E"))
            values.append(f"{100*(b/a-1):+.2f}")
        body.append([esc(case)]+values)
    tab("patch_change_table",["Case","Tension","Mean shear","RMS shear"],body)
