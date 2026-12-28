"""BAN 840 confidence interval classroom demonstration. No external services required."""
import io
import csv
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scipy.stats import t

st.set_page_config(page_title='BAN 840 | Confidence Interval Lab', layout='wide')
N = 10000
SAMPLE_N = 50
POP = np.round(np.random.default_rng(8402027).gamma(9.0, 8.0, N), 2)
MU = float(POP.mean())
COLS = ['student_id', 'mean', 'low', 'high']
if 'simulated' not in st.session_state:
    st.session_state.simulated = pd.DataFrame(columns=COLS)
if 'sim_rng' not in st.session_state:
    st.session_state.sim_rng = np.random.default_rng()
if 'sim_counter' not in st.session_state:
    st.session_state.sim_counter = 0


def parse(text):
    if not text.strip():
        return pd.DataFrame(columns=COLS)
    if len(text) > 100000:
        raise ValueError('Paste at most 100,000 characters.')
    lines = text.strip().splitlines()
    sep = '\t' if '\t' in lines[0] else ','
    rows = [[v.strip() for v in row] for row in csv.reader(io.StringIO(text.strip()), delimiter=sep)]
    rows = [row for row in rows if any(row)]
    if len(rows) > 501:
        raise ValueError('Maximum 500 student rows.')
    header = [v.lower().replace(' ', '_') for v in rows[0]]
    aliases = {'student_id':'student_id','id':'student_id','student':'student_id',
               'sample_mean':'mean','mean':'mean','lower':'low','low':'low',
               'ci_lower':'low','upper':'high','high':'high','ci_upper':'high'}
    is_header = len(header)==4 and all(v in aliases for v in header) and set(aliases[v] for v in header)==set(COLS)
    names = [aliases[v] for v in header] if is_header else COLS
    data = rows[1:] if is_header else rows
    if not data:
        raise ValueError('No student observations were found.')
    out=[]
    for i,row in enumerate(data, start=2 if is_header else 1):
        if len(row)!=4:
            raise ValueError(f'Row {i} must have exactly four columns.')
        r=dict(zip(names,row))
        sid=r['student_id']
        if not sid or len(sid)>60 or sid[0] in '=+-@':
            raise ValueError(f'Row {i} has an invalid student ID.')
        try:
            mean,lo,hi=[float(r[k].replace('$','')) for k in ('mean','low','high')]
        except ValueError:
            raise ValueError(f'Row {i} contains a nonnumeric value.')
        if not all(np.isfinite(v) for v in (mean,lo,hi)) or not lo<=mean<=hi:
            raise ValueError(f'Row {i}: require lower <= mean <= upper and finite values.')
        out.append([sid,mean,lo,hi])
    df=pd.DataFrame(out,columns=COLS)
    if df.student_id.duplicated().any():
        raise ValueError('Each student ID must be unique.')
    return df


def chart(df, reveal, mode):
    fig=go.Figure()
    if not df.empty:
        ordered=df.sort_values('mean')
        colors=['#07856e' if a<=MU<=b else '#d15d3a' for a,b in zip(ordered.low,ordered.high)] if reveal else ['#1579aa']*len(ordered)
        if mode=='Sample means':
            fig.add_trace(go.Scatter(x=ordered['mean'], y=ordered['student_id'], mode='markers', marker=dict(size=10,color=colors), name='Sample means'))
        else:
            fig.add_trace(go.Scatter(x=ordered['mean'],y=ordered['student_id'],mode='markers',marker=dict(size=10,color=colors),
                error_x=dict(type='data',symmetric=False,array=(ordered.high-ordered['mean']).tolist(),arrayminus=(ordered['mean']-ordered.low).tolist(),thickness=2,width=0),name='95% intervals'))
    if reveal:
        fig.add_vline(x=MU,line_width=2,line_color='#222222',annotation_text=f'True mean = {MU:.2f}')
    fig.update_layout(height=max(360, 65+28*len(df)),xaxis_title='Transaction value ($)',yaxis_title='Student ID',margin=dict(l=30,r=30,t=30,b=40))
    return fig

st.title('BAN 840 | Confidence Interval Lab')
st.caption('Instructor-led demonstration | Synthetic population of 10,000 transactions | Student samples of 50')
st.write('Collect sample means and 95% confidence intervals from students using any method, then paste them below. No Google account, API credentials, or database is needed.')

with st.expander('Student calculation reminder'):
    st.latex(r'\bar{x}\ \pm\ t_{0.975,49}\frac{s}{\sqrt{50}}')
    st.write('Students use the sample standard deviation and a two-sided t critical value with 49 degrees of freedom. Sampling without replacement from 10,000 makes the finite-population correction negligible.')

st.subheader('1. Paste class results')
st.write('Copy four columns from Excel or Microsoft Forms: **Student ID, Sample Mean, CI Lower, CI Upper**. Paste all rows at once. You can revise the pasted data at any time.')
example='student_id\tmean\tlow\thigh\nS01\t72.40\t67.10\t77.70\nS02\t70.80\t65.50\t76.10'
with st.expander('Example of the expected format'):
    st.code(example,language='text')
text=st.text_area('Paste student results (Excel tab-separated or CSV)',height=190,placeholder=example)
try:
    df=parse(text)
except ValueError as err:
    st.error(str(err))
    df=pd.DataFrame(columns=COLS)
if not df.empty:
    st.success(f'{len(df)} student results ready to plot.')
    st.dataframe(df,hide_index=True,use_container_width=True)
    st.download_button('Download these results as CSV',df.to_csv(index=False).encode(),'BAN840_class_results.csv','text/csv')

st.subheader('2. Extend the experiment')
st.write('After discussing the student intervals, generate 50 additional independent simple random samples of 50 transactions each. Each uses the same two-sided 95% t interval as the class exercise.')
a, b = st.columns(2)
if a.button('Simulate 50 more samples', type='primary'):
    generated = []
    for _ in range(50):
        sample = st.session_state.sim_rng.choice(POP, size=SAMPLE_N, replace=False)
        mean = float(np.mean(sample))
        sd = float(np.std(sample, ddof=1))
        margin = float(t.ppf(0.975, SAMPLE_N-1) * sd / np.sqrt(SAMPLE_N))
        st.session_state.sim_counter += 1
        generated.append([f'Sim {st.session_state.sim_counter:03d}', mean, mean-margin, mean+margin])
    st.session_state.simulated = pd.concat([st.session_state.simulated, pd.DataFrame(generated, columns=COLS)], ignore_index=True)
if b.button('Clear simulated samples'):
    st.session_state.simulated = pd.DataFrame(columns=COLS)
    st.session_state.sim_counter = 0
st.caption(f"Simulated intervals added: {len(st.session_state.simulated)}. Student results are not modified.")
show_sim = st.checkbox('Include simulated samples in the chart and coverage', value=True)
combined = pd.concat([df, st.session_state.simulated], ignore_index=True) if show_sim else df

st.subheader('3. Display results')
mode=st.radio('Chart', ['Sample means','95% confidence intervals'],horizontal=True)
reveal=st.toggle('Reveal the true population mean',value=False)
st.plotly_chart(chart(combined,reveal,mode),use_container_width=True)
if reveal:
    hits=int(((combined.low<=MU)&(combined.high>=MU)).sum()) if not combined.empty else 0
    c1,c2=st.columns(2)
    c1.metric('True population mean',f'${MU:.2f}')
    c2.metric('Intervals covering the true mean',f'{hits}/{len(combined)} ({hits/len(combined):.1%})' if len(combined) else 'No intervals yet')
    st.info('95% confidence describes long-run coverage under the method assumptions. It does not guarantee 95% coverage among a small number of students.')
else:
    st.info('The population mean remains hidden. Reveal it after discussing sampling variability and interval width.')
st.caption('Simulated samples are held in Streamlit session memory and can be regenerated with the button. Results live in the pasted text during this session. Download a CSV before closing or refreshing the page; paste the saved CSV later to restore them. Imported intervals are not verified against the original samples.')
