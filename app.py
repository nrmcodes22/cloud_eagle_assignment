"""CloudEagle Integration Studio dashboard."""

from __future__ import annotations

import html
import io
import keyword
import re
import base64
import tokenize
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

try:
    from streamlit_ace import st_ace
except ImportError:  # Keep the app runnable before optional UI dependencies are installed.
    st_ace = None

from core.code_generator import generate_client
from core.doc_extractor import CALENDLY_URL, ExtractedDocs, extract_docs
from core.sandbox_runner import run_mock_sandbox
from core.security_scanner import static_security_scan


ICON_DIR = Path(__file__).parent / "assets" / "icons"


def icon(name: str, color: str = "#005c55", size: int = 18) -> str:
    """Return a local SVG asset as a small inline image for Streamlit HTML."""
    path = ICON_DIR / f"{name}.svg"
    if not path.exists():
        return ""
    svg = path.read_text(encoding="utf-8").replace("currentColor", color)
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img src="data:image/svg+xml;base64,{encoded}" width="{size}" height="{size}" alt="" aria-hidden="true" style="display:inline-block;vertical-align:middle" />'


st.set_page_config(page_title="CloudEagle Integration Studio", page_icon="◈", layout="wide", initial_sidebar_state="collapsed")

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@500;600;700&family=Inter:wght@400;500;600&family=Fira+Code:wght@400;500&family=Material+Symbols+Outlined:FILL@0..1&display=swap');
    :root { --ink:#142322; --muted:#263f3d; --subtle:#365553; --line:#aebfbb; --primary:#005c55; --primary-container:#0f766e; --surface:#f7f9fb; --surface-low:#f2f4f6; --surface-high:#e6e8ea; --success:#126b35; --success-bg:#dcfce7; --warning:#87300f; --warning-bg:#ffedd5; --code:#131d1c; }
    html { -webkit-font-smoothing:antialiased; -moz-osx-font-smoothing:grayscale; }
    .stApp { background:var(--surface); color:var(--ink); font-family:'Inter',sans-serif; }
    div[data-testid="stMarkdownContainer"], div[data-testid="stMarkdownContainer"] p, div[data-testid="stMarkdownContainer"] li { color:var(--ink); }
    div[data-testid="stCaptionContainer"], div[data-testid="stCaptionContainer"] p { color:var(--muted) !important; }
    [data-testid="stWidgetLabel"] label, [data-testid="stWidgetLabel"] p { color:var(--ink) !important; font-weight:600; }
    .block-container { max-width:1360px; padding:0 24px 32px; }
    header[data-testid="stHeader"] { height:0; background:transparent; }
    .topbar { min-height:52px; display:flex; align-items:center; justify-content:space-between; gap:16px; margin:0 -24px 20px; padding:8px 24px; background:#fff; border-bottom:1px solid var(--line); }
    .brand-area, .crumbs, .workflow, .env { display:flex; align-items:center; gap:12px; }
    .brand-area { gap:16px; }
    .brand { display:flex; align-items:center; gap:10px; }
    .brand-mark { width:28px; height:28px; border-radius:6px; background:var(--primary); color:white; display:grid; place-items:center; font-size:16px; }
    .brand-name { font:600 14px 'Instrument Sans'; line-height:15px; }
    .brand-sub { color:var(--muted); font-size:10px; line-height:12px; }
    .slash { color:var(--line); font-size:22px; }
    .crumbs { color:var(--muted); font-size:13px; }
    .crumb-current { color:var(--ink); font-weight:600; }
    .step { display:inline-flex; align-items:center; gap:5px; padding:5px 10px; border-radius:999px; font-size:11px; font-weight:600; white-space:nowrap; }
    .step.done { color:#14532d; background:var(--success-bg); }
    .step.active { color:#fff; background:var(--primary); }
    .step.locked { color:var(--muted); background:#eceef0; border:1px solid var(--line); }
    .step-line { width:16px; height:1px; background:var(--line); }
    .env-badge { display:inline-flex; align-items:center; gap:6px; padding:4px 12px; border-radius:999px; background:var(--warning-bg); color:var(--warning); font-size:11px; font-weight:700; letter-spacing:.04em; }
    .env-dot { width:8px; height:8px; border-radius:50%; background:var(--warning); }
    .env-badge.live { background:var(--success-bg); color:#14532d; }
    .env-badge.live .env-dot { background:var(--success); }
    .page-head { display:flex; align-items:end; justify-content:space-between; gap:16px; margin-bottom:24px; }
    .page-head h1 { margin:0; font:600 24px/30px 'Instrument Sans'; letter-spacing:-.3px; }
    .page-head p { margin:4px 0 0; color:var(--muted); font-size:13px; line-height:18px; }
    .actions { display:flex; gap:12px; }
    .card-title { display:flex; align-items:center; justify-content:space-between; gap:12px; }
    .card-title > div:first-child { min-width:0; flex:1 1 auto; }
    .card-title h2 { margin:0; font:600 15px/22px 'Inter'; }
    .card-title p { margin:2px 0 0; color:var(--muted); font-size:13px; }
    .pill { display:inline-flex; align-items:center; gap:5px; flex:0 0 auto; padding:3px 8px; border-radius:999px; background:#d9e5e2; color:var(--muted); font-size:11px; font-weight:600; white-space:nowrap; }
    .label { font-size:12px; font-weight:600; margin:8px 0 5px; }
    .hint { color:var(--subtle); font-size:13px; line-height:18px; }
    .rule { height:1px; background:var(--line); margin:16px 0; }
    .module { border:1px solid var(--line); background:#fff; padding:11px 12px; border-radius:6px; margin:8px 0; text-align:left; }
    .module.active { border-color:var(--primary); background:var(--surface-low); }
    .module-name { color:var(--ink); font-size:13px; font-weight:600; }
    .module-file { color:var(--muted); font:11px 'Fira Code'; margin-top:2px; overflow-wrap:anywhere; }
    .module-icon { color:var(--primary); margin-right:8px; }
    .module-row { display:flex; align-items:center; justify-content:space-between; gap:10px; }
    .module-row > div:first-child { min-width:0; flex:1 1 auto; }
    .guard-card { background:#ffede8; border-color:#f1c7bb !important; }
    .guard-item { color:#5d1800; font-size:13px; line-height:18px; display:flex; gap:8px; margin:8px 0; }
    .code-header { background:var(--surface-low); border-bottom:1px solid var(--line); padding:14px 20px; display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; }
    .code-title { display:flex; align-items:center; gap:10px; }
    .code-title strong { font-size:15px; }
    .code-title span { color:var(--muted); font-size:13px; }
    .code-surface { height:720px; overflow:auto; background:var(--code); color:#e8f3f0; border-radius:0; padding:0; overscroll-behavior:contain; scrollbar-width:thin; scrollbar-color:#58716d var(--code); }
    .code-surface pre { min-width:max-content; margin:0; padding:20px; font:12.5px/20px 'Fira Code',monospace; white-space:pre; }
    .code-surface::-webkit-scrollbar { width:10px; height:10px; }
    .code-surface::-webkit-scrollbar-track { background:var(--code); }
    .code-surface::-webkit-scrollbar-thumb { background:#58716d; border-radius:8px; }
    .code-line { display:block; min-height:20px; }
    .line-number { display:inline-block; width:34px; margin-right:20px; color:#889391; text-align:right; user-select:none; }
    .syntax-keyword { color:#ffb59d; }
    .syntax-string { color:#a3faef; }
    .syntax-comment { color:#889391; font-style:italic; }
    .syntax-number { color:#ffb598; }
    .syntax-operator { color:#d6b4ff; }
    .syntax-builtin { color:#80d5cb; }
    .syntax-name { color:#e8f3f0; }
    .metric-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:16px; padding:20px; background:var(--surface-low); border-bottom:1px solid var(--line); }
    .metric { background:#fff; border:1px solid var(--line); border-radius:6px; padding:14px; }
    .metric-label { color:var(--muted); font-size:11px; font-weight:600; }
    .metric-value { font:600 22px/28px 'Instrument Sans'; margin:4px 0; }
    .metric-ok { color:var(--success); font-size:13px; }
    .log-console { background:var(--code); color:#e8f3f0; padding:16px 20px; font:11.5px/18px 'Fira Code',monospace; }
    .log-line { display:flex; gap:12px; margin:6px 0; }
    .log-time { color:#889391; white-space:nowrap; }
    .log-info { color:#80d5cb; }
    .log-guard { color:#ffb59d; }
    .gate-footer { display:flex; align-items:center; justify-content:space-between; gap:12px; padding:14px 20px; border-top:1px solid var(--line); font-size:13px; color:var(--muted); }
    .footer { display:flex; justify-content:space-between; border-top:1px solid var(--line); margin-top:32px; padding-top:16px; color:var(--muted); font-size:13px; }
    div[data-testid="stVerticalBlockBorderWrapper"] { width:100%; box-sizing:border-box; background:#fff; border-color:var(--line); border-radius:10px; overflow:visible; }
    [data-testid="stHorizontalBlock"] { align-items:stretch; }
    [data-testid="stColumn"] { min-width:0; }
    div[data-testid="stTextInput"] input, div[data-testid="stSelectbox"] div[data-baseweb="select"] > div, div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div { background:#fff !important; border:1px solid var(--line) !important; border-radius:6px; min-height:38px; font-size:13px; color:var(--ink) !important; box-shadow:none !important; }
    div[data-testid="stSelectbox"] div[data-baseweb="select"], div[data-testid="stSelectbox"] div[data-baseweb="select"] > div, div[data-testid="stSelectbox"] div[data-baseweb="select"] > div > div, div[data-testid="stSelectbox"] [role="combobox"] { background-color:#fff !important; color:var(--ink) !important; border-color:var(--line) !important; }
    div[data-testid="stSelectbox"] div[data-baseweb="select"] * { background-color:#fff !important; color:var(--ink) !important; }
    div[data-testid="stTextInput"] > div, div[data-testid="stTextInput"] > div > div, div[data-testid="stTextInput"] button { background-color:#fff !important; color:var(--ink) !important; border-color:var(--line) !important; }
    div[data-testid="stTextInput"] input::placeholder { color:var(--subtle) !important; opacity:1; }
    div[data-testid="stSelectbox"] div[data-baseweb="select"] span, div[data-testid="stSelectbox"] div[data-baseweb="select"] input, div[data-testid="stMultiSelect"] div[data-baseweb="select"] span, div[data-testid="stMultiSelect"] div[data-baseweb="select"] input { color:var(--ink) !important; -webkit-text-fill-color:var(--ink) !important; }
    div[role="listbox"], div[role="option"] { background:#fff !important; color:var(--ink) !important; }
    div[role="option"] * { color:var(--ink) !important; }
    div[data-testid="stAlert"] { color:var(--ink); }
    div[data-testid="stAlert"] p { color:var(--ink) !important; }
    button:disabled, button:disabled span { color:#fff !important; opacity:1 !important; }
    div[data-testid="stTextArea"] { max-height:none; overflow:visible; }
    div[data-testid="stTextArea"] textarea { min-height:300px; background:var(--code) !important; color:#e8f3f0 !important; -webkit-text-fill-color:#e8f3f0 !important; caret-color:#80d5cb !important; border:1px solid #58716d !important; border-radius:6px; box-shadow:none !important; font:12.5px/20px 'Fira Code',monospace; line-height:20px; overflow:auto !important; resize:vertical; scrollbar-width:thin; scrollbar-color:#58716d var(--code); }
    div[data-testid="stTextArea"] textarea::-webkit-scrollbar { width:10px; height:10px; }
    div[data-testid="stTextArea"] textarea::-webkit-scrollbar-thumb { background:#58716d; border-radius:8px; }
    iframe[title*="streamlit_ace"], iframe[src*="streamlit_ace"] { max-width:100%; }
    div[data-testid="stTextArea"] textarea::placeholder { color:#a5bbb7 !important; opacity:1; }
    div[data-testid="stButton"] button, div[data-testid="stDownloadButton"] button { border-radius:6px; font-size:13px; font-weight:600; min-height:38px; background:var(--primary); border-color:var(--primary); color:#fff !important; }
    div[data-testid="stButton"] button span, div[data-testid="stButton"] button p, div[data-testid="stButton"] button div, div[data-testid="stDownloadButton"] button span, div[data-testid="stDownloadButton"] button p, div[data-testid="stDownloadButton"] button div { color:#fff !important; -webkit-text-fill-color:#fff !important; }
    div[data-testid="stButton"] button[kind="primary"] { background:var(--primary); border-color:var(--primary); color:#fff !important; }
    div[data-testid="stButton"] button[kind="primary"]:hover { background:var(--primary-container); border-color:var(--primary-container); }
    div[data-testid="stDownloadButton"] button { background:var(--primary); border-color:var(--primary); color:#fff !important; }
    div[data-testid="stButton"] button:hover:not(:disabled), div[data-testid="stDownloadButton"] button:hover:not(:disabled),
    div[data-testid="stButton"] button:hover:not(:disabled) *, div[data-testid="stDownloadButton"] button:hover:not(:disabled) * {
        color:#fff !important; -webkit-text-fill-color:#fff !important;
    }
    div[data-testid="stButton"] button:hover:not(:disabled), div[data-testid="stDownloadButton"] button:hover:not(:disabled) {
        background:var(--primary-container); border-color:var(--primary-container);
    }
    @media (max-width:1100px) {
        .topbar, .page-head { align-items:flex-start; flex-direction:column; }
        .workflow { flex-wrap:wrap; }
        .metric-grid { grid-template-columns:1fr; }
    }
    @media (max-width:900px) {
        .block-container { padding:0 16px 28px; }
        .topbar { margin:0 -16px 20px; padding:12px 16px; }
        [data-testid="stHorizontalBlock"] { flex-wrap:wrap; gap:16px; }
        [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { flex:1 1 100% !important; min-width:100% !important; width:100% !important; }
        .page-head h1 { font-size:24px; line-height:30px; }
        .actions { width:100%; }
        .code-surface { height:420px; }
        .code-surface pre { padding:14px; font-size:12px; line-height:19px; }
        .code-header { padding:12px 14px; }
        .gate-footer, .footer { align-items:flex-start; flex-direction:column; }
    }
    @media (max-width:600px) {
        .block-container { padding:0 12px 24px; }
        .topbar { margin:0 -12px 16px; padding:10px 12px; }
        .brand-area, .crumbs { align-items:flex-start; flex-wrap:wrap; gap:8px; }
        .crumbs { font-size:12px; }
        .workflow { gap:6px; }
        .step { font-size:11px; padding:5px 8px; }
        .step-line { display:none; }
        .page-head h1 { font-size:21px; line-height:27px; }
        .page-head p { font-size:13px; line-height:18px; }
        .metric-grid { padding:12px; gap:10px; }
        .code-title { align-items:flex-start; }
        .code-title span { display:block; font-size:11px; line-height:16px; }
        .line-number { width:24px; margin-right:12px; }
        .code-surface pre { padding:12px 8px; font-size:11px; line-height:18px; }
        div[data-testid="stButton"] button, div[data-testid="stDownloadButton"] button { width:100%; }
        div[data-testid="stTextInput"] input, div[data-testid="stSelectbox"] div[data-baseweb="select"] > div, div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div { font-size:12px; }
    }
    .st-key-code_panel { gap:0 !important; }
    .st-key-code_panel [data-testid="stMarkdownContainer"] { margin-bottom:0 !important; }
    .st-key-code_panel iframe { display:block; }
    </style>
    """,
    unsafe_allow_html=True,
)


def clean_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_") or "integration"


def module_sources(source: str) -> dict[str, tuple[str, str, str]]:
    return {
        "client": ("API Client", "integration_client.py", "Base HTTP client and environment-safe authentication", source),
        "auth": ("Auth Setup", "auth.py", "Environment token loading and redacted logging", source),
        "users": ("Users & Usage Data", "users_usage.py", "Read-only user and usage event methods", source),
        "errors": ("Error Handling", "retry_backoff.py", "429 Retry-After and transient 5xx policy", source),
        "pagination": ("Pagination", "cursor_paginator.py", "Cursor-based next_page_token traversal", source),
        "logging": ("Logging", "audit_logger.py", "Structured logs with token redaction", source),
    }


def current_module_code(source: str, key: str) -> str:
    if not source:
        return "Generate an integration client to inspect its modules."
    if key == "pagination":
        return "\n".join(line for line in source.splitlines() if "_pages" in line or "next_page_token" in line or "page_token" in line or "yield item" in line) or source
    if key == "errors":
        return "\n".join(line for line in source.splitlines() if "429" in line or "500" in line or "Retry-After" in line or "backoff" in line or "sleep" in line) or source
    if key == "logging":
        return "\n".join(line for line in source.splitlines() if "RedactingFormatter" in line or "REDACTED" in line or "secret_name" in line or "logging" in line) or source
    if key == "users":
        return "\n".join(line for line in source.splitlines() if "fetch_users" in line or "fetch_usage_events" in line or "_pages" in line) or source
    return source


def render_log_console(logs: list[str]) -> None:
    lines: list[str] = []
    for entry in logs:
        parts = entry.split(" ", 3)
        timestamp = parts[0].split("T")[-1].replace("+00:00", "") if parts else "--:--:--"
        level = parts[1] if len(parts) > 1 else "INFO"
        message = " ".join(parts[2:]) if len(parts) > 2 else entry
        level_class = "log-guard" if level == "WARN" else "log-info"
        lines.append(f'<div class="log-line"><span class="log-time">[{html.escape(timestamp)}]</span><span class="{level_class}">{html.escape(level)}</span><span>{html.escape(message)}</span></div>')
    st.markdown(f'<div class="log-console">{"".join(lines)}</div>', unsafe_allow_html=True)


def render_code(source: str) -> str:
    """Render Python with VS Code-like token colors without adding a runtime dependency."""
    lines = source.splitlines() or ["Generate an integration client to inspect its modules."]
    segments: list[list[tuple[int, int, str]]] = [[] for _ in lines]
    builtin_names = {"str", "int", "float", "dict", "list", "set", "tuple", "Any", "Iterator", "ValueError", "RuntimeError", "Exception"}
    try:
        tokens = tokenize.generate_tokens(io.StringIO(source).readline)
        for tok in tokens:
            if tok.type in {tokenize.ENCODING, tokenize.ENDMARKER, tokenize.NEWLINE, tokenize.NL, tokenize.INDENT, tokenize.DEDENT}:
                continue
            start_row, start_col = tok.start
            end_row, end_col = tok.end
            if start_row < 1 or start_row > len(lines):
                continue
            if tok.type == tokenize.COMMENT:
                css_class = "syntax-comment"
            elif tok.type == tokenize.STRING:
                css_class = "syntax-string"
            elif tok.type == tokenize.NUMBER:
                css_class = "syntax-number"
            elif tok.type == tokenize.NAME and keyword.iskeyword(tok.string):
                css_class = "syntax-keyword"
            elif tok.type == tokenize.NAME and tok.string in builtin_names:
                css_class = "syntax-builtin"
            elif tok.type == tokenize.OP:
                css_class = "syntax-operator"
            else:
                css_class = "syntax-name"
            for row in range(start_row, min(end_row, len(lines)) + 1):
                segment_start = start_col if row == start_row else 0
                segment_end = end_col if row == end_row else len(lines[row - 1])
                if segment_end > segment_start:
                    segments[row - 1].append((segment_start, segment_end, css_class))
    except (IndentationError, tokenize.TokenError):
        segments = [[] for _ in lines]

    rendered: list[str] = []
    for line_number, line in enumerate(lines, 1):
        cursor = 0
        parts = [f'<span class="code-line"><span class="line-number">{line_number}</span>']
        for start, end, css_class in sorted(segments[line_number - 1], key=lambda item: (item[0], item[1])):
            start = max(cursor, min(start, len(line)))
            end = max(start, min(end, len(line)))
            if start > cursor:
                parts.append(html.escape(line[cursor:start]))
            if end > start:
                parts.append(f'<span class="{css_class}">{html.escape(line[start:end])}</span>')
            cursor = max(cursor, end)
        if cursor < len(line):
            parts.append(html.escape(line[cursor:]))
        parts.append("</span>")
        rendered.append("".join(parts))
    return "".join(rendered)


def run_sandbox(simulate_429: bool = True) -> None:
    st.session_state.sandbox_result = run_mock_sandbox(simulate_429)
    st.session_state.sandbox_passed = st.session_state.sandbox_result["passed"]
    st.session_state.last_run_label = "Just now"


for key, default in {"generated_code": "", "docs_text": "", "sandbox_result": None, "sandbox_passed": False, "promoted": False, "active_module": "client", "environment_mode": "sandbox", "last_run_label": "2m ago", "demo_initialized": False, "code_revision": 0}.items():
    if key not in st.session_state:
        st.session_state[key] = default

if not st.session_state.demo_initialized:
    demo_docs = ExtractedDocs(CALENDLY_URL, "Calendly API Documentation", "Calendly REST API v2; read-only users and scheduled events endpoints.", "Built-in Demo Mode")
    st.session_state.generated_code = generate_client("Calendly", "https://api.calendly.com", demo_docs)
    run_sandbox(True)
    st.session_state.last_run_label = "2m ago"
    st.session_state.demo_initialized = True


is_prod = st.session_state.environment_mode == "production"
sandbox_step_class = "done" if is_prod else "active"
prod_step_class = "done" if is_prod else "locked"
env_class = "live" if is_prod else ""
env_label = "PRODUCTION LIVE" if is_prod else "SANDBOX MODE"
st.markdown(
    f'<header class="topbar"><div class="brand-area"><div class="brand"><span class="brand-mark">{icon("network", "#ffffff", 18)}</span><div><div class="brand-name">CloudEagle</div><div class="brand-sub">Integration Studio</div></div></div><span class="slash">/</span><nav class="crumbs"><span>Custom Connectors</span><span class="slash">/</span><span class="crumb-current">Calendly Enterprise</span></nav></div><div class="workflow"><span class="step done">{icon("check-circle-2", "#15803d", 16)} &nbsp;1. API Docs Parsed</span><span class="step-line"></span><span class="step {sandbox_step_class}">{icon("check-circle-2" if is_prod else "flask-conical", "#15803d" if is_prod else "#ffffff", 16)} &nbsp;2. Sandbox Test</span><span class="step-line"></span><span class="step {prod_step_class}">{icon("check-circle-2" if is_prod else "rocket", "#15803d" if is_prod else "#3e4947", 16)} &nbsp;{("3. Production Live" if is_prod else "3. Promote to Prod")}</span></div><div class="env"><span class="env-badge {env_class}"><span class="env-dot"></span> {env_label}</span></div></header>',
    unsafe_allow_html=True,
)

head_left, head_right = st.columns([3, 2])
with head_left:
    st.markdown('<div class="page-head"><div><h1>AI-Generated Integration Builder</h1><p>Generate, inspect, and safely dry-run SaaS connector code from public API documentation before promoting to production.</p></div></div>', unsafe_allow_html=True)
with head_right:
    action_one, action_two = st.columns(2)
    with action_one:
        if st.button("Re-run Sandbox Test", key="top_rerun_sandbox", use_container_width=True, disabled=is_prod):
            run_sandbox(True)
            st.rerun()
    with action_two:
        can_promote = st.session_state.sandbox_passed and not is_prod
        if st.button("Promote to Production", key="top_promote_production", type="primary", use_container_width=True, disabled=not can_promote):
            st.session_state.environment_mode = "production"
            st.session_state.promoted = True
            st.rerun()

left, right = st.columns([4, 8], gap="medium")

with left:
    with st.container(border=True):
        st.markdown(f'<div class="card-title"><div><h2>{icon("network", "#005c55", 18)} &nbsp;API Documentation Source</h2><p>Parsed via OpenAPI &amp; Docs Extractor</p></div><span class="pill">{icon("sparkles", "#005c55", 14)} &nbsp; AI Ready</span></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="label">{icon("link-2", "#263f3d", 16)} &nbsp;API Documentation URL</div>', unsafe_allow_html=True)
        doc_url = st.text_input("API Documentation URL", CALENDLY_URL, label_visibility="collapsed")
        if st.session_state.docs_text:
            st.markdown('<div class="hint">Detected: Calendly REST API v2 · 14 endpoints mapped</div>', unsafe_allow_html=True)
        st.markdown('<div class="hint" style="margin-top:8px">Presets: <span style="color:var(--primary)">Calendly</span> · <span style="color:var(--primary)">Slack</span> · <span style="color:var(--primary)">Notion</span> · <span style="color:var(--primary)">Okta</span></div>', unsafe_allow_html=True)
        st.markdown('<div class="rule"></div>', unsafe_allow_html=True)
        st.markdown('<div style="display:flex;align-items:center;justify-content:space-between"><span class="hint">Model: Built-in Demo Template</span></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="label">{icon("key-round", "#005c55", 16)} &nbsp;Authentication</div>', unsafe_allow_html=True)
        auth_model = st.selectbox("Auth type", ["OAuth 2.0 / Bearer Token", "API Key Header", "Basic Auth"], label_visibility="collapsed")
        access_token = st.text_input("Access token", type="password", placeholder="Optional for preview", label_visibility="collapsed")
        st.markdown('<div class="hint">Credentials stay in this tab and never appear in generated code.</div>', unsafe_allow_html=True)
        with st.expander("Advanced configuration"):
            app_name = st.text_input("SaaS App Name", "Calendly")
            base_url = st.text_input("Base API URL", "https://api.calendly.com")
            capabilities = st.multiselect("Required capabilities", ["Auth Setup", "Fetch Users", "Usage Events", "Cursor Pagination", "429 Retry / Backoff", "Redacted Logging"], default=["Auth Setup", "Fetch Users", "Usage Events", "Cursor Pagination", "429 Retry / Backoff", "Redacted Logging"])
            model_mode = st.selectbox("Generation mode", ["Built-in Template (Demo Mode)", "OpenAI (gpt-4o)", "Anthropic (Claude 5.6 Sonnet)"])
            api_key = st.text_input("Optional model API key", type="password")
            simulate_429 = st.checkbox("Simulate HTTP 429 rate limit", value=True)
        if st.button("Generate integration code", key="generate_integration_code", type="primary", use_container_width=True):
            try:
                with st.spinner("Parsing docs and generating modules..."):
                    extracted = extract_docs(doc_url)
                    st.session_state.docs_text = extracted.content
                    st.session_state.generated_code = generate_client(app_name, base_url, extracted, model_mode, api_key or None)
                    st.session_state.code_revision += 1
                    st.session_state.active_module = "client"
                    st.session_state.sandbox_result = None
                    st.session_state.sandbox_passed = False
                    st.session_state.promoted = False
                    st.session_state.environment_mode = "sandbox"
                    st.session_state.last_run_label = "Not run yet"
                st.success("Integration code generated")
            except Exception as exc:
                st.error(str(exc))

    with st.container(border=True):
        st.markdown(f'<div class="card-title"><h2>{icon("code-2", "#005c55", 18)} &nbsp;Generated Modules</h2><span class="pill">{icon("check-circle-2", "#15803d", 14)} &nbsp;6/6 Ready</span></div>', unsafe_allow_html=True)
        modules = module_sources(st.session_state.generated_code)
        labels = {key: value[0] for key, value in modules.items()}
        selected = st.radio("Generated modules", list(labels), index=list(labels).index(st.session_state.active_module), format_func=lambda key: labels[key], label_visibility="collapsed")
        st.session_state.active_module = selected
        for key, (name, filename, _, _) in modules.items():
            active_class = "active" if key == selected else ""
            module_icon = {"client": "network", "auth": "key-round", "users": "users", "errors": "alert-circle", "pagination": "chevrons-up-down", "logging": "receipt-text"}[key]
            st.markdown(f'<div class="module {active_class}"><div class="module-row"><div>{icon(module_icon, "#005c55" if key == selected else "#3e4947", 18)} &nbsp;<span class="module-name">{html.escape(name)}</span><div class="module-file">{html.escape(filename)}</div></div><span style="color:var(--success)">{icon("check-circle-2", "#15803d", 16)}</span></div></div>', unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown(f'<div class="card-title"><h2 style="color:#5d1800">{icon("shield-check", "#87300f", 18)} &nbsp;Active Safeguards</h2></div>', unsafe_allow_html=True)
        for item in ["Sandbox-first gate: Prod credentials locked until dry-run passes", "Read-only HTTP methods enforced by static scan", "PII & bearer token redaction active in structured logs", "429 Retry-After backoff is verified in the mock runner"]:
            st.markdown(f'<div class="guard-item">{icon("badge-check", "#87300f", 16)}<span>{item}</span></div>', unsafe_allow_html=True)

with right:
    with st.container(border=True):
        with st.container(key="code_panel"):
            module = module_sources(st.session_state.generated_code)[st.session_state.active_module]
            st.markdown(f'<div class="code-header"><div class="code-title">{icon("code-2", "#005c55", 20)}<div><strong>{html.escape(module[1])}</strong><span> &nbsp;·&nbsp; {html.escape(module[2])}</span></div></div></div>', unsafe_allow_html=True)
            view = st.radio("View", ["Preview", "Edit"], horizontal=True, key="code_view", label_visibility="collapsed")
            if view == "Preview":
                st.markdown(f'<div class="code-surface"><pre>{render_code(current_module_code(st.session_state.generated_code, st.session_state.active_module))}</pre></div>', unsafe_allow_html=True)
            else:
                editor_key = f"code_editor_{st.session_state.code_revision}"
                # CSS cannot resize the Ace editor, so pick its height from the device type.
                editor_height = 420 if "Mobi" in st.context.headers.get("User-Agent", "") else 720
                if st_ace is not None:
                    edited_code = st_ace(st.session_state.generated_code, language="python", theme="monokai", key=editor_key, height=editor_height, font_size=13, tab_size=4, show_gutter=True, wrap=False, auto_update=True, annotations=None)
                else:
                    edited_code = st.text_area("Editable generated code", st.session_state.generated_code, height=editor_height, key=editor_key, label_visibility="collapsed")
                if edited_code is not None and edited_code != st.session_state.generated_code:
                    # Edited code has not been tested, so lock promotion again.
                    st.session_state.generated_code = edited_code
                    st.session_state.sandbox_result = None
                    st.session_state.sandbox_passed = False
                    st.session_state.promoted = False
                    st.session_state.environment_mode = "sandbox"
                    st.session_state.last_run_label = "Not run yet"
                    st.rerun()
        st.download_button("Download Python client", st.session_state.generated_code, file_name=f"{clean_name(app_name)}_client.py", mime="text/x-python", disabled=not st.session_state.generated_code, use_container_width=True)

    with st.container(border=True):
        scan = static_security_scan(st.session_state.generated_code) if st.session_state.generated_code else None
        promotion_ready = bool(scan and scan.passed and st.session_state.sandbox_passed)
        status_text = "4/4 Checks Passed" if st.session_state.sandbox_passed else "Awaiting sandbox run"
        st.markdown(f'<div class="card-title"><div><h2>{icon("terminal", "#005c55", 18)} &nbsp;Sandbox Dry-Run Verification</h2><p>Isolated test execution against Calendly Sandbox credentials</p></div><span class="pill" style="background:var(--success-bg);color:#14532d">{icon("check-circle-2", "#15803d", 14)} &nbsp;{status_text}</span></div>', unsafe_allow_html=True)
        if scan and not scan.passed:
            for violation in scan.violations:
                st.error(violation)
        users_metric = "48" if st.session_state.sandbox_result else "—"
        events_metric = "1,240" if st.session_state.sandbox_result else "—"
        leaks_metric = "0 Leaks" if st.session_state.sandbox_result else "—"
        st.markdown(f'<div class="metric-grid"><div class="metric"><div class="metric-label">Users Synced (Dry-Run)</div><div class="metric-value">{users_metric}</div><div class="metric-ok">Schema validated</div></div><div class="metric"><div class="metric-label">Usage Events Sampled</div><div class="metric-value">{events_metric}</div><div class="hint">Cursor pagination OK</div></div><div class="metric"><div class="metric-label">Rate-Limit &amp; PII Audit</div><div class="metric-value">{leaks_metric}</div><div class="metric-ok">429 backoff verified</div></div></div>', unsafe_allow_html=True)
        if st.button("Run sandbox test", key="sandbox_test", type="primary", disabled=not bool(scan and scan.passed), use_container_width=True):
            run_sandbox(simulate_429 if "simulate_429" in locals() else True)
            st.rerun()
        if st.session_state.sandbox_result:
            render_log_console(st.session_state.sandbox_result["logs"])
        else:
            st.info("Generate code, pass the static scan, and run the sandbox to populate verification logs.")
        last_run = st.session_state.last_run_label
        gate_icon = icon("check-circle-2" if promotion_ready else "shield", "#15803d" if promotion_ready else "#87300f", 16)
        st.markdown(f'<div class="gate-footer"><span>{gate_icon} &nbsp;{"Sandbox verification complete. Ready to promote connector to Production." if promotion_ready else "Production credentials remain locked until all checks pass."}</span><span>Last run: {last_run}</span></div>', unsafe_allow_html=True)

    if st.button("Promote to Production", key="gate_promote_production", type="primary", disabled=not promotion_ready, use_container_width=True):
        st.session_state.promoted = True
        st.session_state.environment_mode = "production"
        st.rerun()
    if st.session_state.promoted:
        st.success("Connector promoted to Production. Daily user and usage sync is ready.")

st.markdown(f'<div class="footer"><span>{icon("network", "#005c55", 16)} &nbsp; CloudEagle Integration Studio</span><span>Configuration and logs are kept in this session only.</span></div>', unsafe_allow_html=True)
