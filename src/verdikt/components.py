"""
components.py
─────────────
All reusable Dash UI builder functions.
Pure UI — no LLM or RAG calls here.
Depends only on config (for MODEL constant) and standard libs.
"""

import os
import re

import dash
from dash import dcc, html

from .config import MODEL

# ── Agent metadata (shared across components & layout) ───────

AGENTS: dict[str, dict] = {
    "financial":  {"icon": "₿", "label": "Financial Analyst", "role": "Revenue · EBITDA · Cash Flow",      "color": "#4f7cff", "rgb": "79,124,255"},
    "market":     {"icon": "◈", "label": "Market Strategist",  "role": "TAM · Moat · Competitive Pos.",    "color": "#4caf7d", "rgb": "76,175,125"},
    "risk":       {"icon": "⊘", "label": "Risk Officer",       "role": "Regulatory · Legal · Exposure",    "color": "#e05555", "rgb": "224,85,85"},
    "operations": {"icon": "⊞", "label": "Ops Expert",         "role": "Team · Tech · Scalability",        "color": "#f5b143", "rgb": "245,177,67"},
    "devils":     {"icon": "⊗", "label": "Devil's Advocate",   "role": "Counter-thesis · Kill shots",      "color": "#b57bff", "rgb": "181,123,255"},
    "senior":     {"icon": "◆", "label": "Senior Partner",     "role": "Synthesis · Final Verdict",        "color": "#d4924e", "rgb": "212,146,78"},
}

QUICK_PROMPTS: list[str] = [
    "Key financial red flags?",
    "Main growth drivers?",
    "Biggest deal risks?",
    "Management quality?",
    "Valuation summary?",
]

# ── Agent status row ──────────────────────────────────────────

def agent_row(key: str, meta: dict, status: str = "idle") -> html.Div:
    labels = {"idle": "Standby", "running": "Analyzing…", "done": "Complete", "error": "Error"}
    subs   = {"idle": "—",       "running": "In progress", "done": "Analysis ready", "error": "Failed"}
    return html.Div(
        className=f"ag-row {status}",
        style={"--agent-color": meta["color"], "--agent-rgb": meta["rgb"]},
        children=[
            html.Div(meta["icon"], className="ag-icon"),
            html.Div(className="ag-info", children=[
                html.Div(meta["label"], className="ag-name"),
                html.Div(subs[status],  className="ag-sub"),
            ]),
            html.Span(labels[status], className="ag-status"),
        ],
    )


# ── Dial helpers ──────────────────────────────────────────────

def _dial_color(val: int) -> str:
    if val >= 7: return "#4caf7d"
    if val >= 4: return "#f5b143"
    return "#e05555"


def _make_dial_cell(val: int, label: str, desc: str, color: str, last: bool = False, inverted: bool = False) -> html.Div:
    """Single scorecard dial: ring (left) + label/desc (right)."""
    pct = val * 10
    if inverted:
        ctx_txt, ctx_clr = ("low risk", "#4caf7d") if val >= 7 else ("moderate risk", "#f5b143") if val >= 4 else ("high risk", "#e05555")
    else:
        ctx_txt, ctx_clr = ("strong",   "#4caf7d") if val >= 7 else ("moderate",      "#f5b143") if val >= 4 else ("weak",      "#e05555")

    return html.Div(style={
        "display": "flex", "flexDirection": "row", "alignItems": "center",
        "justifyContent": "center", "gap": "12px", "padding": "14px 0",
        "borderRight": "none" if last else "1px solid #0e1220",
        "flex": "1", "minWidth": "0",
    }, children=[
        # Ring
        html.Div(style={
            "width": "52px", "height": "52px", "borderRadius": "50%", "flexShrink": "0",
            "background": f"conic-gradient({color} 0% {pct}%, #1a1f2e {pct}% 100%)",
            "display": "flex", "alignItems": "center", "justifyContent": "center",
        }, children=[
            html.Div(style={
                "width": "38px", "height": "38px", "borderRadius": "50%",
                "background": "var(--bg-card)",
                "display": "flex", "flexDirection": "column",
                "alignItems": "center", "justifyContent": "center",
            }, children=[
                html.Span(str(val), style={
                    "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "14px",
                    "fontWeight": "600", "color": color, "lineHeight": "1",
                }),
                html.Span("/10", style={
                    "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "8px",
                    "color": "var(--text-dim)", "lineHeight": "1", "marginTop": "2px",
                }),
            ]),
        ]),
        # Label + desc + context tag
        html.Div(style={
            "display": "flex", "flexDirection": "column", "gap": "4px", "flexShrink": "0",
        }, children=[
            html.Div(label, style={
                "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "11px",
                "fontWeight": "500", "color": "var(--text-body)", "whiteSpace": "nowrap",
                "letterSpacing": ".02em",
            }),
            html.Div(desc, style={
                "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px",
                "color": "var(--text-muted)", "whiteSpace": "nowrap", "letterSpacing": ".03em",
            }),
            html.Div(ctx_txt, style={
                "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px",
                "fontWeight": "600", "color": ctx_clr, "whiteSpace": "nowrap",
                "letterSpacing": ".05em", "textTransform": "uppercase", "marginTop": "2px",
            }),
        ]),
    ])


# ── Verdict strip ─────────────────────────────────────────────

def verdict_strip(
    company:    str,
    verdict:    str,
    score:      str | int,
    elapsed:    float,
    doc_stats:  dict | None = None,
    dim_scores: dict | None = None,
    findings:   dict | None = None,
) -> html.Div:

    clr_map = {"GO": "#4caf7d", "NO-GO": "#e05555", "CONDITIONAL GO": "#f5b143"}
    bg_map  = {"GO": "rgba(76,175,125,.1)",  "NO-GO": "rgba(224,85,85,.1)",  "CONDITIONAL GO": "rgba(245,177,67,.1)"}
    bd_map  = {"GO": "rgba(76,175,125,.25)", "NO-GO": "rgba(224,85,85,.25)", "CONDITIONAL GO": "rgba(245,177,67,.25)"}

    clr    = clr_map.get(verdict, "#f5b143")
    sc_int = int(score) if str(score).isdigit() else 5
    ds     = doc_stats  or {}
    dsc    = dim_scores or {}

    # Red-flag heuristic
    _rf_keywords = [
        "critical risk", "material litigation", "regulatory violation", "fraud", "key person risk",
        "unverifiable", "insufficient documentation", "missing", "no evidence", "fatal flaw",
        "deal killer", "no-go", "data gap", "cannot assess", "absent",
    ]
    all_text      = " ".join((findings or {}).values()).lower()
    red_flag_count = min(sum(1 for kw in _rf_keywords if kw in all_text), 15)

    # File type summary
    type_parts = []
    if ds.get("pdf"):  type_parts.append(f"{ds['pdf']} PDF")
    if ds.get("docx"): type_parts.append(f"{ds['docx']} DOCX")
    if ds.get("xlsx"): type_parts.append(f"{ds['xlsx']} XLSX")
    types_str = " · ".join(type_parts) if type_parts else "No docs"

    # File chips
    file_chips = []
    for fn in (ds.get("files") or [])[:4]:
        ext = os.path.splitext(fn)[-1].lower().lstrip(".")
        ec  = {"pdf": "#e05555", "docx": "#4f7cff", "xlsx": "#4caf7d"}.get(ext, "#2a3040")
        file_chips.append(html.Span(
            fn[:22] + ("…" if len(fn) > 22 else ""),
            style={
                "padding": "2px 7px", "background": "rgba(42,48,64,.08)",
                "border": f"1px solid {ec}33", "borderRadius": "3px",
                "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px",
                "color": ec, "whiteSpace": "nowrap",
            },
        ))
    if ds.get("total", 0) > 4:
        file_chips.append(html.Span(
            f"+{ds['total'] - 4} more",
            style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "var(--text-dim)"},
        ))

    def ring(val, color, size=52, inner=38):
        pct = val * 10
        return html.Div(style={
            "width": f"{size}px", "height": f"{size}px", "borderRadius": "50%", "flexShrink": "0",
            "background": f"conic-gradient({color} 0% {pct}%, #1a1f2e {pct}% 100%)",
            "display": "flex", "alignItems": "center", "justifyContent": "center",
        }, children=[
            html.Div(style={
                "width": f"{inner}px", "height": f"{inner}px", "borderRadius": "50%",
                "background": "var(--bg-card)",
                "display": "flex", "flexDirection": "column",
                "alignItems": "center", "justifyContent": "center",
            }, children=[
                html.Span(str(val), style={
                    "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "14px",
                    "fontWeight": "600", "color": color, "lineHeight": "1",
                }),
                html.Span("/10", style={
                    "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "8px",
                    "color": "var(--text-dim)", "lineHeight": "1", "marginTop": "2px",
                }),
            ]),
        ])

    def stat(val, lbl):
        return html.Div(style={
            "display": "flex", "alignItems": "baseline", "gap": "5px", "flexShrink": "0",
        }, children=[
            html.Span(str(val), style={
                "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "13px",
                "fontWeight": "600", "color": "var(--text-body)",
            }),
            html.Span(lbl, style={
                "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px",
                "color": "var(--text-dim)", "textTransform": "uppercase", "letterSpacing": ".1em",
            }),
        ])

    def vsep(h=18):
        return html.Div(style={
            "width": "1px", "height": f"{h}px", "background": "var(--border)",
            "flexShrink": "0", "alignSelf": "center", "margin": "0 14px",
        })

    return html.Div(style={
        "background": "var(--bg-card)", "border": "1px solid var(--border)",
        "borderRadius": "8px", "overflow": "hidden", "marginBottom": "12px", "width": "100%",
    }, children=[

        # ── Row 1: identity bar ─────────────────────────────────
        html.Div(style={
            "display": "flex", "flexDirection": "row", "alignItems": "center",
            "padding": "16px 22px", "borderBottom": "1px solid var(--border)",
            "gap": "0", "flexWrap": "nowrap",
        }, children=[
            # Verdict pill
            html.Div(style={"display": "flex", "flexDirection": "column", "alignItems": "center", "gap": "5px", "flexShrink": "0"}, children=[
                html.Div(verdict, style={
                    "padding": "5px 14px", "borderRadius": "4px",
                    "background": bg_map.get(verdict, bg_map["CONDITIONAL GO"]),
                    "border": f"1px solid {bd_map.get(verdict, bd_map['CONDITIONAL GO'])}",
                    "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "10px",
                    "fontWeight": "600", "letterSpacing": ".14em",
                    "textTransform": "uppercase", "color": clr,
                }),
                html.Div("Recommendation", style={
                    "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px",
                    "color": "var(--text-dim)", "textTransform": "uppercase", "letterSpacing": ".1em",
                }),
            ]),
            html.Div(style={"width": "1px", "height": "36px", "background": "var(--border)", "flexShrink": "0", "margin": "0 20px"}),
            # Confidence gauge
            html.Div(style={"display": "flex", "flexDirection": "row", "alignItems": "center", "gap": "12px", "flexShrink": "0"}, children=[
                ring(sc_int, clr),
                html.Div(style={"display": "flex", "flexDirection": "column", "gap": "4px", "flexShrink": "0"}, children=[
                    html.Div("Confidence", style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "var(--text-dim)", "textTransform": "uppercase", "letterSpacing": ".1em"}),
                    html.Div("Overall score", style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "11px", "color": "var(--text-body)", "fontWeight": "500"}),
                ]),
            ]),
            html.Div(style={"flex": "1"}),
            # Company + model
            html.Div(style={"display": "flex", "flexDirection": "column", "gap": "3px", "flexShrink": "0"}, children=[
                html.Div(company, style={"fontSize": "15px", "fontWeight": "600", "color": "var(--text-primary)", "letterSpacing": "-.01em"}),
                html.Div(f"Groq LPU · {MODEL}", style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "10px", "color": "var(--text-dim)"}),
            ]),
            html.Div(style={"width": "1px", "height": "36px", "background": "var(--border)", "flexShrink": "0", "margin": "0 20px"}),
            # Timing
            html.Div(style={"display": "flex", "flexDirection": "column", "alignItems": "flex-end", "gap": "2px", "flexShrink": "0"}, children=[
                html.Div(f"{elapsed}s", style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "22px", "fontWeight": "500", "color": "var(--text-muted)", "lineHeight": "1"}),
                html.Div("Analysis Time", style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "var(--text-dimmer)", "textTransform": "uppercase", "letterSpacing": ".1em"}),
            ]),
        ]),

        # ── Row 1b: x-factors bar ───────────────────────────────
        html.Div(style={
            "display": "flex", "flexDirection": "row", "alignItems": "center",
            "padding": "8px 22px", "gap": "16px",
            "borderBottom": "1px solid var(--border)", "background": "var(--bg-surface)",
            "flexWrap": "wrap",
        }, children=[
            html.Div(style={
                "display": "flex", "alignItems": "center", "gap": "8px", "padding": "5px 12px",
                "background": "rgba(224,85,85,.07)" if red_flag_count > 3 else "rgba(42,48,64,.1)",
                "border": "1px solid rgba(224,85,85,.2)" if red_flag_count > 3 else "1px solid #0e1220",
                "borderRadius": "5px",
            }, children=[
                html.Span("⚑", style={"fontSize": "11px", "color": "#e05555" if red_flag_count > 3 else "#3a4050"}),
                html.Span(f"{red_flag_count} Red Flags Detected", style={
                    "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "10px", "fontWeight": "600",
                    "color": "#e05555" if red_flag_count > 3 else "#3a4050", "letterSpacing": ".04em",
                }),
            ]),
            html.Div(style={
                "display": "flex", "alignItems": "center", "gap": "8px", "padding": "5px 12px",
                "background": "rgba(79,124,255,.06)" if ds.get("total", 0) > 0 else "rgba(245,177,67,.06)",
                "border": "1px solid rgba(79,124,255,.15)" if ds.get("total", 0) > 0 else "1px solid rgba(245,177,67,.2)",
                "borderRadius": "5px",
            }, children=[
                html.Span("◉", style={"fontSize": "10px", "color": "#4f7cff" if ds.get("total", 0) > 0 else "#f5b143"}),
                html.Span(
                    f"Doc Coverage: {min(100, ds.get('total', 0) * 25)}%"
                    if ds.get("total", 0) > 0 else "No Docs — Analysis Based on General Knowledge",
                    style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "10px", "fontWeight": "600",
                           "color": "#4f7cff" if ds.get("total", 0) > 0 else "#f5b143", "letterSpacing": ".04em"},
                ),
            ]),
            html.Div(style={
                "display": "flex", "alignItems": "center", "gap": "8px", "padding": "5px 12px",
                "background": "rgba(181,123,255,.06)", "border": "1px solid rgba(181,123,255,.15)", "borderRadius": "5px",
            }, children=[
                html.Span("◈", style={"fontSize": "10px", "color": "#b57bff"}),
                html.Span(
                    "High Complexity" if red_flag_count > 6 else "Medium Complexity" if red_flag_count > 3 else "Low Complexity",
                    style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "10px",
                           "fontWeight": "600", "color": "#b57bff", "letterSpacing": ".04em"},
                ),
            ]),
            html.Div(style={"flex": "1"}),
            html.Div(style={"display": "flex", "alignItems": "center", "gap": "6px"}, children=[
                html.Span("5/5 Agents", style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "#4caf7d", "letterSpacing": ".06em"}),
                html.Span("consensus complete", style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "var(--text-dim)", "letterSpacing": ".04em"}),
                html.Div(style={"display": "flex", "gap": "3px"}, children=[
                    html.Div(style={"width": "5px", "height": "5px", "borderRadius": "50%", "background": "#4caf7d"}) for _ in range(5)
                ]),
            ]),
        ]),

        # ── Row 2: dials + stats ────────────────────────────────
        html.Div(style={
            "display": "flex", "flexDirection": "row", "alignItems": "stretch",
            "background": "var(--bg-surface2)", "borderTop": "1px solid var(--border)",
            "width": "100%", "overflow": "hidden",
        }, children=[
            html.Div(style={
                "display": "flex", "flexDirection": "row", "alignItems": "center",
                "flex": "0 0 56%", "borderRight": "1px solid var(--border)",
            }, children=[
                _make_dial_cell(dsc.get("financial",  5), "Financial",  "Revenue · margins", _dial_color(dsc.get("financial",  5))),
                _make_dial_cell(dsc.get("risk",       5), "Risk",       "Legal · gaps",      _dial_color(dsc.get("risk",       5)), inverted=True),
                _make_dial_cell(dsc.get("operations", 5), "Operations", "Team · execution",  _dial_color(dsc.get("operations", 5))),
                _make_dial_cell(dsc.get("devils",     5), "Conviction", "Counter-thesis",    _dial_color(dsc.get("devils",     5)), last=True),
            ]),
            html.Div(style={
                "display": "flex", "flexDirection": "column", "justifyContent": "center",
                "flex": "0 0 44%", "padding": "12px 20px", "gap": "8px",
            }, children=[
                html.Div(style={"display": "flex", "flexDirection": "row", "alignItems": "center", "gap": "0", "flexWrap": "nowrap"}, children=[
                    stat(ds.get("total", 0), "Docs"),
                    vsep(), stat(ds.get("chunks", 0), "Chunks"),
                    vsep(), stat(5, "Agents"),
                    vsep(), stat(types_str, "Types"),
                ]),
                *([html.Div(style={"display": "flex", "flexWrap": "wrap", "gap": "5px", "alignItems": "center"}, children=[
                    html.Span("Files:", style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "var(--text-dim)", "textTransform": "uppercase", "letterSpacing": ".1em", "marginRight": "4px"}),
                    *file_chips,
                ])] if file_chips else []),
            ]),
        ]),
    ])


# ── Chat UI ───────────────────────────────────────────────────

def chat_messages_ui(history: list[dict] | None, thinking: bool = False) -> html.Div:
    if not history and not thinking:
        return html.Div(className="chat-empty", children=[
            html.Div("VK", className="chat-empty-icon"),
            html.P("No conversation yet", className="chat-empty-title"),
            html.P(
                "Run a due diligence first, then ask questions about any aspect of the company or documents.",
                className="chat-empty-sub",
            ),
        ])

    items = []
    for i, m in enumerate(history or []):
        ts = f"{(i % 12) + 1}:{str(i * 7 % 60).zfill(2)} {'AM' if i < 12 else 'PM'}"
        if m["role"] == "user":
            items.append(html.Div(className="msg-group msg-group-user", children=[
                html.Div(className="msg-meta msg-meta-user", children=[
                    html.Span(ts, className="msg-time"),
                    html.Span("You", className="msg-sender"),
                    html.Div("U", className="msg-avatar av-user"),
                ]),
                html.Div(m["content"], className="bubble-user"),
            ]))
        else:
            items.append(html.Div(className="msg-group msg-group-ai", children=[
                html.Div(className="msg-meta", children=[
                    html.Div("VK", className="msg-avatar av-ai"),
                    html.Span("Verdikt AI", className="msg-sender"),
                    html.Span(ts, className="msg-time"),
                ]),
                dcc.Markdown(m["content"], className="bubble-ai chat-md"),
                html.Div(className="msg-actions", children=[
                    html.Button("Copy", id={"type": "copy-btn", "index": i}, n_clicks=0,
                                className="msg-action-btn", **{"data-content": m["content"]}),
                ]),
            ]))

    if thinking:
        items.append(html.Div(className="msg-group msg-group-ai", children=[
            html.Div(className="msg-meta", children=[
                html.Div("VK", className="msg-avatar av-ai"),
                html.Span("Verdikt AI", className="msg-sender"),
            ]),
            html.Div(className="bubble-thinking", children=[
                html.Span("Analyzing context", className="think-text"),
                html.Div(className="think-dots", children=[
                    html.Span(className="td"), html.Span(className="td"), html.Span(className="td"),
                ]),
            ]),
        ]))

    return html.Div(
        className="chat-list",
        style={"display": "flex", "flexDirection": "column", "gap": "0"},
        children=items,
    )


def chat_pane_content(history: list[dict] | None = None, thinking: bool = False) -> html.Div:
    return html.Div(className="chat-layout", children=[
        html.Div(className="chat-sidebar", children=[
            html.Div(className="chat-sidebar-header", children=[
                html.Span("Conversation"),
                html.Span("0 msgs", id="chat-sidebar-count",
                          style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "var(--text-dim)"}),
            ]),
            html.Div(id="chat-sidebar-threads", children=[
                html.Div("Conversation history will appear here.",
                         style={"fontSize": "10px", "color": "var(--text-dimmer)",
                                "fontFamily": "'IBM Plex Mono',monospace",
                                "textAlign": "center", "padding": "20px 0"}),
            ]),
        ]),
        html.Div(className="chat-main", children=[
            html.Div(className="chat-header", children=[
                html.Span("Document Q&A", className="chat-header-title"),
                html.Span("Context-Aware", className="chat-header-badge"),
            ]),
            html.Div(id="chat-messages", className="chat-messages",
                     children=chat_messages_ui(history, thinking)),
            html.Div(className="quick-prompts", children=[
                html.Button(p, className="qp-chip", id={"type": "qp-chip", "index": i}, n_clicks=0)
                for i, p in enumerate(QUICK_PROMPTS)
            ]),
            html.Div(className="chat-input-area", children=[
                html.Div(className="chat-input-wrap", children=[
                    dcc.Input(id="chat-input", type="text",
                              placeholder="Ask about financials, risks, market position…",
                              n_submit=0, className="chat-input", style={"width": "100%"}),
                ]),
                html.Button("Send →", id="btn-chat-send", n_clicks=0, className="chat-send-btn"),
            ]),
        ]),
    ])


# ── Council pane ──────────────────────────────────────────────

def council_pane_content(findings: dict | None = None, active_agent: str | None = None) -> html.Div:
    if not findings:
        return html.Div(className="council-layout", children=[
            html.Div(className="card", style={"textAlign": "center", "padding": "50px"}, children=[
                html.Div("◆", style={"fontSize": "20px", "color": "var(--text-dimmer)", "marginBottom": "10px"}),
                html.P("Run due diligence to view council breakdown.",
                       style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "11px", "color": "var(--text-dim)"}),
            ]),
        ])

    active = active_agent or "financial"
    AGENT_DESCS = {
        "financial":  "Revenue · margins · debt",
        "market":     "TAM · moat · competition",
        "risk":       "Regulatory · legal · gaps",
        "operations": "Team · tech · scalability",
        "devils":     "Counter-thesis · kill shots",
    }

    tabs = []
    for k in ["financial", "market", "risk", "operations", "devils"]:
        m   = AGENTS[k]
        cls = "agent-tab active" if k == active else "agent-tab"
        tabs.append(html.Div(
            className=cls,
            id={"type": "council-tab", "index": k},
            n_clicks=0,
            style={"--tab-color": m["color"], "--tab-rgb": m["rgb"]},
            children=[
                html.Div(m["icon"], className="agent-tab-icon"),
                html.Div(className="agent-tab-info", children=[
                    html.Div(m["label"], className="agent-tab-name"),
                    html.Div(AGENT_DESCS[k], className="agent-tab-desc"),
                    html.Div(className="agent-tab-badge"),
                ]),
            ],
        ))

    am = AGENTS[active]
    f  = findings.get(active, "No data.")

    def strip_md(text):
        t = re.sub(r"\*\*(.+?)\*\*", r"\1", text.strip().lstrip("•-*").strip())
        t = re.sub(r"\*(.+?)\*",     r"\1", t)
        t = re.sub(r"`(.+?)`",        r"\1", t)
        t = re.sub(r"^#+\s*",         "",    t)
        return re.sub(r":\s*$",        "",    t).strip()

    raw_bullets = [
        strip_md(line.strip())
        for line in f.split("\n")
        if line.strip().startswith(("- ", "* ", "• ")) and not line.startswith((" ", "\t")) and len(line.strip()) > 4
    ]
    raw_bullets = [b for b in raw_bullets if len(b) > 8]

    pos_kw  = ["strong", "growth", "positive", "solid", "healthy", "advantage", "moat", "leader", "efficient", "increase", "improv"]
    neg_kw  = ["risk", "concern", "weak", "decline", "debt", "negative", "loss", "challenge", "threat", "litigation", "fail",
                "unverif", "insufficient", "missing", "absent", "no evidence", "gap", "critical"]
    warn_kw = ["moderate", "mixed", "uncertain", "potential", "watch", "monitor", "limited", "partial"]

    def chip_class(text):
        t = text.lower()
        if any(k in t for k in neg_kw):  return "chip-red"
        if any(k in t for k in pos_kw):  return "chip-green"
        if any(k in t for k in warn_kw): return "chip-yellow"
        return "chip-blue"

    chips = [
        html.Span(b[:60] + ("…" if len(b) > 60 else ""), className=f"insight-chip {chip_class(b)}")
        for b in raw_bullets[:6]
    ]

    return html.Div(className="council-layout", children=[
        html.Div(className="agent-tabs", children=tabs),
        html.Div(
            className="agent-panel",
            style={"--panel-color": am["color"], "--panel-rgb": am["rgb"]},
            children=[
                html.Div(className="agent-panel-header", children=[
                    html.Div(className="aph-left", children=[
                        html.Div(am["icon"], className="aph-icon"),
                        html.Div(children=[
                            html.Div(am["label"], className="aph-name"),
                            html.Div(am["role"],  className="aph-role"),
                        ]),
                    ]),
                    html.Div(className="aph-right", children=[
                        html.Div("Analysis Complete", className="aph-status status-complete"),
                    ]),
                ]),
                html.Div(className="agent-panel-body", children=[
                    html.Div(className="panel-stats", children=[
                        html.Div(className="stat-card", children=[html.Div(f"{len(raw_bullets)}", className="stat-val", style={"color": am["color"]}), html.Div("Findings", className="stat-lbl")]),
                        html.Div(className="stat-card", children=[html.Div(f"{len([b for b in raw_bullets if chip_class(b) == 'chip-red'])}", className="stat-val", style={"color": "#e05555"}), html.Div("Red Flags", className="stat-lbl")]),
                        html.Div(className="stat-card", children=[html.Div(f"{len([b for b in raw_bullets if chip_class(b) == 'chip-green'])}", className="stat-val", style={"color": "#4caf7d"}), html.Div("Positives", className="stat-lbl")]),
                    ]),
                    html.Div(className="panel-insights", children=[
                        html.Div("Key Insights", className="insights-label"),
                        html.Div(chips if chips else [
                            html.Span("No structured findings.",
                                      style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "10px", "color": "var(--text-dim)"}),
                        ]),
                    ]),
                ]),
                html.Div(className="panel-findings", children=[
                    html.Div("Full Analysis", style={
                        "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "var(--text-dim)",
                        "textTransform": "uppercase", "letterSpacing": ".12em", "marginBottom": "12px",
                    }),
                    dcc.Markdown(f, className="report-md", style={"fontSize": "11px"}),
                ]),
            ],
        ),
    ])


# ── News pane ─────────────────────────────────────────────────

def news_pane_content(articles: list[dict] | None = None, company: str | None = None) -> html.Div:
    if not articles:
        return html.Div(style={"padding": "40px", "textAlign": "center"}, children=[
            html.Div("◈", style={"fontSize": "24px", "color": "var(--text-dim)", "marginBottom": "12px"}),
            html.Div("No news loaded yet.", style={
                "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "11px",
                "color": "var(--text-dim)", "textTransform": "uppercase", "letterSpacing": ".1em",
            }),
            html.Div("Run a due diligence first. News requires a company name.",
                     style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "10px",
                            "color": "var(--text-dimmer)", "marginTop": "6px"}),
        ])

    def sentiment_badge(snippet):
        pos_kw = ["growth", "revenue", "profit", "strong", "surge", "record", "raises", "acquires", "partnership", "launch"]
        neg_kw = ["loss", "decline", "lawsuit", "fraud", "layoff", "miss", "investigation", "fine", "risk", "debt"]
        t   = snippet.lower()
        pos = sum(1 for k in pos_kw if k in t)
        neg = sum(1 for k in neg_kw if k in t)
        if pos > neg: return "POSITIVE", "#4caf7d", "rgba(76,175,125,.08)",  "rgba(76,175,125,.2)"
        if neg > pos: return "NEGATIVE", "#e05555", "rgba(224,85,85,.08)",   "rgba(224,85,85,.2)"
        return              "NEUTRAL",  "#6a7a8a", "rgba(100,120,140,.08)", "rgba(100,120,140,.2)"

    cards = []
    for a in articles:
        label, lclr, lbg, lbd = sentiment_badge(a.get("snippet", ""))
        cards.append(html.A(href=a.get("url", "#"), target="_blank", style={"textDecoration": "none"}, children=[
            html.Div(style={
                "background": "var(--bg-card)", "border": "1px solid var(--border)",
                "borderRadius": "8px", "padding": "14px 16px", "marginBottom": "8px", "cursor": "pointer",
            }, children=[
                html.Div(style={"display": "flex", "alignItems": "center", "gap": "8px", "marginBottom": "8px"}, children=[
                    html.Span(label, style={"padding": "2px 8px", "borderRadius": "3px", "background": lbg, "border": f"1px solid {lbd}", "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "8px", "fontWeight": "600", "color": lclr, "letterSpacing": ".1em"}),
                    html.Span(a.get("source", ""), style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "var(--text-dim)", "letterSpacing": ".04em"}),
                    html.Div(style={"flex": "1"}),
                    html.Span(a.get("date", ""), style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "var(--text-dimmer)"}),
                ]),
                html.Div(a.get("title", ""), style={"fontFamily": "'IBM Plex Sans',sans-serif", "fontSize": "13px", "fontWeight": "600", "color": "var(--text-primary)", "marginBottom": "6px", "lineHeight": "1.4"}),
                html.Div(
                    (a.get("snippet", "")[:240] + "…") if len(a.get("snippet", "")) > 240 else a.get("snippet", ""),
                    style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "10px", "color": "var(--text-muted)", "lineHeight": "1.7"},
                ),
                html.Div(style={"display": "flex", "alignItems": "center", "justifyContent": "space-between", "marginTop": "8px"}, children=[
                    html.Span(f"Relevance: {a.get('score', '')}", style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "var(--text-dimmer)"}),
                    html.Span("↗ Read article", style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "var(--accent)", "letterSpacing": ".04em"}),
                ]),
            ]),
        ]))

    return html.Div(children=[
        html.Div(style={"display": "flex", "alignItems": "center", "justifyContent": "space-between", "marginBottom": "14px"}, children=[
            html.Div(children=[
                html.Div(f"Market Intelligence — {company}", style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "11px", "fontWeight": "600", "color": "var(--text-primary)", "letterSpacing": ".02em"}),
                html.Div(f"{len(articles)} articles · Powered by Tavily Search", style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "var(--text-dim)", "marginTop": "3px", "letterSpacing": ".04em"}),
            ]),
            html.Div(style={"padding": "4px 10px", "background": "rgba(79,124,255,.08)", "border": "1px solid rgba(79,124,255,.15)", "borderRadius": "4px", "fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "var(--accent)"}, children="Live · Real-time"),
        ]),
        html.Div(children=cards),
    ])


# ── File manifest ─────────────────────────────────────────────

def file_manifest_ui(filenames: list[str], sizes: dict | None = None) -> html.Div:
    type_icons = {"pdf": "PDF", "docx": "DOC", "doc": "DOC", "xlsx": "XLS", "xls": "XLS"}
    type_descs = {"pdf": "PDF Document", "docx": "Word Document", "doc": "Word Document",
                  "xlsx": "Excel Spreadsheet", "xls": "Excel Spreadsheet"}

    rows = []
    for fn in filenames:
        ext  = os.path.splitext(fn)[-1].lower().lstrip(".")
        lbl  = type_icons.get(ext, ext.upper())
        desc = type_descs.get(ext, "Document")
        sz   = (sizes or {}).get(fn, "")
        ec   = {"pdf": "#e05555", "docx": "#4f7cff", "doc": "#4f7cff",
                "xlsx": "#4caf7d", "xls": "#4caf7d"}.get(ext, "#2a3040")
        rows.append(html.Div(
            className="fm-row",
            style={"borderLeft": f"2px solid {ec}"},
            children=[
                html.Div(className=f"fm-ext fm-ext-{ext}", children=[
                    html.Span(lbl, style={"fontSize": "8px", "fontWeight": "700", "letterSpacing": ".06em"}),
                ]),
                html.Div(className="fm-info", children=[
                    html.Div(fn, className="fm-name"),
                    html.Div(desc, className="fm-meta"),
                ]),
                html.Div(sz, className="fm-size"),
                html.Div(className="fm-status", children=[html.Div(className="fm-dot-ok"), "Ready"]),
            ],
        ))

    ext_counts: dict[str, int] = {}
    for fn in filenames:
        e = os.path.splitext(fn)[-1].lower().lstrip(".")
        ext_counts[e] = ext_counts.get(e, 0) + 1
    type_summary = "  ·  ".join(f"{cnt} {type_icons.get(e, e.upper())}" for e, cnt in ext_counts.items())

    return html.Div(className="file-manifest", children=[
        html.Div(className="fm-header", children=[
            html.Div(style={"display": "flex", "flexDirection": "column", "gap": "2px"}, children=[
                html.Span("Uploaded Documents", className="fm-title"),
                html.Span(type_summary, style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "9px", "color": "#3a5070", "letterSpacing": ".04em"}),
            ]),
            html.Div(style={"display": "flex", "alignItems": "center", "gap": "8px"}, children=[
                html.Span(f"{len(filenames)} file{'s' if len(filenames) != 1 else ''}", className="fm-count"),
            ]),
        ]),
        html.Div(className="fm-list", children=rows),
    ])


# ── DD static content (left + right panels) ──────────────────

def dd_static_content() -> html.Div:
    return html.Div(id="dd-content", children=[
        html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 340px", "gap": "12px", "marginBottom": "12px"}, children=[
            html.Div(className="card", children=[
                html.Div(style={"marginBottom": "14px"}, children=[
                    html.Label("Target Company", className="lbl"),
                    dcc.Input(id="input-company", type="text",
                              placeholder="Company name or ticker (optional)…",
                              className="inp", style={"width": "100%"}),
                ]),
                html.Div(style={"display": "flex", "alignItems": "center", "justifyContent": "space-between", "marginBottom": "6px"}, children=[
                    html.Label("Supporting Documents", className="lbl", style={"margin": "0"}),
                    html.Button("↺  Re-upload", id="btn-reupload", n_clicks=0,
                                className="fm-reupload", style={"display": "none"}),
                ]),
                html.Div(id="upload-zone-wrap", children=[
                    dcc.Upload(id="upload-docs", multiple=True, className="upload-zone",
                        children=html.Div([
                            html.Div("↑", className="upload-icon"),
                            html.P("Drop files or click to browse",
                                   style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "11px", "color": "var(--text-dim)", "margin": "0"}),
                            html.P("PDF · DOCX · XLSX",
                                   style={"fontFamily": "'IBM Plex Mono',monospace", "fontSize": "10px", "color": "var(--text-dimmer)", "marginTop": "3px"}),
                        ])),
                ]),
                html.Div(id="file-manifest-wrap", style={"display": "none"}),
            ]),
            html.Div(className="card", children=[
                html.Label("Council Status", className="lbl"),
                html.Div(id="agent-status-grid",
                         children=[agent_row(k, m, "idle") for k, m in AGENTS.items()]),
            ]),
        ]),
        html.Button("▶  Run Due Diligence", id="btn-run", n_clicks=0, className="run-btn"),
        html.Div(id="verdict-strip"),
        html.Div(id="report-output"),
    ])
