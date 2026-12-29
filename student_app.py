import csv
import math
from pathlib import Path
from threading import Lock
from uuid import uuid4

import streamlit as st
import pandas as pd

SUBMISSIONS_FILE = Path(__file__).with_name("submissions.csv")
SUBMISSION_FIELDS = ["student_id", "mean", "low", "high"]
LEGACY_FIELDS = ["submitted_at_utc", "student_id", "sample_mean"]
SUBMISSION_LOCK = Lock()

st.set_page_config(
    page_title="BAN 840 Inference Lab",
    layout="centered"
)

st.title("BAN 840 | Inference Lab")

st.write(
    "Generate a random sample of 50 responses."
)

@st.cache_data
def load_population():
    return pd.read_csv("population.csv")


def load_submissions():
    if not SUBMISSIONS_FILE.exists() or SUBMISSIONS_FILE.stat().st_size == 0:
        return {}

    submissions = {}
    with SUBMISSIONS_FILE.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames == SUBMISSION_FIELDS:
            for row in reader:
                submissions[row["student_id"]] = row
        elif reader.fieldnames == LEGACY_FIELDS:
            for row in reader:
                submissions[row["student_id"]] = {
                    "student_id": row["student_id"],
                    "mean": row["sample_mean"],
                    "low": "",
                    "high": "",
                }
        else:
            raise ValueError(
                "submissions.csv must use the student_id, mean, low, high columns."
            )
    return submissions


def save_submissions(submissions):
    with SUBMISSIONS_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=SUBMISSION_FIELDS)
        writer.writeheader()
        writer.writerows(submissions.values())


def save_submission(submission):
    with SUBMISSION_LOCK:
        submissions = load_submissions()
        submissions[submission["student_id"]] = submission
        save_submissions(submissions)


population = load_population()

st.write(
    "Each sample contains 50 unique responses "
    "selected without replacement."
)
st.write(
    "After downloading the sample, calculate the mean of "
    "Willingness to Pay ($) offline and submit it below."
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

    if "student_id" not in st.session_state:
        st.session_state.student_id = f"S-{uuid4().hex[:12].upper()}"

    st.subheader("Submit Your Sample Mean")
    st.info(
        f"Your automatically assigned student ID for this session: "
        f"{st.session_state.student_id}"
    )

    try:
        submissions = load_submissions()
    except (OSError, ValueError) as error:
        st.error(f"Could not read submissions.csv: {error}")
        st.stop()

    student_id = st.session_state.student_id
    submission = submissions.get(
        student_id,
        {"student_id": student_id, "mean": "", "low": "", "high": ""},
    )

    st.markdown("**1. Submit your sample mean**")
    with st.form("sample_mean_submission"):
        sample_mean_text = st.text_input("Mean", value=submission["mean"])
        mean_submitted = st.form_submit_button("Submit Mean")

    if mean_submitted:
        try:
            sample_mean = float(sample_mean_text)
            if not math.isfinite(sample_mean):
                raise ValueError
        except ValueError:
            st.error("Enter a finite numeric mean.")
        else:
            submission = {
                "student_id": student_id,
                "mean": f"{sample_mean:.10g}",
                "low": "",
                "high": "",
            }
            try:
                save_submission(submission)
            except (OSError, ValueError) as error:
                st.error(f"Could not save your submission: {error}")
            else:
                st.success("Your mean has been saved.")

    st.markdown("**2. Submit your confidence interval bounds**")
    if not submission["mean"]:
        st.caption("Submit your mean first to enable the low and high values.")
    else:
        st.caption(
            "Your mean is saved independently. You may submit the low and high "
            "bounds later in this session; they remain blank in the CSV until then."
        )
        with st.form("interval_bounds_submission"):
            low_text = st.text_input("Low", value=submission["low"])
            high_text = st.text_input("High", value=submission["high"])
            bounds_submitted = st.form_submit_button("Submit Low and High")

        if bounds_submitted:
            try:
                low = float(low_text)
                high = float(high_text)
                mean = float(submission["mean"])
                if not all(math.isfinite(value) for value in (low, high)):
                    raise ValueError
                if not low <= mean <= high:
                    st.error("Values must satisfy low <= mean <= high.")
                else:
                    submission["low"] = f"{low:.10g}"
                    submission["high"] = f"{high:.10g}"
                    try:
                        save_submission(submission)
                    except (OSError, ValueError) as error:
                        st.error(f"Could not save your submission: {error}")
                    else:
                        st.success("Your low and high values have been saved.")
            except ValueError:
                st.error("Enter finite numeric values for low and high.")
