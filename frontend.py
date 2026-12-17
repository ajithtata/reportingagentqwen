import json
from typing import Any

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

from classify_question import classify_question


API_URL = "http://127.0.0.1:8000/ask"
API_TIMEOUT_SECONDS = 1200


# --------------------------------------------------
# Page configuration
# --------------------------------------------------
st.set_page_config(
    page_title="AI Reporting",
    page_icon="🤖",
    layout="wide",
)


# --------------------------------------------------
# Session state
# --------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []


# --------------------------------------------------
# Helper functions
# --------------------------------------------------
def clean_column_name(column_name: str) -> str:
    """
    Convert Power BI column names such as:
    Dim_Line[Production Line]
    [Defect Rate %]

    into readable names:
    Production Line
    Defect Rate %
    """

    if "[" in column_name and "]" in column_name:
        return column_name.split("[")[-1].replace("]", "").strip()

    return column_name.strip()


def extract_powerbi_rows(
    results: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Extract rows from the Power BI Execute Queries API response.
    """
    print(f"Results : {results}")
    if not results:
        return []

    results = results.get(
        "results",
        []
    )

    if not results:
        return []

    tables = results[0].get("tables", [])
    print(f"tables : {tables}")
    if not tables:
        return []

    rows = tables[0].get("rows", [])
    print(f"Rows : {rows}")
    if not isinstance(rows, list):
        return []

    return rows


def create_report_chart(df: pd.DataFrame) -> None:
    """
    Create an appropriate chart based on the available
    categorical and numerical columns.
    """

    if df.empty:
        return

    categorical_columns = list(
        df.select_dtypes(
            include=["object", "category", "bool"]
        ).columns
    )

    numerical_columns = list(
        df.select_dtypes(include=["number"]).columns
    )

    # One numeric column and one categorical column
    if len(numerical_columns) == 1 and len(categorical_columns) == 1:
        numeric_column = numerical_columns[0]
        category_column = categorical_columns[0]

        fig = px.bar(
            df,
            x=numeric_column,
            y=category_column,
            orientation="h",
            title=f"{numeric_column} by {category_column}",
            text=numeric_column,
        )

        fig.update_layout(
            yaxis_title=category_column,
            xaxis_title=numeric_column,
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

        return

    # One numeric column and multiple categorical columns
    if len(numerical_columns) == 1 and len(categorical_columns) >= 2:
        numeric_column = numerical_columns[0]
        primary_category = categorical_columns[0]
        secondary_category = categorical_columns[1]

        fig = px.bar(
            df,
            x=primary_category,
            y=numeric_column,
            color=secondary_category,
            barmode="group",
            title=(
                f"{numeric_column} by "
                f"{primary_category} and {secondary_category}"
            ),
            text=numeric_column,
        )

        fig.update_layout(
            xaxis_title=primary_category,
            yaxis_title=numeric_column,
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

        return

    # Multiple numeric columns
    if len(numerical_columns) > 1:
        if categorical_columns:
            category_column = categorical_columns[0]

            melted_df = df.melt(
                id_vars=[category_column],
                value_vars=numerical_columns,
                var_name="Measure",
                value_name="Value",
            )

            fig = px.bar(
                melted_df,
                x=category_column,
                y="Value",
                color="Measure",
                barmode="group",
                title=f"Measures by {category_column}",
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
            )

        else:
            fig = px.scatter_matrix(
                df,
                dimensions=numerical_columns,
                title="Numeric relationship analysis",
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
            )

        return

    st.info(
        "The returned data does not contain enough numeric "
        "and categorical columns to generate a chart."
    )


def display_classification(
    classification: dict[str, Any],
) -> None:
    """
    Display the classification information.
    """

    st.info(
        classification.get(
            "question",
            "",
        )
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(
            "<div style='font-size:12px;'>Category</div>",
            unsafe_allow_html=True,
        )

        st.markdown(
            (
                "<div style='font-size:14px;"
                "font-weight:bold;'>"
                f"{classification.get('category', 'Unknown')}"
                "</div>"
            ),
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            "<div style='font-size:12px;'>Confidence</div>",
            unsafe_allow_html=True,
        )

        st.markdown(
            (
                "<div style='font-size:14px;"
                "font-weight:bold;'>"
                f"{classification.get('confidence', 0)}%"
                "</div>"
            ),
            unsafe_allow_html=True,
        )

    st.write("Hypothesis")

    hypothesis = classification.get(
        "hypothesis",
        "",
    )

    if hypothesis:
        st.info(hypothesis)
    else:
        st.info("No hypothesis was generated.")

    with st.expander(
        "View AI Reasoning",
        expanded=False,
    ):
        st.markdown(
            classification.get(
                "reasoning",
                "No reasoning was returned.",
            )
        )

        measure = classification.get("measure")

        dimensions = classification.get(
            "dimensions",
            [],
        )

        if measure:
            st.markdown(f"**Measure:** {measure}")

        if dimensions:
            st.markdown(
                "**Dimensions:** "
                + ", ".join(
                    str(item)
                    for item in dimensions
                )
            )


def request_powerbi_report(
    question: str,
) -> dict[str, Any]:
    """
    Call the FastAPI backend and return the JSON response.
    """

    try:
        response = requests.post(
            API_URL,
            json={
                "question": question,
            },
            timeout=API_TIMEOUT_SECONDS,
        )
        print(f"Response from backend :  {response.text!r}")

    except requests.exceptions.Timeout as exc:
        raise RuntimeError(
            "The report request timed out. "
            "The model or Power BI service may still be processing."
        ) from exc

    except requests.exceptions.ConnectionError as exc:
        raise RuntimeError(
            "Unable to connect to the FastAPI backend. "
            "Confirm that Uvicorn is running on port 8000."
        ) from exc

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Report request failed: {exc}"
        ) from exc

    try:
        response_data = response.json()
        print(f"Response JSON : {response_data}")
    except ValueError as exc:
        raise RuntimeError(
            f"The backend returned invalid JSON: {response.text!r}"
        ) from exc

    if response.status_code != 200:
        error_detail = response_data.get(
            "detail",
            response.text,
        )

        raise RuntimeError(
            f"Backend returned HTTP "
            f"{response.status_code}: {error_detail}"
        )
    print(f"Response data success or not : {response_data.get('success', False)}")
    print(response_data.get("success", False))
    if not response_data.get("success", False):
        raise RuntimeError(
            "The backend did not confirm successful report generation."
        )
    return response_data


# --------------------------------------------------
# Sidebar
# --------------------------------------------------
with st.sidebar:
    st.title("⚙️ AI Reporting")

    st.markdown("---")

    st.subheader("Semantic Model for EL Inspection")
    st.write("Generate DAX query")
    st.write("Access Power BI service")
    st.write("Generate reports")

    st.markdown("---")

    if st.button(
        "🗑️ Clear Chat",
        use_container_width=True,
    ):
        st.session_state.messages = []
        st.rerun()


# --------------------------------------------------
# Header
# --------------------------------------------------
st.markdown(
    "<h3 style='margin-bottom:0;'>🤖 AI Reporting</h3>",
    unsafe_allow_html=True,
)

st.caption(
    "Ask your queries in normal speaking language, "
    "and I can provide the necessary reports."
)


# --------------------------------------------------
# Display previous chat messages
# --------------------------------------------------
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# --------------------------------------------------
# User input
# --------------------------------------------------
prompt = st.chat_input("Ask a question...")


if prompt:
    st.session_state.messages.append(
        {
            "role": "user",
            "content": prompt,
        }
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            with st.spinner(
                "Classifying your question..."
            ):
                classification_response = classify_question(
                    prompt
                )

            if isinstance(
                classification_response,
                str,
            ):
                classification = json.loads(
                    classification_response
                )
            elif isinstance(
                classification_response,
                dict,
            ):
                classification = classification_response
            else:
                raise RuntimeError(
                    "Classifier returned an unsupported response type."
                )

            display_classification(
                classification
            )

            with st.spinner(
                "Generating DAX and retrieving Power BI data..."
            ):
                api_response = request_powerbi_report(
                    prompt
                )
            print(f"Hi I am here : {api_response}")
            generated_dax = api_response.get(
                "dax",
                "",
            )
            print(f"generated dax report is : {generated_dax}")

            report_data = api_response.get(
                "results",
                {},
            )
            print(report_data)
            rows = extract_powerbi_rows(
                report_data
            )

            with st.expander(
                "View Generated DAX",
                expanded=False,
            ):
                if generated_dax:
                    st.code(
                        generated_dax,
                        language="sql",
                    )
                else:
                    st.warning(
                        "No DAX query was returned."
                    )

            if not rows:
                st.warning(
                    "The query completed successfully, "
                    "but Power BI returned no rows."
                )

            else:
                df = pd.DataFrame(rows)

                df.rename(
                    columns={
                        column: clean_column_name(column)
                        for column in df.columns
                    },
                    inplace=True,
                )

                # Attempt to convert numeric-looking values.
                for column in df.columns:
                    if df[column].dtype == "object":
                        converted_column = pd.to_numeric(
                            df[column],
                            errors="ignore",
                        )

                        df[column] = converted_column

                st.success(
                    f"Retrieved {len(df)} rows from Power BI."
                )

                create_report_chart(df)

                st.subheader("Report Data")

                st.dataframe(
                    df,
                    use_container_width=True,
                    hide_index=True,
                )

                assistant_message = (
                    f"Report generated successfully. "
                    f"{len(df)} rows were returned."
                )

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": assistant_message,
                    }
                )

        except json.JSONDecodeError as exc:
            st.error(
                f"Unable to parse the classifier response: {exc}"
            )

        except Exception as exc:
            st.error(
                f"Unable to retrieve report data: {exc}"
            )