"""
callbacks.py
────────────
All Dash @app.callback registrations.
Imports the app instance from layout, and business logic from agents/rag/components.

Background job pattern
──────────────────────
run_pipeline is slow (~15-30s). Running it inside a callback blocks the Dash/Flask
server thread, which means the UI freezes — the loader spinner is rendered by
clientside JS but no Python callbacks can fire until the analysis finishes.

Fix: two-phase non-blocking approach.
  1. btn-run  → _trigger_analysis:  starts a daemon thread, writes job_id to
                store-job, enables dcc.Interval.  Returns immediately (~1ms).
  2. interval-poll → _poll_job:     fires every second, checks _jobs registry.
                When done, populates all outputs and disables the interval.
"""

import re
import base64
import os
import tempfile
import threading
import uuid

import dash
from dash import dcc, html, Input, Output, State, callback_context

from .layout     import app
from .agents     import run_pipeline, extract_scores_from_findings, llm
from .rag        import sanitize_name
from .components import (
    AGENTS,
    QUICK_PROMPTS,
    agent_row,
    chat_messages_ui,
    council_pane_content,
    news_pane_content,
    verdict_strip,
    file_manifest_ui,
)
from .config import chroma_client, embedding_fn

# ── Background job registry ───────────────────────────────────
# { job_id: {"status": "running"|"done"|"error", "result": dict|None, "error": str|None} }
_jobs: dict[str, dict] = {}

# ── Tab switching ─────────────────────────────────────────────

@app.callback(
    Output("pane-dd",      "style"),
    Output("pane-chat",    "style"),
    Output("pane-council", "style"),
    Output("pane-news",    "style"),
    Output("tab-dd",       "className"),
    Output("tab-chat",     "className"),
    Output("tab-council",  "className"),
    Output("tab-news",     "className"),
    Input("tab-dd",      "n_clicks"),
    Input("tab-chat",    "n_clicks"),
    Input("tab-council", "n_clicks"),
    Input("tab-news",    "n_clicks"),
    prevent_initial_call=False,
)
def switch_tab(a, b, c, d):
    ctx  = callback_context
    show, hide = {"display": "block"}, {"display": "none"}
    ON,   OFF  = "tab-btn active", "tab-btn"
    if not ctx.triggered:
        return show, hide, hide, hide, ON, OFF, OFF, OFF
    t = ctx.triggered[0]["prop_id"].split(".")[0]
    if t == "tab-chat":    return hide, show, hide, hide, OFF, ON,  OFF, OFF
    if t == "tab-council": return hide, hide, show, hide, OFF, OFF, ON,  OFF
    if t == "tab-news":    return hide, hide, hide, show, OFF, OFF, OFF, ON
    return show, hide, hide, hide, ON, OFF, OFF, OFF


# ── Council pane ──────────────────────────────────────────────

@app.callback(
    Output("pane-council", "children"),
    Input("store-findings", "data"),
    Input("store-active-agent", "data"),
    prevent_initial_call=True,
)
def update_council(findings, active):
    return council_pane_content(findings, active)


@app.callback(
    Output("store-active-agent", "data"),
    Input({"type": "council-tab", "index": dash.ALL}, "n_clicks"),
    prevent_initial_call=True,
)
def switch_council_tab(clicks):
    ctx = callback_context
    if not ctx.triggered or not any(v for v in clicks):
        return dash.no_update
    key = eval(ctx.triggered[0]["prop_id"].split(".")[0])["index"]
    return key


# ── News pane ─────────────────────────────────────────────────

@app.callback(
    Output("pane-news", "children"),
    Input("store-news", "data"),
    Input("store-company", "data"),
    prevent_initial_call=False,
)
def update_news_pane(articles, company):
    return news_pane_content(articles or [], company or "")


# ── File upload ───────────────────────────────────────────────

@app.callback(
    Output("file-manifest-wrap", "children"),
    Output("file-manifest-wrap", "style"),
    Output("upload-zone-wrap",   "style"),
    Output("btn-reupload",       "style"),
    Output("store-files",        "data"),
    Output("store-filenames",    "data"),
    Output("store-filesizes",    "data"),
    Input("upload-docs",  "contents"),
    Input("btn-reupload", "n_clicks"),
    State("upload-docs",  "filename"),
    prevent_initial_call=True,
)
def handle_upload(contents, reupload_clicks, filenames):
    ctx       = callback_context
    triggered = ctx.triggered[0]["prop_id"] if ctx.triggered else ""
    show_btn  = {"display": "inline-block"}
    hide_btn  = {"display": "none"}

    if "btn-reupload" in triggered:
        return html.Div(), {"display": "none"}, {"display": "block"}, hide_btn, [], [], {}

    if not contents:
        return html.Div(), {"display": "none"}, {"display": "block"}, hide_btn, [], [], {}

    saved, tmp, sizes = [], tempfile.mkdtemp(), {}
    for c, fn in zip(contents, filenames):
        _, cs = c.split(",")
        raw   = base64.b64decode(cs)
        path  = os.path.join(tmp, fn)
        with open(path, "wb") as f:
            f.write(raw)
        saved.append(path)
        kb        = len(raw) / 1024
        sizes[fn] = f"{kb:.0f} KB" if kb < 1024 else f"{kb/1024:.1f} MB"

    manifest = file_manifest_ui(filenames, sizes)
    return manifest, {"display": "block"}, {"display": "none"}, show_btn, saved, filenames, sizes


# ── Main analysis — Phase 1: trigger (returns immediately) ───

@app.callback(
    Output("store-job",       "data"),
    Output("interval-poll",   "disabled",  allow_duplicate=True),
    Output("agent-status-grid","children", allow_duplicate=True),
    Output("sys-badge",       "children",  allow_duplicate=True),
    Output("sys-badge",       "style",     allow_duplicate=True),
    Input("btn-run", "n_clicks"),
    State("input-company", "value"),
    State("store-files",   "data"),
    prevent_initial_call=True,
)
def _trigger_analysis(n, company, fps):
    """
    Fires the moment the user clicks Run.
    Spawns a daemon thread to run the pipeline, stores a job_id,
    enables the polling interval. Returns in ~1ms so the loader
    animation is never blocked.
    """
    if not company or not company.strip():
        company = "Target Company"

    job_id = str(uuid.uuid4())
    _jobs[job_id] = {"status": "running", "result": None, "error": None}

    def _worker():
        try:
            result = run_pipeline(company, fps or None)
            _jobs[job_id]["result"] = result
            _jobs[job_id]["status"] = "done"
        except Exception as e:
            import traceback; traceback.print_exc()
            _jobs[job_id]["error"]  = str(e)
            _jobs[job_id]["status"] = "error"

    threading.Thread(target=_worker, daemon=True).start()

    running_rows  = [agent_row(k, m, "running") for k, m in AGENTS.items()]
    running_badge = (
        [html.Div(className="sys-dot", style={"background": "#4f7cff"}), "Analyzing…"],
        {"color": "#4f7cff"},
    )
    return (
        {"job_id": job_id, "company": company},
        False,                  # enable interval
        running_rows,
        running_badge[0],
        running_badge[1],
    )


# ── Main analysis — Phase 2: poll (fires every 1s until done) 

def _build_outputs(result: dict):
    """Shared helper: turn a finished pipeline result into all callback outputs."""
    company  = result["company"]
    findings = result["findings"]
    report   = result["report"]
    t        = result["time"]

    ru = report.upper()
    if "RECOMMENDATION:** NO-GO" in ru or "RECOMMENDATION: NO-GO" in ru:
        v = "NO-GO"
    elif "CONDITIONAL GO" in ru:
        v = "CONDITIONAL GO"
    elif "RECOMMENDATION:** GO" in ru or "RECOMMENDATION: GO" in ru:
        v = "GO"
    else:
        v = "CONDITIONAL GO"

    m  = re.search(r"confidence score[*:\s]+(\d+)\s*/\s*10", report, re.IGNORECASE)
    sc = m.group(1) if m else "—"

    dim_sc = result.get("dim_scores") or extract_scores_from_findings(findings)
    vstrip = verdict_strip(company, v, sc, t, result.get("doc_stats", {}), dim_sc, findings)

    rout = html.Div(className="card", style={"marginTop": "0"}, children=[
        html.Div(style={
            "display": "flex", "justifyContent": "space-between", "alignItems": "center",
            "marginBottom": "12px", "paddingBottom": "10px", "borderBottom": "1px solid var(--border)",
        }, children=[
            html.Span("Full Report", style={
                "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px",
                "color": "var(--text-dim)", "textTransform": "uppercase", "letterSpacing": ".14em",
            }),
            html.Span(company, style={
                "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "11px", "color": "#4f7cff",
            }),
        ]),
        dcc.Markdown(report, className="report-md"),
    ])

    cached_tag  = " · Cached" if result.get("cached") else ""
    done_badge  = (
        [html.Div(className="sys-dot", style={"background": "#4caf7d"}), f"Complete — {t}s{cached_tag}"],
        {"color": "#4caf7d"},
    )
    done_rows   = [agent_row(k, m, "done") for k, m in AGENTS.items()]
    articles    = result.get("news", [])
    return findings, report, company, articles, vstrip, rout, done_rows, done_badge[0], done_badge[1]


@app.callback(
    Output("store-findings",    "data"),
    Output("store-report",      "data"),
    Output("store-company",     "data"),
    Output("store-news",        "data"),
    Output("verdict-strip",     "children"),
    Output("report-output",     "children"),
    Output("agent-status-grid", "children",  allow_duplicate=True),
    Output("sys-badge",         "children",  allow_duplicate=True),
    Output("sys-badge",         "style",     allow_duplicate=True),
    Output("loader",            "style",     allow_duplicate=True),
    Output("interval-poll",     "disabled",  allow_duplicate=True),
    Input("interval-poll", "n_intervals"),
    State("store-job",     "data"),
    prevent_initial_call=True,
)
def _poll_job(n_intervals, job_meta):
    """
    Fires every second while interval-poll is enabled.
    Checks the _jobs registry; propagates outputs only when the job is done.
    Disables the interval on completion or error so it stops firing.
    """
    nu = dash.no_update

    if not job_meta or "job_id" not in job_meta:
        return nu, nu, nu, nu, nu, nu, nu, nu, nu, {"display": "none"}, True

    job = _jobs.get(job_meta["job_id"])
    if not job or job["status"] == "running":
        return nu, nu, nu, nu, nu, nu, nu, nu, nu, nu, nu   # still running — keep interval alive

    # ── Job finished ──────────────────────────────────────────
    # Clean up registry entry to avoid unbounded growth
    _jobs.pop(job_meta["job_id"], None)

    if job["status"] == "error":
        err = html.Div(
            f"Error: {job['error']}",
            style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "11px",
                   "color": "#e05555", "padding": "8px 0"},
        )
        ebadge = (
            [html.Div(className="sys-dot", style={"background": "#e05555"}), "Error"],
            {"color": "#e05555"},
        )
        return (
            nu, nu, nu, nu,
            err, nu,
            [agent_row(k, m, "error") for k, m in AGENTS.items()],
            ebadge[0], ebadge[1],
            {"display": "none"}, True,      # hide loader, disable interval
        )

    findings, report, company, articles, vstrip, rout, done_rows, badge_children, badge_style = (
        _build_outputs(job["result"])
    )
    return (
        findings, report, company, articles,
        vstrip, rout, done_rows,
        badge_children, badge_style,
        {"display": "none"}, True,          # hide loader, disable interval
    )


# ── Chat: phase 1 (optimistic UI) ────────────────────────────

@app.callback(
    Output("store-chat-pending", "data"),
    Output("chat-messages",      "children", allow_duplicate=True),
    Output("chat-input",         "value"),
    Input("btn-chat-send",  "n_clicks"),
    Input("chat-input",     "n_submit"),
    Input({"type": "qp-chip", "index": dash.ALL}, "n_clicks"),
    State("chat-input",  "value"),
    State("store-chat",  "data"),
    prevent_initial_call=True,
)
def chat_phase1(n1, n2, qp_clicks, query, history):
    ctx = callback_context
    if not ctx.triggered:
        return dash.no_update, dash.no_update, dash.no_update

    triggered_id = ctx.triggered[0]["prop_id"]
    if "qp-chip" in triggered_id:
        idx = eval(triggered_id.split(".")[0])["index"]
        if not any(qp_clicks):
            return dash.no_update, dash.no_update, dash.no_update
        query = QUICK_PROMPTS[idx]

    if not query or not query.strip():
        return dash.no_update, dash.no_update, dash.no_update

    history = list(history or [])
    history.append({"role": "user", "content": query})
    return query, chat_messages_ui(history, thinking=True), ""


# ── Chat: phase 2 (LLM response) ─────────────────────────────

@app.callback(
    Output("chat-messages", "children"),
    Output("store-chat",    "data"),
    Input("store-chat-pending", "data"),
    State("store-chat",    "data"),
    State("store-company", "data"),
    State("store-report",  "data"),
    prevent_initial_call=True,
)
def chat_phase2(query, history, company, report):
    if not query or not query.strip():
        return dash.no_update, dash.no_update

    history = list(history or [])
    if not history or history[-1].get("content") != query or history[-1].get("role") != "user":
        history.append({"role": "user", "content": query})

    if not company:
        history.append({"role": "ai", "content": "No analysis loaded yet. Run a due diligence on Tab 01 first."})
        return chat_messages_ui(history), history

    try:
        doc_ctx = "No document context available."
        try:
            col     = chroma_client.get_collection(sanitize_name(company), embedding_function=embedding_fn)
            results = col.query(query_texts=[query], n_results=6)
            doc_ctx = "\n\n".join(results["documents"][0])
        except Exception:
            pass

        report_ctx = f"\n\nFULL DUE DILIGENCE REPORT:\n{report}" if report else ""
        answer = llm([
            {
                "role": "system",
                "content": (
                    "You are a senior M&A analyst who completed a full due diligence. "
                    "Answer directly and confidently. Cite specific figures, clauses, findings. "
                    "Use **bold** for key terms, bullet points for lists, prose for analysis. "
                    "Be concise but thorough."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Company: {company}\n\nDocument excerpts:\n{doc_ctx}"
                    f"{report_ctx}\n\nQuestion: {query}"
                ),
            },
        ])
    except Exception as e:
        answer = f"Error: {e}"

    history.append({"role": "ai", "content": answer})
    return chat_messages_ui(history), history


# ── Chat sidebar ──────────────────────────────────────────────

@app.callback(
    Output("chat-sidebar-threads", "children"),
    Output("chat-sidebar-count",   "children"),
    Input("store-chat", "data"),
    prevent_initial_call=False,
)
def update_sidebar(history):
    history   = history or []
    user_msgs = [m for m in history if m["role"] == "user"]
    count     = len(history)

    if not user_msgs:
        return [html.Div(
            "Conversation history will appear here.",
            style={"fontSize": "10px", "color": "var(--text-dimmer)",
                   "fontFamily": "'IBM Plex Mono',monospace",
                   "textAlign": "center", "padding": "20px 0"},
        )], "0 msgs"

    threads = []
    for i, m in enumerate(user_msgs):
        is_active = (i == len(user_msgs) - 1)
        threads.append(html.Div(
            className=f"chat-thread-item {'active' if is_active else ''}",
            children=[
                html.Div(m["content"][:52] + ("…" if len(m["content"]) > 52 else ""), className="chat-thread-q"),
                html.Div(f"Q{i + 1}", className="chat-thread-ts"),
            ],
        ))

    label = f"{count} msg{'s' if count != 1 else ''}"
    return threads, label


# ── Clientside: loader animation ─────────────────────────────

app.clientside_callback(
    """
    function(n_clicks) {
        if (!n_clicks) return {"display":"none"};
        if (window._loaderIv) { clearInterval(window._loaderIv); window._loaderIv = null; }
        var loader = document.getElementById('loader');
        var bar    = document.getElementById('loader-bar');
        var stepsNL = document.querySelectorAll('#loader-steps .step');
        var steps = [];
        for (var k = 0; k < stepsNL.length; k++) { steps.push(stepsNL[k]); }
        if (bar) { bar.style.transition = 'none'; bar.style.width = '0%'; }
        for (var i = 0; i < steps.length; i++) {
            steps[i].className = 'step';
            var ic = steps[i].querySelector('.step-icon');
            if (ic) ic.textContent = String.fromCharCode(183);
        }
        if (steps.length > 0) {
            steps[0].className = 'step active';
            var ic0 = steps[0].querySelector('.step-icon');
            if (ic0) ic0.textContent = String.fromCharCode(8250);
        }
        if (loader) loader.style.display = 'flex';
        setTimeout(function() { if (bar) bar.style.transition = 'width 0.4s ease'; }, 60);
        var pct = 0, stepIdx = 0, numSteps = steps.length;
        window._loaderIv = setInterval(function() {
            pct = Math.min(pct + Math.random() * 3.5 + 0.8, 92);
            if (bar) bar.style.width = pct + '%';
            if (numSteps === 0) return;
            var target = Math.min(Math.floor(pct / 20), numSteps - 1);
            if (target > stepIdx) {
                for (var j = stepIdx; j < target; j++) {
                    if (steps[j]) {
                        steps[j].className = 'step done';
                        var icj = steps[j].querySelector('.step-icon');
                        if (icj) icj.textContent = String.fromCharCode(10003);
                    }
                }
                stepIdx = target;
                if (steps[stepIdx]) {
                    steps[stepIdx].className = 'step active';
                    var ica = steps[stepIdx].querySelector('.step-icon');
                    if (ica) ica.textContent = String.fromCharCode(8250);
                }
            }
        }, 500);
        return {"display":"flex"};
    }
    """,
    Output("loader", "style", allow_duplicate=True),
    Input("btn-run", "n_clicks"),
    prevent_initial_call=True,
)


# ── Clientside: theme toggle ──────────────────────────────────

app.clientside_callback(
    """
    function(n_clicks) {
        if (!n_clicks) return [window.dash_clientside.no_update, window.dash_clientside.no_update];
        var body = document.body;
        var isLight = body.classList.contains('light-theme');
        if (isLight) {
            body.classList.remove('light-theme');
            return ['dark', '☀ Light'];
        } else {
            body.classList.add('light-theme');
            return ['light', '☾ Dark'];
        }
    }
    """,
    [Output("store-theme", "data"), Output("btn-theme", "children")],
    Input("btn-theme", "n_clicks"),
    prevent_initial_call=True,
)


# ── Clientside: copy button ───────────────────────────────────

app.clientside_callback(
    """
    function(n_clicks_list) {
        var ctx = window.dash_clientside.callback_context;
        if (!ctx || !ctx.triggered || !ctx.triggered.length) return window.dash_clientside.no_update;
        var t = ctx.triggered[0];
        if (!t.value) return window.dash_clientside.no_update;
        var idx = JSON.parse(t.prop_id.split(".")[0]).index;
        var btns = document.querySelectorAll(".msg-action-btn");
        if (btns[idx]) {
            var content = btns[idx].getAttribute("data-content");
            navigator.clipboard.writeText(content).then(function() {
                btns[idx].textContent = "Copied ✓";
                btns[idx].classList.add("copied");
                setTimeout(function() {
                    btns[idx].textContent = "Copy";
                    btns[idx].classList.remove("copied");
                }, 1500);
            });
        }
        return window.dash_clientside.no_update;
    }
    """,
    Output("store-chat", "data", allow_duplicate=True),
    Input({"type": "copy-btn", "index": dash.ALL}, "n_clicks"),
    prevent_initial_call=True,
)