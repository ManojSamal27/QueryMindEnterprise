
import os
import requests
import pandas as pd
import streamlit as st

from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


st.set_page_config(
    page_title="QueryMind Enterprise",
    page_icon="🧠",
    layout="wide"
)


st.markdown("""
<style>
.block-container {
    max-width: 1100px;
    padding-top: 2rem;
}

[data-testid="stSidebar"] {
    border-right: 1px solid rgba(128,128,128,0.2);
}

.stChatMessage {
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)


if "messages" not in st.session_state:
    st.session_state.messages = []

if "user" not in st.session_state:
    st.session_state.user = None

if "api_key" not in st.session_state:
    st.session_state.api_key = ""


def get_headers():
    return {
        "X-API-Key": st.session_state.api_key
    }


def login(api_key):

    try:

        response = requests.get(
            f"{API_BASE_URL}/api/v1/me",
            headers={"X-API-Key": api_key},
            timeout=10
        )

        if response.status_code == 200:

            st.session_state.user = response.json()
            st.session_state.api_key = api_key
            st.session_state.messages = []

            return True

        st.sidebar.error("Invalid API key.")

    except requests.RequestException:

        st.sidebar.error("Backend is unavailable.")

    return False


def execute_query(question):

    try:

        response = requests.post(
            f"{API_BASE_URL}/api/v1/query",
            headers=get_headers(),
            json={"question": question},
            timeout=120
        )

        result = response.json()

        if response.status_code == 401:

            return {
                "success": False,
                "error": "Authentication failed. Please log in again."
            }

        if not isinstance(result, dict):

            return {
                "success": False,
                "error": "Unexpected backend response."
            }

        if "success" not in result:

            return {
                "success": False,
                "error": "The backend could not process the request."
            }

        return result

    except requests.Timeout:

        return {
            "success": False,
            "error": "The request timed out."
        }

    except (requests.RequestException, ValueError):

        return {
            "success": False,
            "error": "Unable to communicate with the backend."
        }


def render_result(result, index):

    if not result.get("success"):

        st.error(
            result.get("error", "Query failed.")
        )

        return

    rows = result.get("rows", [])

    if rows:

        dataframe = pd.DataFrame(rows)

        st.success("Query executed successfully.")

        st.dataframe(
            dataframe,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            label="Download CSV",
            data=dataframe.to_csv(index=False),
            file_name=f"querymind_result_{index}.csv",
            mime="text/csv",
            key=f"download_{index}"
        )

    else:

        st.info("No matching records found.")

    metrics = result.get("metrics", {})

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Rows",
        result.get("row_count", 0)
    )

    col2.metric(
        "Response time",
        f"{metrics.get('total_time', 0):.2f}s"
    )

    col3.metric(
        "Tokens",
        metrics.get("total_tokens", 0)
    )

    col4.metric(
        "Attempts",
        result.get("attempts", 0)
    )

    with st.expander("View SQL"):

        st.markdown("**Generated SQL**")

        st.code(
            result.get("generated_sql") or "",
            language="sql"
        )

        st.markdown("**Validated SQL**")

        st.code(
            result.get("validated_sql") or "",
            language="sql"
        )

    with st.expander("Execution details"):

        st.json({
            "request_id": result.get("request_id"),
            "status": result.get("status"),
            "role": result.get("role"),
            "metrics": metrics
        })


with st.sidebar:

    st.title("🧠 QueryMind")

    st.caption("Enterprise AI Data Assistant")

    st.divider()

    if st.session_state.user is None:

        st.subheader("Secure Login")

        with st.form("login_form"):

            api_key = st.text_input(
                "API Key",
                type="password"
            )

            submitted = st.form_submit_button(
                "Sign In",
                use_container_width=True
            )

            if submitted:

                if login(api_key):
                    st.rerun()

    else:

        user = st.session_state.user

        st.success("Authenticated")

        st.write(
            f"**User:** {user['username']}"
        )

        st.write(
            f"**Role:** {user['role']}"
        )

        st.divider()

        if st.button(
            "New Chat",
            use_container_width=True
        ):

            st.session_state.messages = []
            st.rerun()

        if st.button(
            "Logout",
            use_container_width=True
        ):

            st.session_state.user = None
            st.session_state.api_key = ""
            st.session_state.messages = []

            st.rerun()

    st.divider()

    st.markdown("### About")

    st.caption(
        "QueryMind Enterprise converts natural "
        "language questions into validated SQL "
        "and retrieves authorized IAM data."
    )

    st.caption("Powered by Gemini and PostgreSQL")


st.title("QueryMind Enterprise")

st.caption(
    "Natural Language to SQL | "
    "IAM Intelligence | Secure Data Access"
)


if st.session_state.user is None:

    st.info("Please sign in using your API key.")

    st.stop()


if not st.session_state.messages:

    st.subheader("How can I help you today?")

    st.markdown("""
    Ask questions about your IAM data.

    **Example questions**

    - How many employees are there?
    - Show all inactive employees.
    - Which employees have critical access?
    - Show all pending access requests.

    Results depend on your assigned role.
    """)


for index, message in enumerate(
    st.session_state.messages
):

    with st.chat_message(message["role"]):

        if message["role"] == "user":

            st.write(message["content"])

        else:

            render_result(
                message["result"],
                index
            )


question = st.chat_input(
    "Ask a question about your IAM data..."
)


if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):

        st.write(question)

    with st.chat_message("assistant"):

        with st.spinner(
            "Analyzing question and executing query..."
        ):

            result = execute_query(question)

        index = len(st.session_state.messages)

        st.session_state.messages.append({
            "role": "assistant",
            "result": result
        })

        render_result(result, index)
