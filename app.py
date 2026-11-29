import streamlit as st

from src.agents.agents import (
    build_reader_agent,
    build_search_agent,
    critic_chain,
    writer_chain,
)


def extract_text(output) -> str:
    """Normalize LangGraph message dicts/objects or chain string outputs into text."""
    if isinstance(output, str):
        return output
    if isinstance(output, dict) and "messages" in output and output["messages"]:
        last_msg = output["messages"][-1]
        content = getattr(last_msg, "content", last_msg)
        if isinstance(content, list):
            return "\n".join(
                part.get("text", str(part)) if isinstance(part, dict) else str(part)
                for part in content
            )
        return str(content)
    if hasattr(output, "content"):
        return str(output.content)
    return str(output)


def run_pipeline_with_ui(topic: str) -> dict:
    state = {}

    with st.status("Running multi-agent research pipeline...", expanded=True) as status:
        # Step 1: Search Agent
        st.write("**Step 1/4 — Search Agent:** Finding recent and reliable sources...")
        search_agent = build_search_agent()
        search_raw = search_agent.invoke({
            "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
        })
        state["search_results"] = extract_text(search_raw)

        # Step 2: Reader Agent
        st.write("**Step 2/4 — Reader Agent:** Selecting top URL and scraping full content...")
        reader_agent = build_reader_agent()
        reader_raw = reader_agent.invoke({
            "messages": [(
                "user",
                f"Based on the following search results about '{topic}', "
                f"pick the most relevant URL and scrape it for deeper content.\n\n"
                f"Search Results:\n{state['search_results'][:800]}"
            )]
        })
        state["scraped_content"] = extract_text(reader_raw)

        # Step 3: Writer Chain
        st.write("**Step 3/4 — Writer Chain:** Drafting the research report...")
        research_combined = (
            f"SEARCH RESULTS:\n{state['search_results']}\n\n"
            f"DETAILED SCRAPED CONTENT:\n{state['scraped_content']}"
        )
        writer_raw = writer_chain.invoke({
            "topic": topic,
            "research": research_combined,
        })
        state["report"] = extract_text(writer_raw)

        # Step 4: Critic Chain
        st.write("**Step 4/4 — Critic Chain:** Reviewing report quality and accuracy...")
        critic_raw = critic_chain.invoke({
            "report": state["report"],
        })
        state["feedback"] = extract_text(critic_raw)

        status.update(label="Research pipeline complete.", state="complete", expanded=False)

    return state


def main() -> None:
    st.set_page_config(
        page_title="Multi-Agent Research Studio",
        page_icon="🔎",
        layout="wide",
    )

    st.title("Multi-Agent Research System")
    st.caption("Search → Scrape → Draft → Critique")

    if "results" not in st.session_state:
        st.session_state.results = None
    if "last_topic" not in st.session_state:
        st.session_state.last_topic = ""

    with st.form("research_form", clear_on_submit=False):
        col1, col2 = st.columns([5, 1])
        with col1:
            topic = st.text_input(
                "Research Topic",
                placeholder="e.g., AI agent trends in 2026",
                label_visibility="collapsed",
            )
        with col2:
            submitted = st.form_submit_button("Run Research", use_container_width=True, type="primary")

    if submitted:
        cleaned_topic = topic.strip()
        if not cleaned_topic:
            st.warning("Enter a research topic before running the pipeline.")
        else:
            st.session_state.last_topic = cleaned_topic
            st.session_state.results = run_pipeline_with_ui(cleaned_topic)

    results = st.session_state.results
    if results:
        st.divider()

        tab_report, tab_critic, tab_search, tab_scraped = st.tabs([
            "📄 Final Report",
            "🧐 Critic Feedback",
            "🔍 Search Results",
            "🌐 Scraped Content",
        ])

        with tab_report:
            st.markdown(results["report"])
            safe_filename = f"{st.session_state.last_topic.lower().replace(' ', '_')[:40]}_report.md"
            st.download_button(
                label="Download Report (.md)",
                data=results["report"],
                file_name=safe_filename or "research_report.md",
                mime="text/markdown",
            )

        with tab_critic:
            st.markdown(results["feedback"])

        with tab_search:
            st.markdown(results["search_results"])

        with tab_scraped:
            st.markdown(results["scraped_content"])


if __name__ == "__main__":
    main()
