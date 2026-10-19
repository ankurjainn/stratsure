"""StratSure: upload a strategy workbook and get a list of format and tree-name defects."""
import streamlit as st

from ui import pages, theme

PAGES = {
    "review": st.Page(pages.review_page, title="Review", url_path="review", default=True),
    "rules": st.Page(pages.rules_page, title="Rules", url_path="rules"),
    "help": st.Page(pages.help_page, title="Help", url_path="help"),
}


def _header(current: st.Page) -> None:
    with st.container(key="ss-header", horizontal=True, vertical_alignment="center"):
        st.html('<div class="ss-logo"><b>Strat</b>Sure<small>Strategy document peer review</small></div>',
                width="stretch")
        for name, page in PAGES.items():
            state = "on" if page.url_path == current.url_path else "off"
            with st.container(key=f"ss-nav-{state}-{name}", width="content"):
                st.page_link(page, label=page.title)


def main() -> None:
    st.set_page_config(page_title="StratSure", page_icon="◆", layout="wide",
                       initial_sidebar_state="collapsed")
    st.markdown(theme.CSS, unsafe_allow_html=True)
    current = st.navigation(list(PAGES.values()), position="hidden")
    _header(current)
    current.run()


if __name__ == "__main__":
    main()
