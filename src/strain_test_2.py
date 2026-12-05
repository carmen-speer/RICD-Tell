"""Strain Test 2: state-panel implementation draft. Run from repository checkout.
Requires numpy, pandas, scipy. Scoring is gated until upstream college-level
coverage and protocol-required reproduction have been independently verified.
"""
import hashlib, json, pathlib, argparse
import numpy as np
import pandas as pd
from scipy.stats import t as student
ROOT=pathlib.Path(__file__).resolve().parent.parent
SEED=20261205
DRAWS=9999
WEBB=np.array([-np.sqrt(1.5),-1,-np.sqrt(.5),np.sqrt(.5),1,np.sqrt(1.5)])

def write(path,obj):
    path.write_text(json.dumps(obj,indent=2,allow_nan=False),encoding='utf-8')

def require(ok,msg):
    if not ok: raise ValueError(msg)

def prepare(root,out):
    base=root/'data/strain_test_1'; grid=root/'data/grid_strain/results.json'
    paths=[base/'state_years.csv',base/'identity.csv',base/'results.json',grid,root/'data/grid_strain/college_payers.csv',root/'src/strain_test_1.py',root/'protocols/strain_test_2_protocol.md']
    hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    d=pd.read_csv(paths[0]); d=d[d.state!='DC'].copy().sort_values(['state','fy'])
    require(not d.duplicated(['state','fy']).any(),'duplicate state-year')
    require(len(d)==1000 and d.state.nunique()==50 and all(set(g.fy)==set(range(2005,2025)) for _,g in d.groupby('state')),'incomplete panel')
    cpi=json.loads(grid.read_text())['deflators']['CPI-U']; f=d.fy.map({int(k):float(cpi['2024'])/float(v) for k,v in cpi.items()})
    require(f.notna().all() and (f>0).all(),'invalid CPI')
    den=d.OSRbar; require((den>0).all() and d.groupby('state').OSRbar.nunique().eq(1).all(),'invalid OSRbar')
    def real(x): return x*f
    def lag(x,n=1): return x.groupby(d.state).shift(n)
    def diff(x): return x-lag(x)
    def close(a,b,msg,tol=1e-8):
        require(np.allclose(a,b,rtol=tol,atol=tol,equal_nan=True),msg)
    osr=real(d.OSR); baseline=osr[d.fy<=2008].groupby(d.state).mean(); close(den,d.state.map(baseline),'OSRbar reproduction')
    A=real(d.W01+d.W31+d.W61-d["colleges' holdings (approximate)"])
    D=real(d['44T']+d['49U']+d['64V']-d["colleges' debt"])
    As=real(d.W61-d["colleges' holdings (approximate)"]); Ds=real(d['49U']+d['64V']-d["colleges' debt"])
    close(A-D+real(d.a_in),real(d['margin (balance sheet)']),'stock reconciliation',1e-7)
    close(As-Ds+real(d.a_in),real(d['margin (balance sheet, strict)']),'strict stock reconciliation',1e-7)
    d['C1']=diff(A)/den; d['C2']=diff(D)/den; d['C3']=d.C1-d.C2; d['Cstrict']=diff(As-Ds)/den
    for key,col in [('D1','local load'),('D2','federal load'),('Dstate','Load')]: d[key]=diff(real(d[col]))/den
    d['D']=d.D1+d.D2; d['Dtotal']=d.D+d.Dstate
    total=d.Load+d['local load']+d['federal load']; d['bearing']=(d['local load']+d['federal load'])/total.where(total>0)
    d['E']=diff(real(d.W-d.Out-d.I89))/den; d['E1']=diff(real(d.Pin))/den
    d['L']=real(d.Load)/den; d['O']=real(d.Out)/den; d['L1']=lag(d.L); d['L2']=lag(d.L,2); d['O2']=lag(d.O,2)
    d['S']=lag(d.Sat_A); d['Sdollar']=lag(d['Sat$_A']); d['U']=d.unemployment; d['U1']=lag(d.U); d['U2']=lag(d.U,2)
    close(d.L,d['load share'],'load reproduction'); close(d.O,d['out share'],'out reproduction'); close(d.S,d['Sat_A lag1'],'saturation reproduction')
    close((-real(d.Gap)+diff(real(d.a_in)))/den,d.Y_A,'Route A reproduction'); close(diff(d.Ret),d.Y_B,'Route B reproduction'); close(diff(A-D+real(d.a_in))/den,d['Y_A balance sheet'],'balance-sheet reproduction')
    for h in (1,3,5):
        d[f'F{h}']=sum(lag(d.C3,-j) for j in range(h))
        if h>1: d[f'exposure{h}']=sum(lag(d.Sat_A,j) for j in range(1,h+1))
    q=pd.DataFrame({'state':d.state,'fy':d.fy,'dLoad':diff(real(d.Load)),'gap':diff(real(d.Gap)),'transfer':diff(real(d.a_in)),'payment':diff(real(d.Pin-d.Pret)),'other_in':diff(real(d.E_oth)),'other_out':-diff(real(d.W_oth+d.Out_nc))}).dropna()
    cols=['gap','transfer','payment','other_in','other_out']; q['residual']=q.dLoad-q[cols].sum(axis=1)
    require((q.residual.abs()<=1+1e-10*q[cols].abs().sum(axis=1)).all(),'real identity fails')
    old=pd.read_csv(paths[1]); require(not old.duplicated(['state','fy']).any() and old.residual.abs().le(1).all(),'nominal identity fails')
    summary={}
    for name,sub in [('all',q),('positive',q[q.dLoad>0]),('negative',q[q.dLoad<0])]:
        denom=sub.dLoad.sum(); activity=sub[cols].abs().sum(); summary[name]={'signed':{k:float(sub[k].sum()/denom) for k in cols} if denom else None,'absolute':{k:float(activity[k]/activity.sum()) for k in cols} if activity.sum() else None}
    d.to_csv(out/'state_years.csv',index=False); q.to_csv(out/'identity_real.csv',index=False)
    for name,cols in [('stock_decomposition',['C1','C2','C3','Cstrict']),('payer_decomposition',['D','D1','D2','Dstate','Dtotal','bearing']),('expenditure_decomposition',['E','E1'])]: d[['state','fy']+cols].to_csv(out/(name+'.csv'),index=False)
    write(out/'validation.json',{'hashes':hashes,'aggregate_checks':'passed','identity':summary,'scoring_ready':False,'outstanding':['college-level missingness and continuing-cohort reconciliation','historical institution classification','Test 1 regression reproduction','functional mapping and sensitivity implementation']})
    return d

def fit(d,y,controls,sign,seed=SEED,draws=DRAWS,exposure='S',year_fe=True):
    z=d[['state','fy',y,exposure]+controls].replace([np.inf,-np.inf],np.nan).dropna()
    x=np.column_stack([z[exposure],z[controls].to_numpy(),pd.get_dummies(z.state,dtype=float).to_numpy(),pd.get_dummies(z.fy,drop_first=True,dtype=float).to_numpy() if year_fe else np.empty((len(z),0))]); v=z[y].to_numpy(); n,k=x.shape
    groups,gi=np.unique(z.state,return_inverse=True); G=len(groups)
    require(n>k and G>1 and np.linalg.matrix_rank(x)==k,'unestimable design')
    inv=np.linalg.inv(x.T@x); projection=inv@x.T; b=projection@v; e=v-x@b; w=projection[0]; correction=G/(G-1)*(n-1)/(n-k)
    def se(e): return np.sqrt(correction*np.sum(np.bincount(gi,weights=w*e,minlength=G)**2))
    s=se(e); require(s>0,'zero standard error'); observed=b[0]/s
    xr=x[:,1:]; fitted=xr@np.linalg.lstsq(xr,v,rcond=None)[0]; er=v-fitted; rng=np.random.default_rng(seed); hits=0
    for _ in range(draws):
        vs=fitted+er*rng.choice(WEBB,G)[gi]; bs=projection@vs; ss=se(vs-x@bs)
        if ss<=0: raise ValueError('degenerate bootstrap draw')
        hits+=sign*bs[0]/ss>=sign*observed
    crit=student.ppf(.975,G-1)
    return {'beta':float(b[0]),'se':float(s),'ci95':[float(b[0]-crit*s),float(b[0]+crit*s)],'p':(hits+1)/(draws+1),'n':n,'clusters':G}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--root',type=pathlib.Path,default=ROOT); args=p.parse_args(); out=args.root/'data/strain_test_2'; out.mkdir(parents=True,exist_ok=True)
    try:
        prepare(args.root,out)
    except Exception as e:
        write(out/'run_error.json',{'error':str(e)}); raise
    print('Aggregate preparation complete. Scoring intentionally blocked: see validation.json.')
if __name__=='__main__': main()
