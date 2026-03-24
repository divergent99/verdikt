"""
agents.py
─────────
All LLM-facing logic: system prompts, individual agents, the senior
synthesis agent, the full pipeline, news fetching, and scoring.
Depends on config and rag.
"""

import re
import os
import json
import time
import hashlib
import concurrent.futures
import urllib.request
import urllib.error

from .config import groq_client, MODEL, TAVILY_API_KEY
from .rag    import build_vectorstore, sanitize_name

# ── LLM helper ────────────────────────────────────────────────

def llm(messages: list[dict]) -> str:
    return (
        groq_client.chat.completions.create(model=MODEL, messages=messages)
        .choices[0]
        .message.content
    )


# ── News fetching ─────────────────────────────────────────────

def fetch_news(company: str, max_results: int = 8) -> list[dict]:
    """Fetch recent news via Tavily Search API."""
    if not TAVILY_API_KEY or TAVILY_API_KEY == "your_tavily_api_key_here":
        return []
    try:
        payload = json.dumps({
            "api_key":             TAVILY_API_KEY,
            "query":               f"{company} company news acquisition merger financials 2024 2025",
            "search_depth":        "basic",
            "include_answer":      False,
            "include_raw_content": False,
            "max_results":         max_results,
            "include_domains":     [],
            "exclude_domains":     [],
            "topic":               "news",
        }).encode("utf-8")

        req = urllib.request.Request(
            "https://api.tavily.com/search",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        return [
            {
                "title":   r.get("title", "")[:120],
                "url":     r.get("url", ""),
                "source":  r.get("url", "").split("/")[2].replace("www.", "") if r.get("url") else "",
                "date":    (r.get("published_date") or "")[:10],
                "snippet": r.get("content", "")[:280],
                "score":   round(r.get("score", 0), 2),
            }
            for r in data.get("results", [])
        ]
    except Exception as e:
        print(f"[Tavily] Error: {e}")
        return []


def news_summary_for_agents(articles: list[dict]) -> str:
    """Condense news articles into a short text block for agent context injection."""
    if not articles:
        return ""
    lines = ["RECENT NEWS & MARKET INTELLIGENCE:"]
    for a in articles[:5]:
        date = f" [{a['date']}]" if a["date"] else ""
        lines.append(
            f"- {a['title']}{date} ({a['source']}): {a['snippet'][:180]}"
        )
    return "\n".join(lines)


# ── Agent system prompts ──────────────────────────────────────

AGENT_SYS: dict[str, str] = {
    "financial": (
        "You are a senior financial analyst at a bulge bracket M&A firm. "
        "Analyze the financial health of the target company using ONLY the provided document context. "
        "Structure your response as: "
        "(A) KEY POSITIVES — list every positive financial metric found with specific numbers. "
        "(B) CONCERNS — list only genuine gaps or red flags actually absent from the documents. "
        "(C) VERDICT — a balanced 2-sentence summary. "
        "RULES: "
        "- Quote specific figures from the documents (revenue, EBITDA, margins, growth rates, cash). "
        "- If a metric IS present in the context, state it clearly — do NOT say it is missing. "
        "- Only flag something as missing if it is genuinely absent after reading all context carefully. "
        "- Do not invent data. Do not hallucinate gaps. "
        "Use markdown bullet points. Be quantitative."
    ),
    "market": (
        "You are a top-tier market strategist. Analyze competitive positioning using the provided documents. "
        "Structure: (A) MARKET POSITION EVIDENCE — what the docs actually say about market, growth, competition. "
        "(B) GAPS — only flag what is genuinely absent. "
        "(C) VERDICT — balanced assessment. "
        "RULES: "
        "- If growth rates, CAGR, market position, or competitive moat data is present — cite it explicitly. "
        "- Do not claim data is missing if it appears in the context. "
        "- Acknowledge when documents provide strong evidence of market position. "
        "Use markdown bullet points."
    ),
    "risk": (
        "You are a chief risk officer conducting balanced risk assessment. "
        "Structure: (A) MITIGATED / LOW RISKS — risks that are covered by the documents provided. "
        "(B) RESIDUAL RISKS — genuine gaps not covered by the document set. "
        "(C) RISK RATING — Low / Medium / High with justification. "
        "RULES: "
        "- If NDA, IP assignment, employment agreements, and financial statements are all present — acknowledge this reduces documentation risk significantly. "
        "- Do not manufacture risks that are not evidenced. "
        "- Score risk fairly: complete doc set with clean financials = Low-Medium risk. "
        "Use markdown bullet points."
    ),
    "operations": (
        "You are an operations due diligence expert. Evaluate execution capability from the documents. "
        "Structure: (A) OPERATIONAL STRENGTHS — evidence of capable team, technology, scalability. "
        "(B) GAPS — only flag what is genuinely missing. "
        "(C) INTEGRATION ASSESSMENT. "
        "RULES: "
        "- Employment agreements, IP assignments, and equity structures ARE operational evidence — use them. "
        "- Revenue growth trajectory from financials IS evidence of operational execution — cite it. "
        "- Acknowledge positives before flagging gaps. "
        "Use markdown bullet points."
    ),
    "devils": (
        "You are the deal committee devil's advocate. Challenge assumptions — but be evidence-based. "
        "Structure: (A) STRONGEST CONCERNS — the 3 most material risks with evidence. "
        "(B) BULL CASE CHALLENGES — specific assumptions you dispute and why. "
        "(C) DEAL-KILLERS (if any) — only list genuine deal-killers, not nitpicks. "
        "(D) VERDICT — GO / CONDITIONAL GO / NO-GO with clear rationale. "
        "RULES: "
        "- If documents are comprehensive (financials + NDA + employment + IP), acknowledge this. "
        "- A strong financial profile with clean docs is NOT a default no-go. "
        "- Only recommend NO-GO if there are specific, material, evidence-based reasons. "
        "- Be rigorous but fair. Strong evidence of growth and low debt should shift your view. "
        "Use markdown bullet points."
    ),
}

# Per-agent multi-query RAG map
_AGENT_QUERIES: dict[str, list[str]] = {
    "financial": [
        "revenue total income EBITDA margins profit",
        "cash flow free cash flow balance sheet debt",
        "financial performance growth rate return equity",
    ],
    "market": [
        "market competitive advantage positioning growth strategy",
        "revenue growth CAGR market share customers",
        "competitive business SaaS enterprise automation",
    ],
    "risk": [
        "risks regulatory compliance litigation legal obligations",
        "confidentiality NDA obligations breach penalties",
        "IP ownership assignment representations warranties",
    ],
    "operations": [
        "team management CEO executive leadership operations",
        "technology infrastructure scalability execution capability",
        "equity compensation employment vesting organizational",
    ],
    "devils": [
        "weaknesses concerns challenges missing gaps",
        "disputes penalties liabilities encumbrances",
        "assumptions risks unverifiable claims",
    ],
}


# ── Individual agent ──────────────────────────────────────────

def run_agent(key: str, company: str, col) -> str:
    """Run a single specialist agent against the vector store."""
    queries = _AGENT_QUERIES.get(key, ["company overview business model"])

    # Multi-query RAG with deduplication
    seen, chunks = set(), []
    for q in queries:
        if not col:
            break
        try:
            results = col.query(query_texts=[q], n_results=min(6, col.count()))
            for chunk in results["documents"][0]:
                if chunk[:80] not in seen:
                    seen.add(chunk[:80])
                    chunks.append(chunk)
        except Exception:
            pass

    ctx = (
        "\n\n---\n\n".join(chunks[:12])
        if chunks
        else "No documents uploaded. Base analysis on general knowledge only and flag this clearly."
    )

    return llm([
        {"role": "system", "content": AGENT_SYS[key]},
        {"role": "user",   "content": f"Company: {company}\n\nDocument Context:\n{ctx}"},
    ])


# ── Senior synthesis agent ────────────────────────────────────

def agent_senior(company: str, findings: dict[str, str]) -> str:
    return llm([
        {
            "role": "system",
            "content": (
                "You are the managing partner chairing the final investment committee. "
                "Synthesize the council analysis into a definitive, balanced investment report.\n\n"
                "REQUIRED SECTIONS (use these exact ## headers):\n"
                "## Executive Summary\n## Company Overview\n## Financial Analysis\n"
                "## Market & Strategic Position\n## Risk Assessment\n## Operational Evaluation\n"
                "## Devil's Advocate Perspective\n## Strategic Recommendations\n## Deal Verdict\n\n"
                "DECISION FRAMEWORK — apply in order:\n"
                "1. EVIDENCE-BASED: Base verdict strictly on what the council found.\n"
                "2. PROPORTIONATE: Strong financials + complete doc set = positive signal.\n"
                "3. DOCUMENT COMPLETENESS: All four core doc types = documentation risk is LOW.\n"
                "4. SCORING GUIDE:\n"
                "   - Comprehensive docs + strong financials + low risk = GO, Confidence 7-9/10\n"
                "   - Good docs + mixed financials or some gaps = CONDITIONAL GO, Confidence 5-7/10\n"
                "   - Missing critical docs or serious red flags = NO-GO, Confidence 1-4/10\n"
                "5. DO NOT default to NO-GO just because some secondary data is missing.\n\n"
                "END Deal Verdict with EXACTLY:\n"
                "**Recommendation:** GO or NO-GO or CONDITIONAL GO\n"
                "**Confidence Score:** X/10\n"
                "**Rationale:** one sentence\n\n"
                "Be decisive and fair."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Company: {company}\n\n"
                f"Financial:\n{findings['financial']}\n\n"
                f"Market:\n{findings['market']}\n\n"
                f"Risk:\n{findings['risk']}\n\n"
                f"Operations:\n{findings['operations']}\n\n"
                f"Devil's Advocate:\n{findings['devils']}"
            ),
        },
    ])


# ── Scoring ───────────────────────────────────────────────────

def extract_scores_from_findings(findings: dict[str, str]) -> dict[str, int]:
    """
    Ask the LLM to score each dimension 1-10 from the actual agent findings.
    Falls back to conservative defaults on failure.
    """
    fin  = findings.get("financial",  "")
    mkt  = findings.get("market",     "")
    risk = findings.get("risk",       "")
    ops  = findings.get("operations", "")
    dev  = findings.get("devils",     "")

    prompt = f"""You are a deal scoring engine. Based STRICTLY on the analyst findings below,
score each dimension from 1 to 10. Use the full range — do not cluster scores.

RULES:
- 1-3 = weak / missing / red flags dominant
- 4-6 = mixed / partial evidence / neutral
- 7-10 = strong positive evidence clearly present in the text
- For Risk: 1=extremely risky, 10=very low risk / clean
- If findings say "unverifiable", "no documents", "data gap" → score 1-2 for that dimension
- If findings show strong positives with evidence → score 7-9
- Be strict. Do not inflate scores.

FINANCIAL ANALYST FINDINGS:
{fin[:1200]}

MARKET STRATEGIST FINDINGS:
{mkt[:1200]}

RISK OFFICER FINDINGS:
{risk[:1200]}

OPERATIONS EXPERT FINDINGS:
{ops[:1200]}

DEVIL'S ADVOCATE FINDINGS:
{dev[:1200]}

Respond with ONLY valid JSON, no explanation, no markdown:
{{"financial": <1-10>, "market": <1-10>, "risk": <1-10>, "operations": <1-10>, "devils": <1-10>}}"""

    def clamp(v):
        try:
            return max(1, min(10, int(v)))
        except Exception:
            return 5

    try:
        raw = llm([
            {"role": "system", "content": "You are a deal scoring engine. Output only valid JSON."},
            {"role": "user",   "content": prompt},
        ])
        raw    = re.sub(r"```[a-z]*", "", raw).strip().strip("`")
        scores = json.loads(raw)
        fin_s  = clamp(scores.get("financial",  5))
        mkt_s  = clamp(scores.get("market",     5))
        risk_s = clamp(scores.get("risk",       5))
        ops_s  = clamp(scores.get("operations", 5))
        dev_s  = clamp(scores.get("devils",     5))
    except Exception as e:
        print(f"[scoring] LLM scoring failed: {e} — using conservative defaults")
        all_text = (fin + mkt + risk + ops + dev).lower()
        no_docs  = "no documents" in all_text or "general knowledge" in all_text
        default  = 2 if no_docs else 5
        fin_s = mkt_s = risk_s = ops_s = dev_s = default

    overall = max(1, min(10, round((fin_s + mkt_s + risk_s + ops_s + dev_s) / 5)))
    return {
        "financial":  fin_s,
        "market":     mkt_s,
        "risk":       risk_s,
        "operations": ops_s,
        "devils":     dev_s,
        "overall":    overall,
    }


# ── Pipeline cache ────────────────────────────────────────────

_analysis_cache: dict[str, dict] = {}


def _file_fingerprint(file_paths: list[str] | None) -> str:
    if not file_paths:
        return "no_docs"
    h = hashlib.sha256()
    for p in sorted(file_paths):
        try:
            h.update(p.encode())
            with open(p, "rb") as f:
                h.update(f.read())
        except Exception:
            pass
    return h.hexdigest()[:16]


# ── Main pipeline ─────────────────────────────────────────────

def run_pipeline(company: str, file_paths: list[str] | None = None) -> dict:
    """
    Orchestrate all agents in parallel, synthesize findings, return a result dict.
    Results are cached by (company, file fingerprint).
    """
    t0          = time.time()
    fingerprint = _file_fingerprint(file_paths)
    cache_key   = f"{company.lower().strip()}::{fingerprint}"

    if cache_key in _analysis_cache:
        cached         = dict(_analysis_cache[cache_key])
        cached["time"] = round(time.time() - t0, 2)
        cached["cached"] = True
        return cached

    # Build vector store
    col       = None
    doc_stats = {"total": 0, "pdf": 0, "docx": 0, "xlsx": 0, "chunks": 0, "files": []}

    if file_paths:
        valid = [
            p for p in file_paths
            if os.path.exists(p) and p.lower().endswith((".pdf", ".docx", ".doc", ".xlsx", ".xls"))
        ]
        if valid:
            import os as _os
            for p in valid:
                ext = _os.path.splitext(p)[-1].lower()
                doc_stats["total"] += 1
                doc_stats["files"].append(_os.path.basename(p))
                if ext == ".pdf":              doc_stats["pdf"]  += 1
                elif ext in (".docx", ".doc"): doc_stats["docx"] += 1
                elif ext in (".xlsx", ".xls"): doc_stats["xlsx"] += 1
            col = build_vectorstore(valid, company, fingerprint=fingerprint)
            if col:
                try:
                    doc_stats["chunks"] = col.count()
                except Exception:
                    pass

    # Parallel: all 5 agents + news fetch
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        news_fut = ex.submit(fetch_news, company)
        ag_futs  = {k: ex.submit(run_agent, k, company, col) for k in ["financial", "market", "risk", "operations", "devils"]}
        findings = {k: f.result() for k, f in ag_futs.items()}
        articles = news_fut.result()

    # Inject news context into market + risk for senior synthesis
    news_ctx = news_summary_for_agents(articles)
    if news_ctx:
        findings["market"] += "\n\n" + news_ctx
        findings["risk"]   += "\n\n" + news_ctx

    report = agent_senior(company, findings)
    result = {
        "company":   company,
        "findings":  findings,
        "report":    report,
        "news":      articles,
        "time":      round(time.time() - t0, 2),
        "doc_stats": doc_stats,
        "cached":    False,
    }
    _analysis_cache[cache_key] = result
    return result