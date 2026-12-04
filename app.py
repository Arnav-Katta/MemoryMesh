
import html
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import networkx as nx

from database.db import init_db, fetch_all_memories, clear_database
from core.extractor import extract_fact
from core.memory_store import add_memory, resolve_conflict
from core.conflict_engine import summarize_memory_state, get_conflicts
from core.graph_engine import build_memory_graph
from core.retrieval_engine import answer_question
from core.evaluation import run_evaluation
from core.source_reliability import evidence_score
from sample_data import load_demo_data


# --------------------------------------------------
# INITIALIZATION
# --------------------------------------------------

st.set_page_config(
    page_title="MemoryMesh Advanced",
    page_icon="🧠",
    layout="wide"
)

init_db()


# --------------------------------------------------
# MEMORY EVOLUTION RESULT DISPLAY
# --------------------------------------------------

def display_evolution_result(result, fact=None):

    decision = result.get("decision", "UNKNOWN")
    reason = result.get("reason", result.get("message", ""))

    st.markdown("### Memory evolution result")

    decision_messages = {
        "NEW": st.success,
        "REJECT": st.info,
        "COEXIST": st.success,
        "REPLACE": st.success,
        "MODIFY": st.success,
        "CONFLICT": st.warning,
    }

    display = decision_messages.get(decision, st.info)
    display(f"Decision: {decision}")

    if fact:
        col1, col2 = st.columns(2)

        with col1:
            st.write(f"**Subject:** {fact.get('subject', '')}")
            st.write(f"**Attribute:** {fact.get('attribute', '')}")
            st.write(f"**Value:** {fact.get('value', '')}")

        with col2:
            st.write(f"**Context:** {fact.get('context', 'general')}")
            st.write(f"**Relation:** {fact.get('relation', 'assertion')}")

    st.write(f"**Reason:** {reason}")

    affected = result.get("affected_memory_ids", [])

    if affected:
        st.write(
            "**Affected memories:** "
            + ", ".join(f"#{memory_id}" for memory_id in affected)
        )

    if result.get("id") is not None:
        st.caption(
            f"Memory ID: #{result['id']} · Status: {result['status']}"
        )


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown("""
<style>
.block-container {
    padding-top: 1.6rem;
    padding-bottom: 2rem;
}

.hero {
    padding: 1.25rem 1.5rem;
    border-radius: 16px;
    background: linear-gradient(110deg,#111827,#1e3a5f);
    color: white;
    margin-bottom: 1rem;
}

.hero h1 {
    margin: 0;
    font-size: 2.2rem;
}

.hero p {
    margin: .45rem 0 0 0;
    color: #dbeafe;
}

.small-muted {
    color: #94a3b8;
    font-size: .85rem;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <h1>🧠 MemoryMesh</h1>
    <p>
        Conflict-aware long-term memory · Semantic matching ·
        Temporal reasoning · Context-aware memory evolution
    </p>
</div>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.header("MemoryMesh controls")

    st.caption("Advanced offline-first prototype · SQLite storage")

    if st.button("Load demonstration data", width="stretch"):
        load_demo_data()
        st.success("Demo memories loaded.")
        st.rerun()

    if st.button("Clear all memories", width="stretch"):
        clear_database()
        st.success("Memory store cleared.")
        st.rerun()

    st.divider()

    st.markdown("**Supported input examples**")

    st.code(
        "Server A uses Python 3.10 in Production\n"
        "Server A utilizes Python 3.10 in Production\n"
        "Server A uses Python 3.12 in Testing\n"
        "Server A migrated to Python 3.12 in Production\n"
        "Server A does not use Python 3.10 in Production",
        language="text"
    )

    st.caption(
        "MemoryMesh supports selected natural-language patterns, "
        "context detection, semantic duplicate detection and "
        "conflict-aware memory evolution."
    )


# --------------------------------------------------
# MEMORY STATISTICS
# --------------------------------------------------

stats = summarize_memory_state()

cols = st.columns(4)

for col, label, key in zip(
    cols,
    ["Total memories", "Current", "Historical", "Conflicts"],
    ["total", "current", "historical", "conflicts"]
):
    col.metric(label, stats[key])


# --------------------------------------------------
# MAIN TABS
# --------------------------------------------------

tabs = st.tabs([
    "Overview",
    "Add memory",
    "Memory explorer",
    "Knowledge graph",
    "Ask memory",
    "Evaluation"
])


# ==================================================
# TAB 1: OVERVIEW
# ==================================================

with tabs[0]:

    left, right = st.columns([1.25, 1])

    with left:

        st.subheader("Memory health")

        if stats["total"] == 0:

            st.info(
                "Your memory store is empty. "
                "Load demonstration data or add a memory."
            )

        else:

            chart = pd.DataFrame({
                "Status": [
                    "Current",
                    "Historical",
                    "Conflict",
                    "Duplicate"
                ],
                "Count": [
                    stats["current"],
                    stats["historical"],
                    stats["conflicts"],
                    stats["duplicates"]
                ]
            })

            st.bar_chart(
                chart.set_index("Status"),
                height=260
            )

    with right:

        st.subheader("System principles")

        st.markdown("""
        - **Preserve, don't overwrite:** historical facts remain available.
        - **Compare meaning:** normalize wording before classifying duplicates.
        - **Context awareness:** different environments can maintain separate facts.
        - **Flag uncertainty:** contradictions are preserved for review.
        - **Track provenance:** source reliability contributes to evidence ranking.
        - **Respect time:** memories have validity intervals.
        """)

    st.subheader("Recent memory activity")

    recent = fetch_all_memories()[:8]

    if recent:

        recent_df = pd.DataFrame(recent)

        recent_columns = [
            "id",
            "subject",
            "attribute",
            "value",
            "context",
            "status",
            "source",
            "valid_from"
        ]

        st.dataframe(
            recent_df[recent_columns],
            width="stretch",
            hide_index=True
        )


# ==================================================
# TAB 2: ADD MEMORY
# ==================================================

with tabs[1]:

    st.subheader("Add a memory")

    st.write(
        "Enter a statement. MemoryMesh extracts the subject, "
        "attribute, value and context where supported."
    )

    # ----------------------------------------------
    # NATURAL LANGUAGE ENTRY
    # ----------------------------------------------

    with st.form("natural_memory_form", clear_on_submit=True):

        raw_text = st.text_area(
            "Memory statement",
            placeholder="Server A uses Python 3.10 in Production"
        )

        source = st.text_input(
            "Source / provenance",
            value="User input"
        )

        confidence = st.slider(
            "Source confidence",
            0.10,
            1.00,
            0.90,
            0.05
        )

        valid_from = st.date_input(
            "Valid from",
            value=date.today()
        )

        operation = st.selectbox(
            "Memory operation",
            [
                "Automatic",
                "Explicit correction (MODIFY)"
            ]
        )

        submitted = st.form_submit_button(
            "Analyze and store memory",
            width="stretch"
        )

    if submitted:

        fact = extract_fact(raw_text)

        if not fact:

            st.error(
                "Could not safely extract this statement. "
                "Use a supported sentence or the structured entry form."
            )

        else:

            if operation == "Explicit correction (MODIFY)":
                fact["relation"] = "modification"

            result = add_memory(
                fact,
                source=source or "User input",
                confidence=confidence,
                valid_from=valid_from.isoformat()
            )

            display_evolution_result(result, fact)

    # ----------------------------------------------
    # STRUCTURED MEMORY ENTRY
    # ----------------------------------------------

    st.divider()

    st.subheader("Structured memory entry")

    with st.form("structured_memory_form", clear_on_submit=True):

        c1, c2 = st.columns(2)

        subject = c1.text_input(
            "Entity / subject",
            placeholder="Server A"
        )

        attribute = c2.text_input(
            "Attribute",
            value="runtime"
        )

        value = st.text_input(
            "Value",
            placeholder="Python 3.12"
        )

        context = st.selectbox(
            "Memory context",
            [
                "general",
                "production",
                "testing",
                "development",
                "staging",
                "qa",
                "uat",
                "local",
                "cloud"
            ]
        )

        structured_source = st.text_input(
            "Source",
            value="Manual structured entry"
        )

        structured_confidence = st.slider(
            "Confidence",
            0.10,
            1.00,
            0.90,
            0.05
        )

        structured_date = st.date_input(
            "Valid from",
            value=date.today()
        )

        structured_operation = st.selectbox(
            "Operation",
            [
                "Automatic",
                "Explicit correction (MODIFY)"
            ]
        )

        structured_submit = st.form_submit_button(
            "Save structured memory"
        )

    if structured_submit:

        if not subject.strip() or not attribute.strip() or not value.strip():

            st.error(
                "Subject, attribute and value are required."
            )

        else:

            structured_relation = (
                "modification"
                if structured_operation == "Explicit correction (MODIFY)"
                else "assertion"
            )

            fact = {
                "subject": subject.strip(),
                "attribute": attribute.strip().lower(),
                "value": value.strip(),
                "relation": structured_relation,
                "raw_text": f"{subject} {attribute}: {value}",
                "context": context
            }

            result = add_memory(
                fact,
                structured_source,
                structured_confidence,
                structured_date.isoformat()
            )

            display_evolution_result(result, fact)


# ==================================================
# TAB 3: MEMORY EXPLORER
# ==================================================

with tabs[2]:

    st.subheader("Memory explorer")

    all_memories = fetch_all_memories()

    if not all_memories:

        st.info("No memories available yet.")

    else:

        filter_status = st.multiselect(
            "Filter by status",
            [
                "current",
                "historical",
                "conflict",
                "duplicate"
            ],
            default=[
                "current",
                "historical",
                "conflict",
                "duplicate"
            ]
        )

        filtered = [
            memory
            for memory in all_memories
            if memory["status"] in filter_status
        ]

        if filtered:

            enriched = []

            for memory in filtered:

                enriched.append({
                    **memory,
                    **evidence_score(
                        memory["source"],
                        memory["confidence"]
                    )
                })

            display_df = pd.DataFrame(enriched)

            columns = [
                "id",
                "subject",
                "attribute",
                "value",
                "context",
                "status",
                "source",
                "confidence",
                "category",
                "reliability",
                "evidence_score",
                "valid_from",
                "valid_to",
                "notes"
            ]

            st.dataframe(
                display_df[columns],
                width="stretch",
                hide_index=True
            )

        else:

            st.info("No memories match the selected filters.")

        # ------------------------------------------
        # CONFLICT RESOLUTION
        # ------------------------------------------

        conflicts = get_conflicts()

        if conflicts:

            st.warning(
                "Conflicts need human review. "
                "Select the fact to retain as current."
            )

            options = {
                (
                    f"#{memory['id']} · "
                    f"{memory['subject']} = {memory['value']} · "
                    f"{memory.get('context', 'general')} · "
                    f"{memory['source']}"
                ): memory["id"]
                for memory in conflicts
            }

            chosen = st.selectbox(
                "Choose the correct memory",
                list(options.keys())
            )

            if st.button("Resolve conflict using selected memory"):

                if resolve_conflict(options[chosen]):

                    st.success(
                        "Conflict resolved. Other active values "
                        "in the same context were retained as historical."
                    )

                    st.rerun()


# ==================================================
# TAB 4: KNOWLEDGE GRAPH
# ==================================================

with tabs[3]:

    st.subheader("Knowledge graph")

    graph = build_memory_graph()

    if graph.number_of_nodes() == 0:

        st.info("Add memories to generate the graph.")

    else:

        pos = nx.spring_layout(
            graph,
            seed=11,
            k=1.1
        )

        # ------------------------------------------
        # RELATIONSHIP STYLES
        # ------------------------------------------

        edge_styles = {
            "duplicate_of": "#8b5cf6",
            "conflicts_with": "#ef4444",
            "supersedes": "#0ea5e9",
            "mentions_entity": "#94a3b8",
            "coexists_with": "#14b8a6",
        }

        edge_groups = {}

        for u, v, data in graph.edges(data=True):

            relation = data.get("label", "other")

            edge_groups.setdefault(
                relation,
                []
            ).append((u, v))

        edge_traces = []
        edge_annotations = []

        for relation, edges in edge_groups.items():

            color = edge_styles.get(
                relation,
                "#64748b"
            )

            edge_x = []
            edge_y = []

            hover_x = []
            hover_y = []
            hover_text = []

            for u, v in edges:

                x0, y0 = pos[u]
                x1, y1 = pos[v]

                edge_x.extend([
                    x0,
                    x1,
                    None
                ])

                edge_y.extend([
                    y0,
                    y1,
                    None
                ])

                hover_x.append(
                    (x0 + x1) / 2
                )

                hover_y.append(
                    (y0 + y1) / 2
                )

                hover_text.append(
                    f"<b>Relationship:</b> {html.escape(relation)}"
                    f"<br><b>From:</b> {html.escape(str(u))}"
                    f"<br><b>To:</b> {html.escape(str(v))}"
                )

                # Direction arrows for directed relationships.
                if relation in (
                    "duplicate_of",
                    "supersedes",
                    "mentions_entity",
                    "coexists_with"
                ):

                    dx = x1 - x0
                    dy = y1 - y0

                    edge_annotations.append({
                        "x": x0 + 0.88 * dx,
                        "y": y0 + 0.88 * dy,
                        "ax": x0 + 0.70 * dx,
                        "ay": y0 + 0.70 * dy,
                        "xref": "x",
                        "yref": "y",
                        "axref": "x",
                        "ayref": "y",
                        "showarrow": True,
                        "arrowhead": 3,
                        "arrowsize": 1.2,
                        "arrowwidth": 1.8,
                        "arrowcolor": color,
                        "text": ""
                    })

            # Relationship lines
            edge_traces.append(
                go.Scatter(
                    x=edge_x,
                    y=edge_y,
                    mode="lines",
                    name=relation,
                    line=dict(
                        width=2,
                        color=color
                    ),
                    hoverinfo="skip"
                )
            )

            # Hoverable relationship points
            edge_traces.append(
                go.Scatter(
                    x=hover_x,
                    y=hover_y,
                    mode="markers",
                    name=f"{relation} details",
                    showlegend=False,
                    marker=dict(
                        size=13,
                        color=color,
                        opacity=0.01
                    ),
                    customdata=hover_text,
                    hovertemplate="%{customdata}<extra></extra>"
                )
            )

        # ------------------------------------------
        # MEMORY NODE COLORS
        # ------------------------------------------

        color_map = {
            "current": "#22c55e",
            "historical": "#64748b",
            "conflict": "#f59e0b",
            "duplicate": "#8b5cf6"
        }

        node_x = []
        node_y = []
        node_text = []
        node_color = []

        for node, data in graph.nodes(data=True):

            x, y = pos[node]

            node_x.append(x)
            node_y.append(y)

            node_text.append(
                f"<b>{html.escape(str(node))}</b><br>"
                f"{html.escape(str(data['label']))}<br>"
                f"Status: {html.escape(str(data['status']))}"
            )

            node_color.append(
                color_map.get(
                    data["status"],
                    "#3b82f6"
                )
            )

        node_trace = go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            name="Memory nodes",
            showlegend=False,
            text=list(graph.nodes()),
            textposition="top center",
            hovertext=node_text,
            hoverinfo="text",
            marker=dict(
                size=29,
                color=node_color,
                line=dict(
                    width=1.5,
                    color="white"
                )
            )
        )

        # ------------------------------------------
        # STATUS LEGEND
        # ------------------------------------------

        status_legend_traces = []

        for status, color in color_map.items():

            status_legend_traces.append(
                go.Scatter(
                    x=[None],
                    y=[None],
                    mode="markers",
                    name=status.capitalize(),
                    marker=dict(
                        size=11,
                        color=color,
                        line=dict(
                            width=1,
                            color="white"
                        )
                    ),
                    hoverinfo="skip"
                )
            )

        # ------------------------------------------
        # FINAL GRAPH
        # ------------------------------------------

        fig = go.Figure(
            data=edge_traces + status_legend_traces + [node_trace]
        )

        fig.update_layout(
            height=580,
            showlegend=True,
            hovermode="closest",
            margin=dict(
                l=20,
                r=20,
                t=40,
                b=20
            ),
            annotations=edge_annotations,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="left",
                x=0
            ),
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        st.caption(
            "Node colors represent memory status. "
            "Edge colors represent relationship types. "
            "Hover over connections to inspect their relationships."
        )

        st.markdown("""
        **Relationship legend**

        - <span style="color:#8b5cf6">●</span> Purple: Duplicate
        - <span style="color:#ef4444">●</span> Red: Conflict
        - <span style="color:#0ea5e9">●</span> Blue: Supersession
        - <span style="color:#94a3b8">●</span> Grey: Entity mention
        - <span style="color:#14b8a6">●</span> Teal: Coexistence
        """, unsafe_allow_html=True)


# ==================================================
# TAB 5: ASK MEMORY
# ==================================================

with tabs[4]:

    st.subheader("Ask your memory")

    question = st.text_input(
        "Ask a question",
        placeholder="What is the current Python version on Server A?"
    )

    if st.button(
        "Retrieve answer",
        type="primary"
    ):

        if not question.strip():

            st.warning("Enter a question first.")

        else:

            result = answer_question(question)

            st.markdown(
                "### " + result["answer"]
            )

            st.write(
                result["explanation"]
            )

            if result["evidence"]:

                st.markdown("**Evidence used**")

                st.dataframe(
                    pd.DataFrame(result["evidence"]),
                    width="stretch",
                    hide_index=True
                )


# ==================================================
# TAB 6: EVALUATION
# ==================================================

with tabs[5]:

    st.subheader("Automated evaluation")

    report = run_evaluation()

    a, b, c = st.columns(3)

    a.metric(
        "Test cases",
        report["total"]
    )

    b.metric(
        "Passed",
        report["passed"]
    )

    c.metric(
        "Pass rate",
        f"{report['pass_rate']:.0%}"
    )

    evaluation_df = pd.DataFrame(
        report["results"]
    )

    if "actual" in evaluation_df.columns:

        evaluation_df["actual"] = evaluation_df["actual"].apply(
            lambda value: (
                str(value)
                if pd.notna(value)
                else ""
            )
        )

    st.dataframe(
        evaluation_df,
        width="stretch",
        hide_index=True
    )

    st.caption(
        report["note"]
    )

    st.info(
        "For formal calibration and benchmark claims, collect a labeled "
        "evaluation dataset. Evidence scores in this prototype are "
        "transparent heuristics, not calibrated probabilities."
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "MemoryMesh Advanced Prototype · "
    "Offline semantic normalization, context-aware memory evolution "
    "and explainable evidence heuristics. "
    "No external AI API key is required."
)
