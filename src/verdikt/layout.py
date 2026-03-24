"""
layout.py
─────────
Dash app instance, CSS, index_string, and app.layout.
Imports components to build the static shell.
"""

import dash
import dash_bootstrap_components as dbc
from dash import dcc, html

from .components import (
    AGENTS,
    QUICK_PROMPTS,
    agent_row,
    chat_pane_content,
    council_pane_content,
    dd_static_content,
    news_pane_content,
)

# ── CSS ───────────────────────────────────────────────────────

CSS = """
:root{
    --bg-base:#060810;--bg-card:#0c1018;--bg-surface:#080c12;
    --bg-surface2:#07090f;--border:#0e1220;--border2:#1a1f2e;
    --text-primary:#e8eaf0;--text-body:#b0bec5;--text-muted:#6a7a8a;
    --text-dim:#2a3040;--text-dimmer:#1a2030;
    --accent:#4f7cff;--accent-bg:rgba(79,124,255,.08);
    --green:#4caf7d;--red:#e05555;--amber:#f5b143;
    --bubble-user-bg:#132040;--bubble-user-border:#1a2d4a;--bubble-user-text:#b8cce8;
    --bubble-ai-bg:#0c1018;--bubble-ai-border:#0e1220;--bubble-ai-text:#7a8a9a;
    --report-text:#6a7a8a;
}
body.light-theme{
    --loader-bg:rgba(240,242,247,.98);
    --bg-base:#f0f2f7;--bg-card:#ffffff;--bg-surface:#f7f9fc;
    --bg-surface2:#eef1f6;--border:#d8dde8;--border2:#c8cdd8;
    --text-primary:#0d1b2a;--text-body:#2a3a50;--text-muted:#5a6a80;
    --text-dim:#8090a8;--text-dimmer:#a0b0c0;
    --accent:#2a5f9e;--accent-bg:rgba(42,95,158,.08);
    --green:#1e6b3a;--red:#b02020;--amber:#b85e00;
    --bubble-user-bg:#dce8f8;--bubble-user-border:#b0c8e8;--bubble-user-text:#0d1b2a;
    --bubble-ai-bg:#ffffff;--bubble-ai-border:#d0d8e8;--bubble-ai-text:#2a3a50;
    --report-text:#3a4a60;
}

/* ── LIGHT THEME overrides ── */
body.light-theme,body.light-theme #app-wrapper,body.light-theme #app-root,
body.light-theme .dash-container,body.light-theme > div,body.light-theme > div > div{background:#f0f2f7 !important}
body.light-theme .topbar{background:rgba(240,242,247,.97) !important;border-bottom:1px solid #d0d8e8 !important}
body.light-theme .tabbar{background:#f0f2f7 !important;border-bottom:1px solid #d0d8e8 !important}
body.light-theme .tab-btn{color:#8090a8 !important}
body.light-theme .tab-btn.active{color:#0d1b2a !important;border-bottom-color:#2a5f9e !important}
body.light-theme .brand-name{color:#0d1b2a !important}
body.light-theme .brand-sub{color:#8090a8 !important}
body.light-theme .brand-icon{background:linear-gradient(140deg,#1a3a6a,#2a5f9e) !important}
body.light-theme .card,body.light-theme .card-sm{background:#ffffff !important;border-color:#d8dde8 !important}
body.light-theme .lbl{color:#8090a8 !important}
body.light-theme .inp,body.light-theme input[type=text]{background:#f7f9fc !important;border-color:#d0d8e8 !important;color:#0d1b2a !important}
body.light-theme input[type=text]:focus{border-color:#2a5f9e !important;box-shadow:0 0 0 2px rgba(42,95,158,.1) !important}
body.light-theme .upload-zone{background:#f7f9fc !important;border-color:#c0cad8 !important}
body.light-theme .upload-zone:hover{background:rgba(42,95,158,.04) !important;border-color:#2a5f9e !important}
body.light-theme .upload-icon{background:#eef1f6 !important}
body.light-theme .file-manifest{background:#f7f9fc !important;border-color:#d8dde8 !important}
body.light-theme .fm-header{background:#eef1f6 !important;border-color:#d0d8e8 !important}
body.light-theme .fm-name{color:#0d1b2a !important}
body.light-theme .fm-meta{color:#8090a8 !important}
body.light-theme .fm-row:hover{background:#eef1f6 !important}
body.light-theme .fm-title{color:#8090a8 !important}
body.light-theme .ag-row{background:#f7f9fc !important;border-color:#d8dde8 !important}
body.light-theme .ag-row.done{background:#f0f7f0 !important}
body.light-theme .ag-icon{background:#eef1f6 !important}
body.light-theme .ag-name{color:#0d1b2a !important}
body.light-theme .run-btn{background:linear-gradient(135deg,#1a3a6a,#2a5f9e) !important}
body.light-theme .report-md{color:#3a4a60 !important}
body.light-theme .report-md h2{color:#2a5f9e !important;border-bottom-color:#d0d8e8 !important}
body.light-theme .report-md strong{color:#0d1b2a !important}
body.light-theme .report-md hr{border-color:#d0d8e8 !important}
body.light-theme .verdict-strip-wrap{background:#ffffff !important;border-color:#d8dde8 !important}
body.light-theme .vd-company{color:#0d1b2a !important}
body.light-theme .vd-info{color:#8090a8 !important}
body.light-theme .chat-sidebar{background:#ffffff !important;border-color:#d8dde8 !important}
body.light-theme .chat-header{background:#ffffff !important;border-color:#d8dde8 !important}
body.light-theme .chat-messages{background:#f7f9fc !important;border-color:#d8dde8 !important}
body.light-theme .bubble-user{background:#dce8f8 !important;border-color:#b0c8e8 !important;color:#0d1b2a !important}
body.light-theme .bubble-ai{background:#ffffff !important;border-color:#d0d8e8 !important;color:#2a3a50 !important}
body.light-theme .chat-input{background:#f7f9fc !important;border-color:#d0d8e8 !important;color:#0d1b2a !important}
body.light-theme .chat-input-area{background:#ffffff !important;border-color:#d0d8e8 !important}
body.light-theme .quick-prompts{background:#ffffff !important;border-color:#d0d8e8 !important}
body.light-theme .qp-chip{background:#f0f2f7 !important;border-color:#d0d8e8 !important;color:#5a6a80 !important}
body.light-theme .agent-tabs{background:#ffffff !important;border-color:#d8dde8 !important}
body.light-theme .agent-tab:hover{background:#f0f2f7 !important}
body.light-theme .agent-tab.active{background:#eef4ff !important;border-color:#c0d0e8 !important}
body.light-theme .agent-tab-name{color:#8090a8 !important}
body.light-theme .agent-tab.active .agent-tab-name{color:#0d1b2a !important}
body.light-theme .agent-panel{background:#ffffff !important;border-color:#d8dde8 !important}
body.light-theme .agent-panel-header{background:#f7f9fc !important;border-color:#d0d8e8 !important}
body.light-theme .aph-name{color:#0d1b2a !important}
body.light-theme .aph-role{color:#8090a8 !important}
body.light-theme .panel-findings{background:#f7f9fc !important;border-color:#d0d8e8 !important}
body.light-theme .stat-card{background:#f0f2f7 !important;border-color:#d0d8e8 !important}
body.light-theme .stat-val{color:#0d1b2a !important}
body.light-theme .stat-lbl{color:#8090a8 !important}
body.light-theme .sys-badge{color:#1e6b3a !important}
body.light-theme #loader{background:rgba(240,242,247,.98) !important}
body.light-theme .load-title{color:#0d1b2a !important}
body.light-theme .load-sub{color:#8090a8 !important}
body.light-theme .step{color:#a0b0c0 !important}
body.light-theme .step.active{color:#2a3a50 !important}
body.light-theme .spin-ring{border-color:#d0d8e8 !important;border-top-color:#2a5f9e !important}
body.light-theme .prog-track{background:#d0d8e8 !important}
body.light-theme .prog-bar{background:linear-gradient(90deg,#1a3a6a,#2a5f9e) !important}
body.light-theme .sys-dot{background:#1e6b3a !important}
body.light-theme .theme-toggle{border-color:#c8cdd8 !important;color:#8090a8 !important}
body.light-theme ::-webkit-scrollbar-thumb{background:#c0c8d8 !important}
body.light-theme div[style*="background:var(--bg-base)"],
body.light-theme div[style*="background:var(--bg-card)"],
body.light-theme div[style*="background:var(--bg-surface)"],
body.light-theme div[style*="background:var(--bg-surface2)"]{background:#f7f9fc !important}
body.light-theme div[style*="background:#0a"],
body.light-theme div[style*="background:#0d"]{background:#ffffff !important}

*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:var(--bg-base)}
body{font-family:"Inter",sans-serif;color:var(--text-body);-webkit-font-smoothing:antialiased}
#app-root{background:var(--bg-base);min-height:100vh}
::-webkit-scrollbar{width:2px}
::-webkit-scrollbar-thumb{background:#1a1f2e;border-radius:2px}

@keyframes fadeUp{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}
@keyframes fadeIn{from{opacity:0}to{opacity:1}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.2}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}
@keyframes slideRight{from{opacity:0;transform:translateX(-8px)}to{opacity:1;transform:translateX(0)}}

/* Loader */
#loader{position:fixed;inset:0;background:var(--loader-bg,rgba(6,8,16,.98));z-index:9000;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:28px}
.spin-ring{width:32px;height:32px;border:1.5px solid var(--border2);border-top-color:#4f7cff;border-radius:50%;animation:spin .6s linear infinite}
.load-title{font-family:"IBM Plex Mono",monospace;font-size:13px;font-weight:500;color:var(--text-primary);letter-spacing:.02em;text-align:center}
.load-sub{font-size:11px;color:var(--text-muted);font-family:"IBM Plex Mono",monospace;margin-top:3px;text-align:center;letter-spacing:.04em}
.step-list{display:flex;flex-direction:column;gap:6px;width:300px}
.step{display:flex;align-items:center;gap:10px;font-family:"IBM Plex Mono",monospace;font-size:11px;color:var(--text-dim);transition:color .25s}
.step.active{color:var(--text-body)}.step.done{color:#4caf7d}
.step-icon{width:12px;text-align:center;flex-shrink:0}
.prog-track{width:300px;height:1px;background:#1a1f2e;border-radius:1px;overflow:hidden}
.prog-bar{height:100%;background:linear-gradient(90deg,#2a4aaa,#4f7cff);border-radius:1px;transition:width .4s ease}

/* Topbar */
.topbar{height:46px;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;padding:0 22px;position:sticky;top:0;z-index:100;background:rgba(6,8,16,.95);backdrop-filter:blur(20px)}
.brand{display:flex;align-items:center;gap:9px}
.brand-icon{width:26px;height:26px;background:linear-gradient(140deg,#2a4aaa 0%,#4f7cff 100%);border-radius:6px;display:flex;align-items:center;justify-content:center;font-family:"IBM Plex Mono",monospace;font-size:9px;font-weight:600;color:#fff;letter-spacing:.02em}
.brand-name{font-size:13px;font-weight:600;color:var(--text-primary);letter-spacing:-.01em}
.brand-pipe{width:1px;height:12px;background:#1a1f2e;margin:0 8px}
.brand-sub{font-size:10px;color:var(--text-dim);font-family:"IBM Plex Mono",monospace;letter-spacing:.08em;text-transform:uppercase}
.sys-badge{display:flex;align-items:center;gap:6px;font-family:"IBM Plex Mono",monospace;font-size:10px;letter-spacing:.06em}
.theme-toggle{padding:4px 10px;background:transparent;border:1px solid var(--border2);border-radius:4px;font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dim);cursor:pointer;transition:all .15s;letter-spacing:.08em;text-transform:uppercase}
.theme-toggle:hover{border-color:var(--accent);color:var(--accent)}
.sys-dot{width:5px;height:5px;border-radius:50%}

/* Tabs */
.tabbar{display:flex;align-items:center;padding:0 22px;gap:2px;background:var(--bg-base);border-bottom:1px solid var(--border)}
.tab-btn{height:38px;padding:0 14px;font-family:"IBM Plex Mono",monospace;font-size:10px;letter-spacing:.1em;color:var(--text-dim);border:none;background:none;border-bottom:2px solid transparent;cursor:pointer;transition:color .15s,border-color .15s;text-transform:uppercase}
.tab-btn:hover{color:var(--text-muted)}
.tab-btn.active{color:var(--text-primary);border-bottom-color:#4f7cff}

/* Cards */
.card{background:var(--bg-card);border:1px solid var(--border);border-radius:12px;padding:20px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.card-sm{background:var(--bg-surface);border:1px solid var(--border);border-radius:6px;padding:12px}

/* Input */
.inp{width:100%;padding:10px 13px;background:var(--bg-surface);border:1px solid var(--border);border-radius:8px;color:var(--text-primary);font-family:"Inter",sans-serif;font-size:13px;outline:none;transition:border-color .15s,box-shadow .15s}
.inp:focus{border-color:#4f7cff;box-shadow:0 0 0 2px rgba(79,124,255,.1)}
input[type=text]{background:var(--bg-surface)!important;color:var(--text-primary)!important;caret-color:#4f7cff}
input[type=text]:focus{border-color:#4f7cff!important;outline:none!important;box-shadow:0 0 0 2px rgba(79,124,255,.08)!important}

/* Upload */
.upload-zone{border:1px dashed #1a1f2e;border-radius:7px;padding:20px;text-align:center;cursor:pointer;transition:all .2s;background:var(--bg-surface);position:relative;overflow:hidden}
.upload-zone::before{content:'';position:absolute;inset:0;background:linear-gradient(135deg,rgba(79,124,255,.03) 0%,transparent 60%);pointer-events:none}
.upload-zone:hover{border-color:#4f7cff;background:rgba(79,124,255,.04)}
.upload-icon{width:32px;height:32px;border-radius:50%;background:var(--border);display:flex;align-items:center;justify-content:center;margin:0 auto 8px;font-size:13px;color:var(--text-dim)}

/* Agent grid */
.agent-grid{display:flex;flex-direction:column;gap:5px}
.ag-row{display:grid;grid-template-columns:32px 1fr auto;align-items:center;gap:12px;padding:10px 14px;border-radius:8px;border:1px solid var(--border);background:var(--bg-surface);transition:all .2s}
.ag-row.running{background:#09111d;border-color:#1a2d4a}
.ag-row.done{border-left:2px solid var(--agent-color,#4f7cff);padding-left:10px}
.ag-row.error{border-left:2px solid #e05555}
.ag-icon{width:28px;height:28px;border-radius:5px;display:flex;align-items:center;justify-content:center;font-size:11px;font-family:"IBM Plex Mono",monospace;background:var(--border);color:var(--text-dim);transition:all .3s;flex-shrink:0}
.ag-row.done .ag-icon{background:rgba(var(--agent-rgb,79,124,255),.12);color:var(--agent-color,#4f7cff)}
.ag-row.running .ag-icon{background:rgba(79,124,255,.1);color:#4f7cff;animation:pulse .9s ease-in-out infinite}
.ag-info{min-width:0}
.ag-name{font-size:11px;font-weight:500;color:var(--text-dim);font-family:"IBM Plex Mono",monospace;transition:color .2s;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ag-row.done .ag-name,.ag-row.running .ag-name{color:var(--text-body)}
.ag-sub{font-size:10px;color:var(--text-dimmer);font-family:"IBM Plex Mono",monospace;transition:color .2s;margin-top:1px}
.ag-row.running .ag-sub{color:#3a4aaa}.ag-row.done .ag-sub{color:#2a6644}
.ag-status{font-family:"IBM Plex Mono",monospace;font-size:9px;letter-spacing:.08em;text-transform:uppercase;white-space:nowrap}
.idle .ag-status{color:var(--text-dimmer)}.running .ag-status{color:#4f7cff}.done .ag-status{color:#4caf7d}.error .ag-status{color:#e05555}

/* Run button */
.run-btn{width:100%;padding:13px;background:linear-gradient(135deg,#2a4aaa,#4f7cff);color:#fff;border:none;border-radius:10px;font-family:"Inter",sans-serif;font-size:13px;font-weight:600;letter-spacing:.04em;cursor:pointer;transition:all .2s;margin-bottom:12px;position:relative;overflow:hidden;box-shadow:0 4px 12px rgba(79,124,255,.25)}
.run-btn::after{content:'';position:absolute;inset:0;background:linear-gradient(90deg,transparent,rgba(255,255,255,.06),transparent);transform:translateX(-100%);transition:transform .5s}
.run-btn:hover::after{transform:translateX(100%)}
.run-btn:hover{box-shadow:0 4px 16px rgba(79,124,255,.3);transform:translateY(-1px)}

/* Report */
.report-md{color:var(--text-body);font-size:14px;line-height:1.8;font-family:"Inter",sans-serif}
.report-md h1{display:none}
.report-md h2{font-size:11px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);margin:28px 0 10px;padding-bottom:8px;border-bottom:1px solid var(--border);font-family:"IBM Plex Mono",monospace}
.report-md h3{font-size:14px;font-weight:600;color:var(--text-primary);margin:16px 0 6px;font-family:"Inter",sans-serif}
.report-md h4{font-size:13px;font-weight:600;color:var(--text-primary);margin:14px 0 6px;font-family:"Inter",sans-serif}
.report-md p{margin-bottom:10px;color:var(--text-body)}
.report-md ul,.report-md ol{padding-left:18px;margin-bottom:10px}
.report-md li{margin-bottom:6px;color:var(--text-body);line-height:1.7}
.report-md strong{color:var(--text-primary);font-weight:600}
.report-md em{color:var(--accent);font-style:italic}
.report-md code{background:var(--bg-surface);padding:2px 6px;border-radius:4px;color:#7faaff;font-size:12px;border:1px solid var(--border);font-family:"IBM Plex Mono",monospace}
.report-md hr{border:none;border-top:1px solid var(--border);margin:20px 0}
.report-md blockquote{border-left:3px solid var(--accent);padding:8px 14px;color:var(--text-muted);margin:10px 0;background:var(--bg-surface);border-radius:0 6px 6px 0;font-style:italic}

/* Chat */
.chat-md p{margin:0 0 10px;font-family:"Inter",sans-serif;font-size:13px;line-height:1.75;color:var(--text-body)}
.chat-md p:last-child{margin-bottom:0}
.chat-md ul,.chat-md ol{padding-left:18px;margin:6px 0 10px}
.chat-md li{font-family:"Inter",sans-serif;font-size:13px;line-height:1.7;color:var(--text-body);margin-bottom:5px}
.chat-md strong{color:var(--text-primary);font-weight:600}
.chat-md em{color:var(--accent);font-style:italic}
.chat-md code{background:var(--bg-surface);padding:2px 6px;border-radius:4px;color:#7faaff;font-size:12px;border:1px solid var(--border);font-family:"IBM Plex Mono",monospace}
.chat-md h1{display:none}
.chat-md h2{font-family:"IBM Plex Mono",monospace;font-size:10px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--accent);margin:14px 0 6px;padding-bottom:5px;border-bottom:1px solid var(--border)}
.chat-md h3{font-family:"Inter",sans-serif;font-size:13px;font-weight:600;color:var(--text-primary);margin:12px 0 5px}
.chat-md blockquote{border-left:3px solid var(--accent);padding:6px 12px;color:var(--text-muted);margin:8px 0;background:var(--bg-surface);border-radius:0 5px 5px 0}
.chat-md hr{border:none;border-top:1px solid var(--border);margin:10px 0}

/* Chat layout */
.chat-layout{display:flex;gap:12px;height:600px}
.chat-sidebar{flex:0 0 260px;display:flex;flex-direction:column;gap:6px;background:var(--bg-card);border:1px solid var(--border);border-radius:8px;padding:12px;overflow-y:auto}
.chat-sidebar-header{font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:.12em;padding-bottom:8px;border-bottom:1px solid var(--border);margin-bottom:4px;display:flex;align-items:center;justify-content:space-between}
.chat-thread-item{padding:8px 10px;border-radius:5px;cursor:pointer;transition:all .15s;border:1px solid transparent}
.chat-thread-item:hover{background:var(--bg-surface);border-color:var(--border)}
.chat-thread-item.active{background:var(--accent-bg);border-color:var(--border2)}
.chat-thread-q{font-family:"IBM Plex Mono",monospace;font-size:10px;color:var(--text-muted);line-height:1.4}
.chat-thread-item.active .chat-thread-q{color:var(--text-body)}
.chat-thread-ts{font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dimmer);margin-top:3px}
.chat-thread-item.active .chat-thread-ts{color:var(--text-dim)}
.chat-main{flex:1;display:flex;flex-direction:column;gap:0;min-width:0}
.chat-header{padding:10px 14px;background:var(--bg-card);border:1px solid var(--border);border-radius:8px 8px 0 0;border-bottom:none;display:flex;align-items:center;justify-content:space-between}
.chat-header-title{font-family:"IBM Plex Mono",monospace;font-size:10px;color:var(--text-body);font-weight:500;letter-spacing:.05em}
.chat-header-badge{padding:3px 8px;background:rgba(79,124,255,.08);border:1px solid rgba(79,124,255,.12);border-radius:3px;font-family:"IBM Plex Mono",monospace;font-size:9px;color:#4f7cff}
.chat-messages{flex:1;overflow-y:auto;padding:14px;background:var(--bg-surface);border:1px solid var(--border);display:flex;flex-direction:column;gap:0}
.chat-empty{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;padding:40px}
.chat-empty-icon{width:36px;height:36px;border-radius:8px;background:var(--border);display:flex;align-items:center;justify-content:center;font-family:"IBM Plex Mono",monospace;font-size:13px;color:var(--text-dim)}
.chat-empty-title{font-family:"IBM Plex Mono",monospace;font-size:11px;color:var(--text-dim);text-transform:uppercase;letter-spacing:.1em}
.chat-empty-sub{font-family:"IBM Plex Mono",monospace;font-size:10px;color:var(--text-dimmer);text-align:center;line-height:1.6;max-width:240px}
.msg-group{margin-bottom:18px;animation:fadeUp .2s ease}
.msg-group:last-child{margin-bottom:4px}
.msg-group-user{display:flex;flex-direction:column;align-items:flex-end;gap:4px}
.msg-group-ai{display:flex;flex-direction:column;align-items:flex-start;gap:4px}
.msg-meta{display:flex;align-items:center;gap:6px;padding:0 2px}
.msg-meta-user{flex-direction:row-reverse}
.msg-avatar{width:20px;height:20px;border-radius:4px;display:flex;align-items:center;justify-content:center;font-family:"IBM Plex Mono",monospace;font-size:8px;font-weight:600;flex-shrink:0}
.av-user{background:#1a2d4a;color:#4f7cff}
.av-ai{background:linear-gradient(135deg,#2a4aaa,#4f7cff);color:#fff}
.msg-sender{font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dim);letter-spacing:.06em;text-transform:uppercase}
.msg-time{font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dimmer)}
.bubble-user{background:var(--bubble-user-bg);border:1px solid var(--bubble-user-border);color:var(--bubble-user-text);padding:10px 14px;border-radius:12px 12px 3px 12px;max-width:80%;font-family:"Inter",sans-serif;font-size:13px;line-height:1.6}
.bubble-ai{background:var(--bubble-ai-bg);border:1px solid var(--bubble-ai-border);color:var(--bubble-ai-text);padding:12px 15px;border-radius:3px 12px 12px 12px;max-width:86%;font-family:"Inter",sans-serif;font-size:13px;line-height:1.75}
.bubble-ai strong{color:var(--text-body);font-weight:500}
.bubble-ai em{color:#7faaff}
.bubble-thinking{background:var(--bg-card);border:1px solid var(--border);padding:9px 13px;border-radius:2px 8px 8px 8px;display:flex;align-items:center;gap:6px}
.think-text{font-family:"IBM Plex Mono",monospace;font-size:11px;color:var(--text-dim);letter-spacing:.05em}
.think-dots{display:flex;gap:3px}
.td{width:4px;height:4px;border-radius:50%;background:#2a3040;animation:pulse 1.2s ease-in-out infinite}
.td:nth-child(2){animation-delay:.2s}.td:nth-child(3){animation-delay:.4s}
.msg-actions{display:flex;gap:5px;margin-top:2px;padding:0 2px}
.msg-action-btn{padding:2px 7px;background:transparent;border:1px solid var(--border);border-radius:3px;font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dimmer);cursor:pointer;transition:all .15s;letter-spacing:.05em}
.msg-action-btn:hover{border-color:#4f7cff;color:#4f7cff}
.msg-action-btn.copied{border-color:#4caf7d;color:#4caf7d}
.chat-input-area{background:var(--bg-card);border:1px solid var(--border);border-top:none;border-radius:0 0 8px 8px;padding:10px 12px;display:flex;gap:8px;align-items:flex-end}
.chat-input-wrap{flex:1;position:relative}
.chat-input{width:100%;padding:9px 12px;background:var(--bg-surface);border:1px solid var(--border);border-radius:5px;color:var(--text-primary);font-family:"IBM Plex Mono",monospace;font-size:12px;outline:none;transition:border-color .15s}
.chat-input:focus{border-color:#4f7cff}
.chat-send-btn{padding:9px 16px;background:#2a4aaa;color:#fff;border:none;border-radius:5px;font-family:"IBM Plex Mono",monospace;font-size:10px;font-weight:600;letter-spacing:.1em;cursor:pointer;transition:all .15s;white-space:nowrap;text-transform:uppercase}
.chat-send-btn:hover{background:#1a3a8a}
.quick-prompts{display:flex;flex-wrap:wrap;gap:5px;padding:8px 12px;background:var(--bg-card);border:1px solid var(--border);border-top:none;border-bottom:none}
.qp-chip{padding:4px 9px;background:var(--bg-surface);border:1px solid var(--border);border-radius:4px;font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dim);cursor:pointer;transition:all .15s;letter-spacing:.04em}
.qp-chip:hover{border-color:#4f7cff;color:#4f7cff;background:rgba(79,124,255,.04)}

/* Council */
.council-layout{display:flex;flex-direction:column;gap:12px}
.agent-tabs{display:flex;gap:6px;background:var(--bg-card);border:1px solid var(--border);border-radius:8px;padding:8px;flex-wrap:wrap}
.agent-tab{display:flex;align-items:center;gap:7px;padding:8px 12px;border-radius:6px;cursor:pointer;transition:all .15s;border:1px solid transparent;flex:1;min-width:0}
.agent-tab:hover{background:var(--border)}
.agent-tab.active{background:var(--accent-bg);border-color:var(--border2)}
.agent-tab-icon{width:28px;height:28px;border-radius:5px;display:flex;align-items:center;justify-content:center;font-family:"IBM Plex Mono",monospace;font-size:10px;flex-shrink:0;background:var(--border);color:var(--text-dim);transition:all .15s}
.agent-tab.active .agent-tab-icon{color:var(--tab-color,#4f7cff);background:rgba(var(--tab-rgb,79,124,255),.12)}
.agent-tab-info{min-width:0}
.agent-tab-name{font-family:"IBM Plex Mono",monospace;font-size:10px;color:var(--text-dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;transition:color .15s}
.agent-tab-desc{font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dimmer);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:1px;transition:color .15s}
.agent-tab.active .agent-tab-desc{color:#2a3a50}
.agent-tab.active .agent-tab-name{color:var(--text-body)}
.agent-tab-badge{display:inline-block;width:6px;height:6px;border-radius:50%;background:#1a2030;margin-top:3px}
.agent-tab.active .agent-tab-badge{background:var(--tab-color,#4f7cff)}
.agent-panel{background:var(--bg-card);border:1px solid var(--border);border-radius:8px;padding:0;overflow:hidden}
.agent-panel-header{padding:16px 20px;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;background:var(--bg-surface)}
.aph-left{display:flex;align-items:center;gap:12px}
.aph-icon{width:36px;height:36px;border-radius:7px;display:flex;align-items:center;justify-content:center;font-size:14px;font-family:"IBM Plex Mono",monospace;background:rgba(var(--panel-rgb,79,124,255),.1);color:var(--panel-color,#4f7cff)}
.aph-name{font-size:15px;font-weight:600;color:var(--text-primary);font-family:"Inter",sans-serif;letter-spacing:-.01em}
.aph-role{font-family:"IBM Plex Mono",monospace;font-size:10px;color:var(--text-dim);margin-top:2px}
.aph-right{display:flex;align-items:center;gap:10px}
.aph-status{padding:4px 10px;border-radius:4px;font-family:"IBM Plex Mono",monospace;font-size:9px;font-weight:600;letter-spacing:.1em;text-transform:uppercase}
.status-complete{background:rgba(76,175,125,.08);border:1px solid rgba(76,175,125,.15);color:#4caf7d}
.status-pending{background:rgba(42,48,64,.5);border:1px solid var(--border);color:var(--text-dim)}
.agent-panel-body{padding:18px 20px;display:flex;gap:16px}
.panel-stats{flex:0 0 130px;display:flex;flex-direction:column;gap:8px}
.stat-card{background:var(--bg-surface);border:1px solid var(--border);border-radius:6px;padding:10px 12px;text-align:center}
.stat-val{font-family:"IBM Plex Mono",monospace;font-size:20px;font-weight:600;color:var(--text-primary);line-height:1}
.stat-lbl{font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:.1em;margin-top:4px}
.panel-insights{flex:1;min-width:0}
.insights-label{font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:.12em;margin-bottom:8px}
.insight-chip{display:inline-flex;align-items:center;gap:5px;padding:4px 9px;margin:0 5px 5px 0;border-radius:4px;font-family:"IBM Plex Mono",monospace;font-size:10px;cursor:default;border:1px solid}
.chip-green{background:rgba(76,175,125,.07);border-color:rgba(76,175,125,.15);color:#4caf7d}
.chip-red{background:rgba(224,85,85,.07);border-color:rgba(224,85,85,.15);color:#e05555}
.chip-yellow{background:rgba(245,177,67,.07);border-color:rgba(245,177,67,.15);color:#f5b143}
.chip-blue{background:rgba(79,124,255,.07);border-color:rgba(79,124,255,.15);color:#4f7cff}
.panel-findings{border-top:1px solid var(--border);margin:0;padding:16px 20px;background:var(--bg-surface)}

/* File manifest */
.file-manifest{background:var(--bg-surface);border:1px solid var(--border);border-radius:7px;overflow:hidden}
.fm-header{display:flex;align-items:center;justify-content:space-between;padding:10px 14px;border-bottom:1px solid var(--border);background:var(--bg-surface2)}
.fm-title{font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:.12em}
.fm-count{font-family:"IBM Plex Mono",monospace;font-size:9px;color:#4f7cff;background:rgba(79,124,255,.08);border:1px solid rgba(79,124,255,.15);padding:2px 7px;border-radius:3px}
.fm-reupload{padding:4px 10px;background:transparent;border:1px solid var(--border2);border-radius:4px;font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dim);cursor:pointer;transition:all .15s;letter-spacing:.06em;text-transform:uppercase}
.fm-reupload:hover{border-color:#4f7cff;color:#4f7cff}
.fm-list{display:flex;flex-direction:column;gap:0}
.fm-row{display:grid;grid-template-columns:36px 1fr auto auto;align-items:center;gap:10px;padding:10px 14px 10px 12px;border-bottom:1px solid #0a0e18;transition:background .15s;border-left:2px solid transparent}
.fm-row:last-child{border-bottom:none}
.fm-row:hover{background:var(--bg-surface)}
.fm-ext{width:32px;height:32px;border-radius:5px;display:flex;align-items:center;justify-content:center;font-family:"IBM Plex Mono",monospace;font-size:9px;font-weight:600;letter-spacing:.04em;flex-shrink:0;text-transform:uppercase}
.fm-ext-pdf{background:rgba(224,85,85,.1);border:1px solid rgba(224,85,85,.2);color:#e05555}
.fm-ext-docx,.fm-ext-doc{background:rgba(79,124,255,.1);border:1px solid rgba(79,124,255,.2);color:#4f7cff}
.fm-ext-xlsx,.fm-ext-xls{background:rgba(76,175,125,.1);border:1px solid rgba(76,175,125,.2);color:#4caf7d}
.fm-info{min-width:0}
.fm-name{font-family:"IBM Plex Mono",monospace;font-size:11px;color:var(--text-body);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fm-meta{font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dim);margin-top:2px}
.fm-size{font-family:"IBM Plex Mono",monospace;font-size:10px;color:var(--text-dim);white-space:nowrap}
.fm-status{display:flex;align-items:center;gap:4px;font-family:"IBM Plex Mono",monospace;font-size:9px;color:#4caf7d;white-space:nowrap}
.fm-dot-ok{width:4px;height:4px;border-radius:50%;background:#4caf7d;flex-shrink:0}

/* Utils */
.lbl{font-family:"IBM Plex Mono",monospace;font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:.14em;margin-bottom:8px;display:block;font-weight:600}
.section-divider{height:1px;background:var(--border);margin:12px 0}
"""

# ── App instance ──────────────────────────────────────────────

app = dash.Dash(
    __name__,
    external_stylesheets=[
        dbc.themes.BOOTSTRAP,
        "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap",
    ],
    suppress_callback_exceptions=True,
)

app.index_string = f"""<!DOCTYPE html>
<html>
<head>
    {{%metas%}}
    <title>Verdikt</title>
    {{%favicon%}}{{%css%}}
    <style>{CSS}</style>
</head>
<body>
    {{%app_entry%}}
    <footer>{{%config%}}{{%scripts%}}{{%renderer%}}</footer>
</body>
</html>"""

# ── Layout ────────────────────────────────────────────────────

app.layout = html.Div(id="app-root", style={"minHeight": "100vh"}, children=[

    # Loader overlay
    html.Div(id="loader", style={"display": "none"}, children=[
        html.Div(className="spin-ring"),
        html.Div([
            html.P("Running Due Diligence", id="loader-title", className="load-title"),
            html.P("Council is convening — this takes ~25 seconds", className="load-sub"),
        ]),
        html.Div(className="step-list", id="loader-steps", children=[
            html.Div(className="step active", children=[html.Span("›", className="step-icon"), html.Span("Initializing council")]),
            html.Div(className="step",        children=[html.Span("·", className="step-icon"), html.Span("Parsing documents")]),
            html.Div(className="step",        children=[html.Span("·", className="step-icon"), html.Span("Running parallel analysis")]),
            html.Div(className="step",        children=[html.Span("·", className="step-icon"), html.Span("Synthesizing findings")]),
            html.Div(className="step",        children=[html.Span("·", className="step-icon"), html.Span("Generating report")]),
        ]),
        html.Div(className="prog-track", children=[
            html.Div(className="prog-bar", id="loader-bar", style={"width": "0%"}),
        ]),
    ]),

    # Top bar
    html.Div(className="topbar", children=[
        html.Div(className="brand", children=[
            html.Div("VK", className="brand-icon"),
            html.Span("Verdikt", className="brand-name"),
            html.Div(className="brand-pipe"),
            html.Span("M&A Due Diligence · AI", className="brand-sub"),
        ]),
        html.Div(style={"display": "flex", "alignItems": "center", "gap": "10px"}, children=[
            html.Div(id="sys-badge", className="sys-badge", style={"color": "#4caf7d"}, children=[
                html.Div(className="sys-dot", style={"background": "#4caf7d"}),
                "System Ready",
            ]),
            html.Button("☀ Light", id="btn-theme", n_clicks=0, className="theme-toggle"),
        ]),
    ]),

    # Tab bar
    html.Div(className="tabbar", children=[
        html.Button("01 / Due Diligence",     id="tab-dd",      n_clicks=0, className="tab-btn active"),
        html.Button("02 / Talk to Docs",      id="tab-chat",    n_clicks=0, className="tab-btn"),
        html.Button("03 / Council Breakdown", id="tab-council", n_clicks=0, className="tab-btn"),
        html.Button("04 / Market News",       id="tab-news",    n_clicks=0, className="tab-btn"),
    ]),

    # Pane container
    html.Div(style={"padding": "16px 22px", "background": "var(--bg-base)", "minHeight": "60vh"}, children=[
        html.Div(id="pane-dd",      style={"display": "block"}, children=[dd_static_content()]),
        html.Div(id="pane-chat",    style={"display": "none"},  children=[chat_pane_content()]),
        html.Div(id="pane-council", style={"display": "none"},  children=[council_pane_content()]),
        html.Div(id="pane-news",    style={"display": "none"},  children=[news_pane_content()]),
    ]),

    # Stores
    dcc.Store(id="store-theme",        data="dark"),
    dcc.Store(id="store-news",         data=[]),
    dcc.Store(id="store-findings",     data=None),
    dcc.Store(id="store-chat-pending", data=None),
    dcc.Store(id="store-report",       data=None),
    dcc.Store(id="store-company",      data=None),
    dcc.Store(id="store-files",        data=[]),
    dcc.Store(id="store-filenames",    data=[]),
    dcc.Store(id="store-filesizes",    data=[]),
    dcc.Store(id="store-chat",         data=[]),
    dcc.Store(id="store-active-agent", data="financial"),
    # Background job: {"job_id": str, "status": "running"|"done"|"error"}
    dcc.Store(id="store-job",          data=None),
    # Polls the background job registry every second; disabled when idle
    dcc.Interval(id="interval-poll", interval=1000, n_intervals=0, disabled=True),
])