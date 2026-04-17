from __future__ import annotations

import streamlit as st

from modules.forecasting import ForecastingEngine
from modules.i18n import t


def render_forecasting_page(current_role: str, lang: str) -> None:
    st.markdown(f"<h2>{t('page_forecasting', lang)}</h2>", unsafe_allow_html=True)
    df = st.session_state.get("cleaned_data")
    if df is None:
        st.warning(t("clean_first", lang))
        return
    ForecastingEngine().run_forecasting(df, role=current_role)
