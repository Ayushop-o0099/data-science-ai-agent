import streamlit as st
import pandas as pd
import plotly.express as px
from services.csv_reader import CSVReader

class Dashboard:

    @staticmethod
    def render(file_path):

        if file_path is None:
            return

        df = CSVReader.read(file_path)

        st.divider()

        st.header("📊 Dataset Dashboard")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Rows", df.shape[0])
        c2.metric("Columns", df.shape[1])
        c3.metric("Missing", int(df.isnull().sum().sum()))
        c4.metric("Duplicate", int(df.duplicated().sum()))

        st.subheader("Preview")

        st.dataframe(df.head(20), use_container_width=True)

        st.subheader("Data Types")

        st.dataframe(
            pd.DataFrame(
                {
                    "Column": df.columns,
                    "Type": df.dtypes.astype(str)
                }
            ),
            use_container_width=True
        )

        numeric = df.select_dtypes(include="number")

        if len(numeric.columns):

            st.subheader("Correlation")

            fig = px.imshow(
                numeric.corr(),
                text_auto=True,
                aspect="auto"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            column = st.selectbox(
                "Distribution",
                numeric.columns
            )

            fig = px.histogram(
                df,
                x=column
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            fig = px.box(
                df,
                y=column
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )