import numpy as np
import pandas as pd
from scipy.stats import spearmanr, pearsonr
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from scipy.spatial.distance import cdist

CASES = ['acute_watery_diarrhea_cases','acute_bloody_diarrhea_cases','cholera_cases','typhoid_cases']
COUNTS = ['population','total_households','households_safe_water','households_improved_water','water_samples_tested','water_samples_passing']+CASES
NUM = COUNTS+['latitude','longitude']

def prepare(d):
    d=d.copy()
    if not {'psgc','barangay','year'}.issubset(d): raise ValueError('Missing required identifiers.')
    d['psgc']=d.psgc.astype(str).str.strip()
    d['year']=pd.to_numeric(d.year,errors='raise')
    if d[['psgc','barangay','year']].isna().any().any() or d.duplicated(['psgc','year']).any(): raise ValueError('Missing identifiers or duplicate barangay-year rows.')
    for c in NUM:
        if c not in d: d[c]=np.nan
        d[c]=pd.to_numeric(d[c],errors='raise')
    for c in COUNTS:
        if ((d[c]<0)|((d[c]%1!=0)&d[c].notna())).any(): raise ValueError(f'Invalid count: {c}')
    for a,b in [('households_safe_water','total_households'),('households_improved_water','total_households'),('water_samples_passing','water_samples_tested')]:
        if (d[a]>d[b]).any(): raise ValueError(f'{a} exceeds {b}')
    if ((d.latitude.abs()>90)|(d.longitude.abs()>180)).any(): raise ValueError('Invalid coordinates.')
    d['safe_water_pct']=100*d.households_safe_water/d.total_households.replace(0,np.nan)
    d['improved_water_pct']=100*d.households_improved_water/d.total_households.replace(0,np.nan)
    d['pass_pct']=100*d.water_samples_passing/d.water_samples_tested.replace(0,np.nan)
    for c in CASES: d[c+'_rate']=1000*d[c]/d.population.replace(0,np.nan)
    return d

def correlation(d,x,y,method):
    a=d[[x,y]].dropna()
    if len(a)<5 or min(a.nunique())<2: return None
    r,p=(spearmanr if method=='Spearman' else pearsonr)(a[x],a[y]); return len(a),float(r),float(p)

def clusters(d,x,y,k):
    a=d.dropna(subset=[x,y,'latitude','longitude']).copy()
    if len(a)<=k or len(a[[x,y,'latitude','longitude']].drop_duplicates())<k: return None
    z=StandardScaler().fit_transform(a[[x,y,'latitude','longitude']]); m=KMeans(n_clusters=k,random_state=42,n_init=20).fit(z)
    if len(set(m.labels_))<2 or len(set(m.labels_))>=len(a): return None
    a['cluster']=(m.labels_+1).astype(str); return a,float(silhouette_score(z,m.labels_))

def moran(d,metric):
    a=d.dropna(subset=[metric,'latitude','longitude']).copy(); n=len(a)
    if n<5 or a[metric].nunique()<2: return None
    xy=a[['latitude','longitude']].to_numpy(); xy[:,1]*=np.cos(np.deg2rad(xy[:,0].mean()))
    dist=cdist(xy,xy); np.fill_diagonal(dist,np.inf)
    if (dist==0).any(): return None
    w=1/dist; w/=w.sum(axis=1,keepdims=True); z=a[metric].to_numpy()-a[metric].mean()
    def stat(v): return float(n/w.sum()*(v@w@v)/(v@v))
    obs=stat(z); expected=-1/(n-1); rng=np.random.default_rng(42); sims=np.array([stat(rng.permutation(z)) for _ in range(999)])
    p=(1+sum(abs(sims-expected)>=abs(obs-expected)))/1000
    return n,obs,p
