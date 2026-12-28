import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(
    page_title="BAN 840 Confidence Intervals Lab",
    layout="centered"
)

st.title("BAN 840 | Confidence Intervals Lab")

st.write(
    "Generate a random sample of 50 transactions "
    "from a population of 10,000."
)

@st.cache_data
def load_population():
    return pd.read_csv("population.csv")

population = load_population()

st.metric("Population Size", len(population))

st.write(
    "Each sample contains 50 unique transactions "
    "selected without replacement."
)

if "sample" not in st.session_state:
    st.session_state.sample = None

if st.button("Generate Random Sample"):

    st.session_state.sample = population.sample(
        n=50,
        replace=False
    )

if st.session_state.sample is not None:

    sample = st.session_state.sample

    st.subheader("Your Random Sample")

    st.dataframe(
        sample,
        hide_index=True
    )

    csv = sample.to_csv(index=False)

    st.download_button(
        label="Download Sample as CSV",
        data=csv,
        file_name="BAN840_random_sample.csv",
        mime="text/csv"
    )

    st.info(
        "Use your sample to calculate the sample mean, "
        "standard deviation, and 95% confidence interval."
    )