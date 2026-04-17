from __future__ import annotations

import importlib
from typing import Any, Callable, Tuple

import streamlit as st

from modules.i18n import t


def _safe_import(module_name: str, attr_name: str) -> Tuple[Callable[..., Any] | None, str | None]:
    try:
        module = importlib.import_module(module_name)
        return getattr(module, attr_name), None
    except Exception as exc:
        return None, str(exc)


def _render_module_tab(module_name: str, render_name: str, df, lang: str, *, pass_lang_positionally: bool = False) -> None:
    renderer, error = _safe_import(module_name, render_name)
    if error:
        st.error(f"Unable to load module `{module_name}`.")
        st.caption(error)
        return
    try:
        if pass_lang_positionally:
            renderer(df, lang)
        else:
            renderer(df, lang=lang)
    except TypeError:
        # Backward compatibility for renderers without keyword arg support.
        renderer(df, lang)
    except Exception as exc:
        st.error(f"Runtime error in `{module_name}`.")
        st.caption(str(exc))


def render_research_page(lang: str) -> None:
    st.header("🧬 " + t("page_research", lang).split(".", 1)[-1].strip())
    st.caption(t("caption_research", lang))

    if st.session_state.get("cleaned_data") is not None:
        research_df = st.session_state["cleaned_data"]
    elif st.session_state.get("raw_data") is not None:
        research_df = st.session_state["raw_data"]
    else:
        research_df = None

    if research_df is None or research_df.empty:
        st.warning(t("upload_prompt", lang))
        return

    labels = [
        "🗣️ NL2SQL",
        "🤖 AutoML (TabPFN)",
        "🔗 Causal AI",
        "🔍 Anomaly Detection (Mamba)",
        "🧹 Smart Cleaner (RL)",
        "📚 Data Storytelling",
        "🔬 Explainability & Bias",
        "⚡ Auto EDA",
        "🧪 Advanced Anomaly",
        "✅ Data Validation",
        "🎨 Viz Recommender",
        "🛠️ Feature Engineering",
        "🏆 AutoML Arena",
        "🧬 HyperImpute",
        "🧪 Synthetic Data",
        "📈 TimeSeries Pro",
        "🔗 Graph Analytics",
        "📝 Report Generator",
    ]
    tabs = st.tabs(labels)

    with tabs[0]:
        engine_cls, err_engine = _safe_import("modules.nl2sql_engine", "NL2SQLEngine")
        renderer, err_renderer = _safe_import("modules.nl2sql_engine", "render_nl2sql_ui")
        if err_engine or err_renderer:
            st.error("Unable to load NL2SQL.")
            st.caption(err_engine or err_renderer)
        else:
            try:
                engine = engine_cls()
                engine.load_dataframe(research_df)
                renderer(engine, lang=lang)
            except Exception as exc:
                st.error("NL2SQL failed to run.")
                st.caption(str(exc))

    with tabs[1]:
        _render_module_tab("modules.tabpfn_engine", "render_tabpfn_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[2]:
        _render_module_tab("modules.causal_engine", "render_causal_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[3]:
        _render_module_tab("modules.mamba_anomaly", "render_mamba_anomaly_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[4]:
        _render_module_tab("modules.rl_cleaner", "render_rl_cleaner_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[5]:
        _render_module_tab("modules.data_storytelling", "render_storytelling_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[6]:
        _render_module_tab("modules.explainability", "render_explainability_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[7]:
        _render_module_tab("modules.auto_eda", "render_auto_eda_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[8]:
        _render_module_tab("modules.advanced_anomaly", "render_advanced_anomaly_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[9]:
        _render_module_tab("modules.data_validation_engine", "render_data_validation_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[10]:
        _render_module_tab("modules.viz_recommender", "render_viz_recommender_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[11]:
        _render_module_tab("modules.feature_engine", "render_feature_engine_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[12]:
        _render_module_tab("modules.advanced_automl", "render_advanced_automl_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[13]:
        _render_module_tab("modules.hyper_impute", "render_hyper_impute_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[14]:
        _render_module_tab("modules.synthetic_data_engine", "render_synthetic_data_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[15]:
        _render_module_tab("modules.timeseries_pro", "render_timeseries_pro_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[16]:
        _render_module_tab("modules.graph_analytics", "render_graph_analytics_ui", research_df, lang, pass_lang_positionally=True)
    with tabs[17]:
        _render_module_tab("modules.report_generator", "render_report_generator_ui", research_df, lang, pass_lang_positionally=True)
