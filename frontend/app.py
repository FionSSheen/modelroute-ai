
import sys
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px


ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from frontend.api_client import (
    APIError,
    api_request,
    check_health,
    get_models,
    generate_response,
    get_overview,
    get_model_comparison,
    get_task_distribution,
    get_cost_analysis,
    get_cache_efficiency,
    get_logs
)


st.set_page_config(
    page_title="ModelRoute AI",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)


st.markdown("""
<style>

[data-testid="stMetric"] {
    background-color: rgba(128, 128, 128, 0.08);
    border: 1px solid rgba(128, 128, 128, 0.2);
    padding: 18px;
    border-radius: 12px;
}

.stButton > button {
    border-radius: 8px;
}

.block-container {
    padding-top: 2rem;
}

</style>
""", unsafe_allow_html=True)


def show_error(error):

    st.error(str(error))

    st.info(
        "Check whether the FastAPI backend "
        "is running on port 8000."
    )


def money(value):

    return f"${float(value or 0):.6f}"


def show_bar(data, x, y, title):

    if not data:
        st.info("No data available yet.")
        return

    df = pd.DataFrame(data)

    fig = px.bar(
        df,
        x=x,
        y=y,
        color=x,
        title=title,
        text_auto=True
    )

    fig.update_layout(
        showlegend=False,
        height=350
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )


def show_pie(distribution, title):

    if not distribution or sum(distribution.values()) == 0:

        st.info("No data available yet.")
        return

    df = pd.DataFrame({
        "Category": list(distribution.keys()),
        "Count": list(distribution.values())
    })

    fig = px.pie(
        df,
        names="Category",
        values="Count",
        title=title,
        hole=0.45
    )

    fig.update_layout(height=350)

    st.plotly_chart(
        fig,
        width="stretch"
    )


def overview_page():

    st.title("Performance Overview")
    st.caption("Cost estimates exclude any model without configured pricing.")

    st.caption(
        "Monitor the overall performance "
        "of ModelRoute AI."
    )

    try:

        data = get_overview()
        comparison = get_model_comparison()
        tasks = get_task_distribution()

    except APIError as error:

        show_error(error)
        return

    cache = data.get("cache", {})

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Requests",
        data.get("total_requests", 0)
    )

    c2.metric(
        "Average Latency",
        f'{data.get("average_latency_ms", 0):.2f} ms'
    )

    c3.metric(
        "Cache Hit Rate",
        f'{cache.get("hit_rate", 0):.2f}%'
    )

    c4.metric(
        "Estimated Cost",
        money(data.get("total_estimated_cost", 0))
    )

    st.divider()

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Total Tokens",
        data.get("total_tokens", 0)
    )

    c2.metric(
        "P95 Latency",
        f'{data.get("p95_latency_ms", 0):.2f} ms'
    )

    c3.metric(
        "Models Used",
        data.get("unique_models", 0)
    )

    st.divider()

    left, right = st.columns(2)

    with left:

        models = comparison.get("models", [])

        model_data = [
            {
                "Model": item["model"],
                "Requests": item["total_requests"]
            }
            for item in models
        ]

        show_bar(
            model_data,
            "Model",
            "Requests",
            "Model Usage"
        )

    with right:

        show_pie(
            tasks.get("task_distribution", {}),
            "Task Distribution"
        )

    latency_data = [
        {
            "Metric": "Minimum",
            "Latency (ms)": data.get(
                "minimum_latency_ms", 0
            )
        },
        {
            "Metric": "P50",
            "Latency (ms)": data.get(
                "p50_latency_ms", 0
            )
        },
        {
            "Metric": "Average",
            "Latency (ms)": data.get(
                "average_latency_ms", 0
            )
        },
        {
            "Metric": "P95",
            "Latency (ms)": data.get(
                "p95_latency_ms", 0
            )
        },
        {
            "Metric": "Maximum",
            "Latency (ms)": data.get(
                "maximum_latency_ms", 0
            )
        }
    ]

    show_bar(
        latency_data,
        "Metric",
        "Latency (ms)",
        "Latency Analysis"
    )

    left, right = st.columns(2)

    with left:

        show_pie(
            tasks.get(
                "complexity_distribution", {}
            ),
            "Complexity Distribution"
        )

    with right:

        show_pie(
            tasks.get(
                "routing_distribution", {}
            ),
            "Routing Distribution"
        )


def playground_page():

    st.title("AI Playground")

    st.caption(
        "Submit prompts and explore "
        "intelligent model routing."
    )

    try:

        model_data = get_models()

    except APIError as error:

        show_error(error)
        return

    options = ["auto"]

    for item in model_data.get("models", []):

        if isinstance(item, str):

            name = item

        else:

            name = (
                item.get("id")
                or item.get("name")
                or item.get("model")
                or item.get("model_id")
            )

        if name and name not in options:

            options.append(name)

    if len(options) == 1:

        st.warning(
            "No manual models were detected. "
            "Automatic routing is still available."
        )

    live = any(item.get("type") == "live" for item in model_data["models"])
    if live:
        try:
            budget = api_request("GET", "/budget")
        except APIError as error:
            show_error(error)
            return
        st.caption(f"Local 24h budget at page load · {budget['remaining']} of {budget['limit']} calls left · "
                   f"{budget['known_tokens']} reported tokens · {budget['unreported']} calls without usage")
        if budget["remaining"] <= 1:
            st.warning("Local budget nearly or fully used. Preview routes for free.")
        st.info("Hosted calls use provider quota. Wait 12 seconds between calls. Hosted retries and fallback are disabled.")
    else:
        st.info("Offline demo · Mock models simulate timing and echo your prompt.")

    with st.form("generation_form"):

        selected_model = st.selectbox(
            "Select AI Model",
            options,
            format_func=lambda value:
                "Automatic - Intelligent Routing"
                if value == "auto"
                else value
        )

        prompt = st.text_area(
            "Enter your prompt",
            height=180,
            max_chars=4000,
            placeholder="Explain artificial intelligence..."
        )

        use_cache = st.checkbox(
            "Enable response caching",
            value=False,
            help="Stores prompts and replies in SQLite for reuse for up to one hour."
        )
        policy = st.selectbox("Automatic routing preference", ["balanced", "fast", "advanced"],
                              help="Manual selection overrides this setting.")
        fallback = st.checkbox("Allow mock tier fallback", value=True)
        preview = st.form_submit_button("Preview route without generation")

        submitted = st.form_submit_button(
            "Generate Response",
            type="primary",
            width="stretch"
        )

    if preview:
        st.session_state.pop("generation_result", None)
        try:
            route = api_request("POST", "/route", json=dict(prompt=prompt, model=selected_model, policy=policy))
            st.subheader(route["selected_model"])
            st.write(route["reason"])
            st.caption(f'{route["task_type"]} · {route["complexity"]} · {route["word_count"]} words')
        except APIError as error:
            show_error(error)
        return

    if submitted:

        if not prompt.strip():

            st.warning("Please enter a prompt.")

        else:

            st.session_state.pop(
                "generation_result", None
            )

            try:

                with st.spinner(
                    "Processing your request..."
                ):

                    result = generate_response(
                        prompt.strip(),
                        selected_model,
                        use_cache, policy=policy, allow_fallback=fallback
                    )

                st.session_state[
                    "generation_result"
                ] = result

            except APIError as error:

                show_error(error)

    result = st.session_state.get(
        "generation_result"
    )

    if not result:

        return

    st.divider()

    st.subheader("Generated Response")

    if result.get("mode") == "mock":

        st.info(
            "This response is from a mock AI model."
        )

    if result.get("mode") == "live" and not result.get("pricing_configured"):
        st.warning("No price configured. The zero estimate excludes hosted charges.")

    if result.get("truncated"):
        st.warning("Output limit reached. This answer may be incomplete and was not cached.")
    import re
    answer = result.get("response", "No response returned.")
    # Prevent embedded Markdown images from triggering remote requests.
    st.markdown(re.sub(r"!(?=\[)", r"\!", answer))
    st.caption("Served by")
    st.code(result["selected_model"], language=None)

    routing = result.get("routing", {})
    execution = result.get("execution", {})
    cache = result.get("cache", {})

    if result["execution"]["fallback_used"]:
        st.warning("The preferred model failed. A fallback served this request.")
    st.subheader("Request Performance")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Selected Model",
        result.get("selected_model", "Unknown").split("/")[-1].replace("gpt-oss-", "")
    )

    c2.metric(
        "Latency",
        f'{result.get("latency_ms", 0):.2f} ms'
    )

    c3.metric(
        "Cache",
        cache.get("type", "disabled").title()
    )

    c4.metric(
        "Estimated Cost",
        money(result.get("estimated_cost", 0))
    )

    left, right = st.columns(2)

    with left:

        st.subheader("Routing Details")

        st.write(
            "Routing mode:",
            result.get("routing_mode", "Unknown")
        )

        st.write(
            "Task type:",
            routing.get("task_type", "Unknown")
        )

        st.write(
            "Complexity:",
            routing.get("complexity", "Unknown")
        )

        st.info(
            routing.get(
                "reason",
                "No routing explanation available."
            )
        )

    with right:

        st.subheader("Execution Details")

        st.write(
            "Attempts:",
            execution.get("total_attempts", 0)
        )

        st.write(
            "Fallback used:",
            execution.get("fallback_used", False)
        )

        st.write(
            "Input tokens:",
            result.get("input_tokens", 0)
        )

        st.write(
            "Output tokens:",
            result.get("output_tokens", 0)
        )

        if cache.get("hit"):

            st.success("Response served from cache.")

        if cache.get("similarity") is not None:

            st.write(
                "Similarity:",
                cache["similarity"]
            )

    with st.expander("View Complete API Response"):

        st.json(result)


def models_page():

    st.title("Model Comparison")

    st.caption(
        "Compare observed model performance, "
        "usage and estimated costs."
    )

    try:

        data = get_model_comparison()

    except APIError as error:

        show_error(error)
        return

    models = data.get("models", [])

    if not models:

        st.info(
            "Generate some requests in the "
            "AI Playground first."
        )
        return

    c1, c2 = st.columns(2)

    c1.metric(
        "Fastest Observed Model",
        data.get("fastest_observed_model") or "N/A"
    )

    c2.metric(
        "Lowest Average Recorded Cost",
        data.get("lowest_average_cost_model") or "N/A"
    )

    st.caption(
        "These comparisons include cached requests "
        "and do not measure response quality."
    )

    df = pd.DataFrame(models)

    left, right = st.columns(2)

    with left:

        show_bar(
            models,
            "model",
            "average_latency_ms",
            "Average Latency (ms)"
        )

    with right:

        show_bar(
            models,
            "model",
            "total_requests",
            "Requests per Model"
        )

    show_bar(
        models,
        "model",
        "total_estimated_cost",
        "Estimated Cost by Model (USD)"
    )

    st.subheader("Detailed Model Statistics")

    st.dataframe(
        df,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Download Model Statistics",
        data=df.to_csv(index=False),
        file_name="model_statistics.csv",
        mime="text/csv"
    )


def cache_page():

    st.title("Cache Analytics")

    st.caption(
        "Monitor exact caching and "
        "TF-IDF similarity caching."
    )

    try:

        data = get_cache_efficiency()

    except APIError as error:

        show_error(error)
        return

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Cache Hit Rate",
        f'{data.get("hit_rate", 0):.2f}%'
    )

    c2.metric(
        "Cached Responses",
        data.get("cached_responses", 0)
    )

    c3.metric(
        "Provider Requests Avoided",
        data.get("provider_calls_avoided", 0)
    )

    c4.metric(
        "Miss Rate",
        f'{data.get("miss_rate", 0):.2f}%'
    )

    distribution = {
        "Exact Hits": data.get("exact_hits", 0),
        "Similarity Hits": data.get("semantic_hits", 0),
        "Misses": data.get("cache_misses", 0)
    }

    left, right = st.columns(2)

    with left:

        show_pie(
            distribution,
            "Cache Distribution"
        )

    with right:

        chart_data = [
            {
                "Cache Type": key,
                "Requests": value
            }
            for key, value in distribution.items()
        ]

        show_bar(
            chart_data,
            "Cache Type",
            "Requests",
            "Cache Performance"
        )

    st.subheader("Cache Statistics")

    st.dataframe(
        pd.DataFrame([data]),
        width="stretch",
        hide_index=True
    )


def cost_page():

    st.title("Cost and Token Analytics")

    st.caption(
        "Monitor recorded estimated costs "
        "and token consumption."
    )

    try:

        data = get_cost_analysis()

    except APIError as error:

        show_error(error)
        return

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Total Estimated Cost",
        money(data.get("total_estimated_cost", 0))
    )

    c2.metric(
        "Average Cost per Request",
        money(data.get("average_cost_per_request", 0))
    )

    c3.metric(
        "Total Tokens",
        data.get("total_tokens", 0)
    )

    left, right = st.columns(2)

    with left:

        show_pie(
            {
                "Input Tokens":
                    data.get("total_input_tokens", 0),

                "Output Tokens":
                    data.get("total_output_tokens", 0)
            },
            "Token Distribution"
        )

    with right:

        show_bar(
            data.get("cost_by_model", []),
            "model",
            "estimated_cost",
            "Estimated Cost by Model (USD)"
        )

    st.info(
        "Mock model costs and token counts are "
        "simulated. Unpriced live models contribute zero. Check provider billing separately."
    )


def history_page():

    st.title("Request History")

    st.caption(
        "View requests recorded by the backend."
    )

    limit = st.slider(
        "Number of recent requests",
        min_value=10,
        max_value=100,
        value=20,
        step=10
    )

    try:

        data = get_logs(limit)

    except APIError as error:

        show_error(error)
        return

    logs = data.get("logs", [])

    if not logs:

        st.info("No request history available.")
        return

    df = pd.DataFrame(logs)

    st.metric("Displayed Requests", len(df))

    st.dataframe(
        df,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Download Request History",
        data=df.to_csv(index=False),
        file_name="request_history.csv",
        mime="text/csv"
    )

    st.caption(
        "Exported logs may contain private "
        "request information. Share carefully."
    )


with st.sidebar:

    st.title("⚡ ModelRoute AI")

    st.caption(
        "Intelligent Multi-LLM Gateway"
    )

    st.divider()

    try:

        health = check_health()

        if health.get("status") == "healthy":

            st.success("Backend Online")

        else:

            st.warning("Backend Status Unknown")

    except APIError:

        st.error("Backend Offline")

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "Overview",
            "AI Playground",
            "Model Comparison",
            "Cache Analytics",
            "Cost Analytics",
            "Request History"
        ]
    )

    st.divider()

    st.button(
        "Refresh Dashboard",
        width="stretch"
    )

    st.caption("ModelRoute AI v0.1.0")


if page == "Overview":

    overview_page()

elif page == "AI Playground":

    playground_page()

elif page == "Model Comparison":

    models_page()

elif page == "Cache Analytics":

    cache_page()

elif page == "Cost Analytics":

    cost_page()

elif page == "Request History":

    history_page()
