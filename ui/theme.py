"""StratSure look: Synchrony yellow (#fbc600) and black, with a clean data-grid style for tables."""
from html import escape

YELLOW = "#fbc600"

# Icons (inline SVG, stroke = currentColor)
ICON_TABLE = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">'
              '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 9v12"/></svg>')
ICON_CHECK = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">'
              '<path d="M9 11l3 3 8-8"/><path d="M20 12v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h9"/></svg>')
ICON_BOOK = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">'
             '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 21V5M8 7h7M8 11h7"/></svg>')
ICON_HELP = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">'
             '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6V14"/>'
             '<path d="M12 17h.01"/></svg>')

_CLOUD_SVG = (
    "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='%234a6b8a' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'>"
    "<path d='M7 18a4.5 4.5 0 0 1-.7-8.95A6 6 0 0 1 17.8 8.5 4 4 0 0 1 17 18'/>"
    "<path d='M12 12v8M8.8 15.2 12 12l3.2 3.2'/></svg>"
)

CSS = f"""
<style>
:root {{
  --ss-yellow: {YELLOW}; --ss-ink: #1f2328; --ss-sub: #57606a; --ss-faint: #8c959f;
  --ss-line: #e3e6ea; --ss-line-soft: #eef0f2; --ss-bg: #f6f7f9; --ss-head: #f6f8fa;
  --ss-e: #c62828; --ss-w: #d99a00; --ss-i: #2f6db5; --ss-ok: #2e7d32;
}}
/* --- Streamlit chrome off ------------------------------------------------- */
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], #MainMenu, footer {{ display: none !important; }}
.stApp {{ background: var(--ss-bg); }}
[data-testid="stMainBlockContainer"] {{ max-width: 1120px; padding: 0 24px 48px; }}
html, body, .stApp, [data-testid="stMain"] {{ overflow-x: hidden; }}
.stApp, .stApp p, .stApp td, .stApp th {{ color: var(--ss-ink); }}

/* --- Header bar (full width) ----------------------------------------------- */
.st-key-ss-header {{ position: relative; isolation: isolate; padding: 12px 0; margin-bottom: 26px; }}
.st-key-ss-header::before {{
  content: ""; position: absolute; z-index: -1; top: 0; bottom: 0; left: 50%; width: 100vw;
  transform: translateX(-50%); background: #000; border-bottom: 3px solid var(--ss-yellow);
}}
/* the invisible <style> element must not push the header down */
[data-testid="stElementContainer"]:has(style) {{ display: none; }}
.ss-logo {{ font-weight: 700; font-size: 20px; letter-spacing: .2px; color: #fff; white-space: nowrap; }}
.ss-logo b {{ color: var(--ss-yellow); font-weight: 700; }}
.ss-logo small {{ font-weight: 400; font-size: 12px; color: #9aa0a6; margin-left: 12px; letter-spacing: .3px; }}
.st-key-ss-header [data-testid="stPageLink"] a {{ padding: 4px 2px; margin-left: 18px; border-radius: 0; background: transparent !important; }}
.st-key-ss-header [data-testid="stPageLink"] a p,
.st-key-ss-header [data-testid="stPageLink"] a span {{ color: #c9cdd2 !important; font-weight: 600; font-size: 14px; }}
.st-key-ss-header [data-testid="stPageLink"] a:hover p {{ color: #fff !important; }}
.st-key-ss-header [data-testid="stPageLink"] a *, .st-key-ss-header [data-testid="stPageLink"] a::before,
.st-key-ss-header [data-testid="stPageLink"] a::after {{ border: 0 !important; box-shadow: none !important; background: transparent !important; }}
.st-key-ss-header [data-testid="stPageLink"] a {{ border: 0 !important; outline: none; }}
/* underline as a 2px background bar: an inset box-shadow bleeds at fractional pixel positions */
.st-key-ss-header [class*="st-key-ss-nav-on"] [data-testid="stPageLink"] a {{
  background: linear-gradient(var(--ss-yellow), var(--ss-yellow)) left bottom / 100% 2px no-repeat !important;
}}
[class*="st-key-ss-nav-on"] [data-testid="stPageLink"] a p {{ color: #fff !important; }}

/* --- Section headings ------------------------------------------------------- */
.ss-sect {{ display: flex; gap: 12px; align-items: flex-start; margin: 6px 0 2px; }}
.ss-sect .ss-ic {{ width: 22px; height: 22px; flex: none; margin-top: 2px; color: #1f7a4d; }}
.ss-sect .ss-ic svg {{ width: 22px; height: 22px; display: block; }}
.ss-sect h3 {{ margin: 0; padding: 0; font-size: 17px; font-weight: 600; color: var(--ss-ink); }}
.ss-sect p {{ margin: 3px 0 0; color: var(--ss-sub) !important; font-size: 14px; }}

/* --- Upload box ------------------------------------------------------------- */
[data-testid="stFileUploader"] > label {{ display: none; }}
[data-testid="stFileUploaderDropzone"] {{
  border: 1.5px dashed #9fb3c8; border-radius: 10px; background: #fff;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  padding: 28px 16px 22px; gap: 10px; text-align: center;
}}
[data-testid="stFileUploaderDropzone"]::before {{
  content: "Upload your Excel file"; display: block; padding-top: 38px;
  background: url("{_CLOUD_SVG}") no-repeat top center / 30px 30px;
  font-weight: 600; font-size: 16px; color: var(--ss-ink);
}}
[data-testid="stFileUploaderDropzoneInstructions"] {{ display: none; }}
[data-testid="stFileUploaderDropzone"]::after {{
  content: "Select or drag an .xlsx / .xlsm file here\\AThe file should contain SynApps MS, PD Tree, Trust Index and Decision Table sheets.";
  white-space: pre-line; color: var(--ss-sub); font-size: 13px; line-height: 1.7; order: 1;
}}
[data-testid="stFileUploaderDropzone"] > span {{ order: 2; }}
[data-testid="stFileUploaderDropzone"] button[data-testid="stBaseButton-secondary"] {{ background: #000; border: 0; font-weight: 600; padding: 6px 18px; }}
[data-testid="stFileUploaderDropzone"] button[data-testid="stBaseButton-secondary"],
[data-testid="stFileUploaderDropzone"] button[data-testid="stBaseButton-secondary"] * {{ color: var(--ss-yellow) !important; }}
[data-testid="stFileChip"] {{ border: 1px solid var(--ss-line); border-radius: 8px; background: #fafbfc; }}
[data-testid="stFileChips"] button {{ color: var(--ss-sub); }}
[data-testid="stFileUploaderDropzone"] button[data-testid="stBaseButton-secondary"]:hover {{ background: #222; }}
[data-testid="stFileUploaderFile"] {{ background: #fff; border: 1px solid var(--ss-line); border-radius: 8px; padding: 6px 10px; }}

/* --- Verdict strip ------------------------------------------------------------- */
[class*="st-key-ss-verdict"] {{
  background: #fff; border: 1px solid var(--ss-line); border-left: 4px solid var(--ss-e);
  border-radius: 8px; padding: 10px 16px; margin: 4px 0 2px;
}}
.st-key-ss-verdict-pass {{ border-left-color: var(--ss-ok); }}
.ss-verdict {{ display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
.ss-badge {{ font-size: 12px; font-weight: 700; letter-spacing: .6px; color: #fff; background: var(--ss-e); padding: 3px 10px; border-radius: 4px; }}
.ss-verdict-pass .ss-badge {{ background: var(--ss-ok); }}
.ss-file {{ font-weight: 600; }} .ss-msg {{ color: var(--ss-sub); }}
[class*="st-key-ss-verdict"] [data-testid="stDownloadButton"] button {{
  background: #000; border: 0; font-weight: 600; white-space: nowrap;
}}
[class*="st-key-ss-verdict"] [data-testid="stDownloadButton"] button,
[class*="st-key-ss-verdict"] [data-testid="stDownloadButton"] button * {{ color: var(--ss-yellow) !important; }}
[class*="st-key-ss-verdict"] [data-testid="stDownloadButton"] button:hover {{ background: #222; color: var(--ss-yellow); }}

/* --- Stat cards ------------------------------------------------------------- */
.ss-stats {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }}
.ss-stat {{ background: #fff; border: 1px solid var(--ss-line); border-radius: 8px; padding: 12px 16px; }}
.ss-stat-l {{ font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: .5px; color: var(--ss-sub); }}
.ss-stat-n {{ font-size: 28px; font-weight: 700; margin-top: 2px; line-height: 1.2; }}
.ss-stat-h {{ font-size: 12px; color: var(--ss-faint); }}

/* --- Panels and tables (clean data grid) ----------------------------------------- */
.ss-panel, [class*="st-key-ss-findings"] {{ background: #fff; border: 1px solid var(--ss-line); border-radius: 8px; overflow: hidden; }}
[class*="st-key-ss-findings"] {{ gap: 0; }}
.ss-panel-h, .st-key-ss-findings-h {{ display: flex; align-items: center; justify-content: space-between; padding: 12px 16px; border-bottom: 1px solid var(--ss-line); }}
.ss-t {{ font-weight: 600; font-size: 15px; }} .ss-s {{ font-size: 13px; color: var(--ss-faint); }}
.ss-table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
.ss-table th {{
  text-align: left; font-size: 11.5px; font-weight: 600; color: var(--ss-sub); text-transform: uppercase;
  letter-spacing: .5px; padding: 9px 16px; background: var(--ss-head); border-bottom: 1px solid var(--ss-line);
  border-top: 0; border-left: 0; border-right: 0;
}}
.ss-table td {{ padding: 9px 16px; border: 0; border-bottom: 1px solid var(--ss-line-soft); vertical-align: top; }}
.ss-table tbody tr:last-child td {{ border-bottom: 0; }}
.ss-table tbody tr:hover td {{ background: #fafbfc; }}
.ss-r {{ text-align: right !important; }} .ss-zero {{ color: #c4c9cf; }}
.ss-numeric {{ font-variant-numeric: tabular-nums; }}
.ss-mono {{ font-family: "Cascadia Mono", Consolas, "SFMono-Regular", monospace; font-size: 12.5px; }}
.ss-loc i {{ font-style: normal; color: var(--ss-faint); font-family: "Segoe UI", sans-serif; font-size: 12.5px; }}
.ss-val {{ word-break: break-all; }}
.ss-sub {{ font-size: 12px; color: var(--ss-faint); margin-top: 2px; }}
.ss-grp td {{ background: #fbfbfc; font-size: 11.5px; font-weight: 600; color: var(--ss-sub); text-transform: uppercase; letter-spacing: .5px; padding: 6px 16px; }}
.ss-empty {{ padding: 22px 16px; text-align: center; color: var(--ss-faint); font-size: 14px; }}
.ss-dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 7px; vertical-align: 1px; }}
.ss-dot-e {{ background: var(--ss-e); }} .ss-dot-w {{ background: var(--ss-w); }}
.ss-dot-i {{ background: var(--ss-i); }} .ss-dot-ok {{ background: var(--ss-ok); }}

/* --- Findings group switch (segmented control) ------------------------------------- */
.st-key-ss-findings-h [data-testid="stButtonGroup"] button {{ font-weight: 600; }}
.st-key-ss-findings-h [data-testid="stButtonGroup"] button[kind*="Active"] {{ background: var(--ss-ink); color: #fff; border-color: var(--ss-ink); }}
.st-key-ss-findings-h [data-testid="stButtonGroup"] button[kind*="Active"] p {{ color: #fff !important; }}

/* --- Notices --------------------------------------------------------------------- */
.ss-alert {{ background: #fff; border: 1px solid var(--ss-line); border-left: 4px solid var(--ss-e); border-radius: 8px; padding: 12px 16px; }}
.ss-alert b {{ display: block; margin-bottom: 2px; }}
.ss-note {{ color: var(--ss-faint); font-size: 13px; margin-top: 2px; }}

/* --- Rules / Help pages ------------------------------------------------------------ */
.ss-doc {{ background: #fff; border: 1px solid var(--ss-line); border-radius: 8px; padding: 18px 22px; }}
.ss-doc h4 {{ margin: 18px 0 6px; font-size: 15px; font-weight: 600; }} .ss-doc h4:first-child {{ margin-top: 0; }}
.ss-doc p, .ss-doc li {{ font-size: 14px; line-height: 1.6; color: var(--ss-ink); }}
.ss-doc ol, .ss-doc ul {{ margin: 0 0 4px 20px; padding: 0; }}
.ss-doc code {{ font-family: "Cascadia Mono", Consolas, monospace; font-size: 12.5px; background: #f3f4f6; padding: 1px 5px; border-radius: 4px; color: var(--ss-ink); }}

@media (max-width: 720px) {{
  .ss-stats {{ grid-template-columns: 1fr; }}
  .ss-logo small {{ display: none; }}
  .ss-table {{ font-size: 13px; }} .ss-table td, .ss-table th {{ padding: 8px 10px; }}
}}
</style>
"""


def section_html(title: str, subtitle: str, icon: str) -> str:
    """Static heading with an inline SVG icon. Render with st.markdown: st.html strips SVG."""
    return (f'<div class="ss-sect"><span class="ss-ic">{icon}</span><div><h3>{escape(title)}</h3>'
            f'<p>{escape(subtitle)}</p></div></div>')
