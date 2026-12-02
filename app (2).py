from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
from analytics import prepare, correlation, clusters, moran, CASES, NUM

st.set_page_config(page_title='Rosario WASH Observatory',page_icon='💧',layout='wide')
ROOT=Path(__file__).resolve().parent

def data_path(filename):
    for candidate in (ROOT / filename, ROOT / "data" / filename):
        if candidate.is_file():
            return candidate
    st.error(f"Missing dataset: {filename}. Upload it to the repository root or data folder.")
    st.stop()

st.markdown('''<style>.block-container{padding-top:2rem;max-width:1450px} [data-testid="stMetric"]{background:#fff;border:1px solid #dce8ec;border-radius:14px;padding:16px} h1,h2,h3{letter-spacing:-.03em}</style>''',unsafe_allow_html=True)
st.sidebar.title('💧 WASH OBSERVATORY')
st.sidebar.caption('ROSARIO • AGUSAN DEL SUR | CAPSTONE 1')
page=st.sidebar.radio('Navigation',['Overview','Data exploration','Data mining','Spatial visualization','Insights & decision support','Reporting','Data sources'])
base=pd.read_csv(data_path('Rosario_WASH_2024_dataset.csv'),dtype={'psgc':str})
water=pd.read_csv(data_path('Rosario_water_sources_2020.csv'))
upload=st.sidebar.file_uploader('Upload authorized barangay-year CSV',type='csv')
try:
    raw=pd.read_csv(upload,dtype={'psgc':str}) if upload else base
    if not set(raw.psgc).issubset(set(base.psgc)): raise ValueError('Only Rosario PSGC codes are accepted.')
    if not raw.psgc.map(base.set_index('psgc').barangay).eq(raw.barangay).all(): raise ValueError('Barangay names must match official PSGC codes.')
    d=prepare(raw)
except Exception as e:
    st.error(f'Dataset rejected: {e}'); st.stop()
st.sidebar.caption('Upload aggregate, authorized data only. Do not upload patient names or addresses.')
year=st.sidebar.selectbox('Observation year',sorted(d.year.unique(),reverse=True))
names=sorted(d[d.year==year].barangay.unique()); chosen=st.sidebar.multiselect('Barangays',names,default=names)
f=d[(d.year==year)&d.barangay.isin(chosen)].copy()
disease=st.sidebar.selectbox('Disease indicator',CASES,format_func=lambda s:s.replace('_cases','').replace('_',' ').title())
y=disease+'_rate'; x='safe_water_pct'
st.title('Rosario WASH Observatory')
st.caption('Potable Water Access and Waterborne Disease Correlation Analysis Using Spatial Data Mining with an Interactive WASH Dashboard')
st.info('Uploaded data — provenance must be reviewed before use.' if upload else 'Verified PSA population baseline. WASH and disease records are pending; no invented case counts or risk findings.')
if f.empty: st.warning('Select at least one barangay.'); st.stop()

def metric_total(c):
    return f'{f[c].sum():,.0f}' if f[c].notna().all() else 'Not available'
def pooled(a,b):
    return f'{100*f[a].sum()/f[b].sum():.1f}%' if f[[a,b]].notna().all().all() and f[b].sum()>0 else 'Not available'
def chart(fig): st.plotly_chart(fig,use_container_width=True)
def download(data,name): st.download_button('Download '+name,data.to_csv(index=False).encode(),name+'.csv','text/csv')
if page=='Overview':
    st.subheader(f'Community overview | {year}')
    a,b,c,e=st.columns(4); a.metric('Selected barangays',len(f)); b.metric('Population',metric_total('population')); c.metric('Safe water access',pooled('households_safe_water','total_households')); e.metric('Selected disease cases',metric_total(disease))
    left,right=st.columns([3,2])
    with left: chart(px.bar(f.sort_values('population'),x='population',y='barangay',orientation='h',title='Population by barangay',color_discrete_sequence=['#087E8B']))
    with right:
        w=water.iloc[0]; st.subheader('Municipal water sources · 2020'); st.caption('Separate census year and geographic level; not joined to 2024 barangay data.')
        chart(px.bar(x=['Own faucet','Shared faucet','Own piped deep well'],y=[w.own_faucet_community_system,w.shared_faucet_community_system,w.own_piped_deep_well],labels={'x':'Selected source categories','y':'Households'},color_discrete_sequence=['#4195B4']))
    st.caption('A water source type alone does not establish potability.')
elif page=='Data exploration':
    st.subheader('Dataset completeness & distributions'); st.dataframe(f,use_container_width=True,hide_index=True)
    missing=f[NUM].isna().sum().rename('missing').reset_index(); chart(px.bar(missing,x='missing',y='index',orientation='h',title='Missing values by field'))
    col=st.selectbox('Distribution variable',NUM); chart(px.histogram(f,x=col,title='Distribution of available values')); st.dataframe(f[NUM].describe().T)
    download(f,'filtered_records')
elif page=='Data mining':
    st.subheader('Association analysis'); method=st.selectbox('Correlation method',['Spearman','Pearson']); result=correlation(f,x,y,method)
    if result:
        n,r,p=result; a,b,c=st.columns(3); a.metric('Complete pairs',n); b.metric('Correlation',f'{r:.3f}'); c.metric('Exploratory p-value',f'{p:.4f}'); chart(px.scatter(f,x=x,y=y,hover_name='barangay',labels={x:'Safe water access (%)',y:'Cases per 1,000 residents'})); st.write(f'Direction: {"negative" if r<0 else "positive" if r>0 else "none"}. Correlation is not causation. Spatial dependence may invalidate ordinary p-values.')
    else: st.warning('Correlation unavailable: at least five complete, varying barangay observations are required.')
    st.subheader('Spatial pattern mining'); mi=moran(f,y)
    if mi: st.write(f'Global Moran’s I: {mi[1]:.3f} | permutation p: {mi[2]:.3f} | n={mi[0]}'); st.caption('Inverse-distance weights; row standardized; 999 permutations. Exploratory only.')
    else: st.warning('Moran’s I requires at least five distinct locations with varying disease rates.')
    k=st.slider('Spatial K-means clusters',2,4,2); res=clusters(f,x,y,k)
    if res:
        a,s=res; st.metric('Silhouette score',f'{s:.3f}'); chart(px.scatter(a,x='longitude',y='latitude',color='cluster',hover_name='barangay',title='Spatial feature clusters')); st.dataframe(a[['barangay',x,y,'cluster']]); st.caption('Standardized access, disease rate and coordinates; cluster labels do not imply risk ranking.')
    else: st.warning('Spatial clustering awaits complete water access, disease and coordinate records.')
elif page=='Spatial visualization':
    st.subheader('Geographic patterns'); col=st.selectbox('Map indicator',['population',x,y,'pass_pct']); a=f.dropna(subset=['latitude','longitude',col]);
    if len(a): chart(px.scatter_mapbox(a,lat='latitude',lon='longitude',color=col,hover_name='barangay',mapbox_style='open-street-map',zoom=9,height=600)); st.caption('Point map, not barangay boundaries.')
    else: st.warning('No valid geographic records for this indicator. Obtain official barangay centroids from MPDO; coordinates are not fabricated.')
    st.dataframe(f[['barangay','latitude','longitude',col]],hide_index=True)
elif page=='Insights & decision support':
    st.subheader('Evidence-based screening'); st.caption('User-selected planning thresholds, not official risk standards or clinical conclusions.')
    access=st.slider('Safe water access screening threshold (%)',0,100,90); incidence=st.number_input('Disease rate screening threshold (per 1,000)',min_value=0.0,value=5.0)
    def action(r):
        if pd.isna(r[x]) or pd.isna(r[y]): return 'Collect and validate missing WASH / disease records'
        if r[x]<access and r[y]>=incidence: return 'Review jointly: water testing and disease investigation'
        if r[x]<access: return 'Review water access and infrastructure'
        if r[y]>=incidence: return 'Review disease surveillance and possible exposures'
        return 'Continue monitoring'
    a=f[['barangay',x,y]].copy(); a['suggested_action']=f.apply(action,axis=1); st.dataframe(a,hide_index=True); download(a,'decision_support'); st.caption('LGU review is required before any intervention or allocation decision.')
elif page=='Reporting':
    st.subheader('Export analytical records'); download(f,'wash_report'); st.dataframe(f[['barangay','population',x,y,'pass_pct']],hide_index=True)
    summary=pd.DataFrame({'indicator':['Year','Barangays','Population','Safe water coverage','Disease cases','Correlation complete pairs'],'value':[year,len(f),metric_total('population'),pooled('households_safe_water','total_households'),metric_total(disease),len(f[[x,y]].dropna())]}); download(summary,'summary_report'); st.dataframe(summary)
else:
    st.subheader('Provenance & data acquisition'); st.markdown('**Population:** [PSA 2024 POPCEN / PSGC](https://psa.gov.ph/classification/psgc/barangays/1600307000)\n\n**Municipal water source records:** [PSA Caraga, Table 1.19](https://rssocaraga.psa.gov.ph/system/files/publication/RSSO-Pub-WPR2026938.pdf#page=130) (supplied preliminary extract).\n\n**Pending:** CBMS household water access; RHU/MHO annual aggregate disease counts; sanitary inspector test results; MPDO official coordinates.'); download(base,'barangay_upload_template'); st.dataframe(water,hide_index=True)
    st.warning('Do not publish confidential health records on public GitHub or Streamlit. Use only approved aggregated data and follow disclosure controls.')
