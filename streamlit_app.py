from datetime import datetime, timedelta

import matplotlib.pyplot as plt
import streamlit as st

from main import run_pipeline
from nrt_wind.wind import read_wind_mag_file

st.set_page_config(
    page_title="DeepFRi Flux Rope Detection",
    page_icon="🛰️",
    layout="wide"
)

st.title("DeepFRi Flux Rope Detection")

st.caption(
    "Automatic detection and visualization of interplanetary flux ropes "
    "using Wind magnetic-field observations."
)

st.subheader("Data Source")

data_source = st.radio(
    "How would you like to provide the data?",
    [
        "Query CDAWeb",
        "Upload existing CDAWeb TXT file"
    ],
    horizontal=True
)

uploaded_file = None
uploaded_wind_df = None
uploaded_gsm_df = None

start_time = None
end_time = None
upload_range_valid = False

if data_source == "Upload existing CDAWeb TXT file":
    uploaded_file = st.file_uploader(
        "Upload Wind MFI data",
        type=["txt"],
        max_upload_size=10,
        help="Upload a CDAWeb WI_H0_MFI ASCII listing containing 1-minute magnetic-field magnitude and both GSE and GSM magnetic-field vectors. Maximum file size: 10 MB."
    )
    
    if uploaded_file is not None:

        try:
            uploaded_wind_df,uploaded_gsm_df = read_wind_mag_file(uploaded_file)

            if uploaded_wind_df.empty or uploaded_gsm_df.empty:
                raise ValueError("The uploaded file must contain both GSE and GSM magnetic-field data.")
            file_start = uploaded_wind_df.index.min()
            file_end = uploaded_wind_df.index.max()

            start_time = (
                file_start + timedelta(hours=24)
            ).to_pydatetime()

            end_time = (
                file_end - timedelta(hours=24)
            ).to_pydatetime()

            if start_time < end_time:

                upload_range_valid = True

                st.info(
                    f"Available data (UTC): {file_start} to {file_end}\n\n"
                    f"Detection interval (UTC): {start_time} to {end_time}"
                )

            else:
                st.error(
                    "The uploaded file must contain more than 48 hours "
                    "of data to allow 24-hour padding on both sides."
                )

        except Exception as e:
            st.error(f"Could not read the uploaded file: {e}")

# -------------------------------------------------
# Input: Start and end time
# -------------------------------------------------

with st.form("detection_form"):
    if data_source == "Query CDAWeb":

        col1, col2 = st.columns(2)

        with col1:
            start_time = st.datetime_input(
                "Start time (UTC)",
                value=datetime(2023, 12, 16, 0, 0),
                step=timedelta(minutes=1)
            )

        with col2:
            end_time = st.datetime_input(
                "End time (UTC)",
                value=datetime(2023, 12, 16, 1, 0),
                step=timedelta(minutes=1)
            )
    else:
        st.write(
            "The detection interval will be determined automatically "
            "from the uploaded file, excluding 24 hours at each end."
        )

    submitted = st.form_submit_button(
        "Run Detection",
        type="primary",
        width="stretch"
    )


# -------------------------------------------------
# Execute research pipeline
# -------------------------------------------------

if submitted:

    if data_source == "Upload existing CDAWeb TXT file" and uploaded_file is None:
        st.error("Please upload a CDAWeb TXT file.")

    elif data_source == "Upload existing CDAWeb TXT file" and (
        uploaded_wind_df is None or
        uploaded_gsm_df is None or
        not upload_range_valid
    ):

        st.error("The uploaded file does not provide a valid detection interval.")

    elif start_time is None or end_time is None:

        st.error("Please provide a valid detection interval.")

    elif start_time >= end_time:

        st.error("End time must be later than start time.")

    elif end_time - start_time > timedelta(days=30):

        st.error("The detection interval cannot exceed 30 days.")

    else:

        try:

            with st.spinner("Running DeepFRi detection..."):

                if data_source == "Query CDAWeb":

                    fig, fr_table = run_pipeline(start_time, end_time)

                else:

                    fig, fr_table = run_pipeline(
                        start_time,
                        end_time,
                        wind_df=uploaded_wind_df,
                        gsm_df=uploaded_gsm_df
                    )

            st.success("Detection completed!")

            st.subheader("Flux ropes embedded in solar wind data")

            st.pyplot(fig, width="stretch")

            # Display final flux-rope classification table
            st.subheader("Detected Flux Ropes")

            def color_classification(value):
                if value == 'Geoeffective':
                    return 'background-color: red; color: white'
                elif value == 'Non-geoeffective':
                    return 'background-color: blue; color: white'
                return ''

            st.dataframe(
                fr_table.style.map(
                    color_classification,
                    subset=['Geoeffectiveness']
                ),
                width="stretch",
                hide_index=True
            )

            plt.close(fig)

        except Exception as e:

            st.error("Pipeline execution failed.")
            st.exception(e)