"""
AI Data Chatbot
Conversational interface for data exploration powered by AI.
Supports multiple languages and provides context-aware responses.
"""

import pandas as pd
import streamlit as st
from typing import Optional, List, Dict, Any


class DataChatbot:
    """
    AI-powered chatbot for data exploration.
    
    Example questions:
    - "لماذا اعتبرت مبيعات ديسمبر قيم شاذة؟"
    - "هل هناك علاقة بين تأخر الشحن ومنطقة معينة؟"
    - "What's the trend in Q4 sales?"
    - "Quelle est la corrélation entre prix et ventes?"
    """
    
    def __init__(self, ai_config, df: pd.DataFrame = None, cleaning_logs: pd.DataFrame = None):
        """
        Initialize the chatbot with data context.
        
        Args:
            ai_config: AIConfig instance for API calls
            df: Cleaned DataFrame for context
            cleaning_logs: Cleaning decision log for context
        """
        self.ai_config = ai_config
        self.df = df
        self.cleaning_logs = cleaning_logs
        self.chat_history = []
        self.context = self._build_context(df, cleaning_logs) if df is not None else ""
    
    def _build_context(self, df: pd.DataFrame, logs: pd.DataFrame = None) -> str:
        """
        Creates a rich context string for AI.
        
        Args:
            df: DataFrame to analyze
            logs: Cleaning logs
            
        Returns:
            Context string for AI prompt
        """
        if df is None:
            return ""
        
        context_parts = []
        
        # 1. Schema Information
        schema_info = []
        for col in df.columns:
            dtype = str(df[col].dtype)
            non_null = df[col].count()
            unique = df[col].nunique()
            schema_info.append(f"- {col}: {dtype} ({non_null} values, {unique} unique)")
        
        context_parts.append("=== DATA SCHEMA ===")
        context_parts.append(f"Rows: {len(df)}, Columns: {len(df.columns)}")
        context_parts.extend(schema_info[:20])  # Limit to 20 columns
        
        # 2. Statistical Summary for Numeric Columns
        numeric_cols = df.select_dtypes(include=['number']).columns[:10]
        if len(numeric_cols) > 0:
            context_parts.append("\n=== NUMERIC SUMMARY ===")
            stats = df[numeric_cols].describe().round(2)
            context_parts.append(stats.to_string())
        
        # 3. Categorical Value Counts (Top categories)
        cat_cols = df.select_dtypes(include=['object', 'category']).columns[:5]
        if len(cat_cols) > 0:
            context_parts.append("\n=== CATEGORICAL SUMMARY ===")
            for col in cat_cols:
                top_vals = df[col].value_counts().head(5)
                context_parts.append(f"{col}: {dict(top_vals)}")
        
        # 4. Cleaning summary (plain language) + full decisions
        if logs is not None and not logs.empty:
            try:
                steps = []
                for _, row in logs.iterrows():
                    action = row.get('Action', str(row.get('Step', '')))
                    affected = row.get('Rows Affected', 0)
                    if affected and str(affected).isdigit():
                        steps.append(f"{action} ({int(affected)} rows)")
                    else:
                        steps.append(action)
                summary = " ".join(steps[:5])
                if len(steps) > 5:
                    summary += f" and {len(steps)-5} more steps."
                context_parts.append("\n=== CLEANING SUMMARY (plain language) ===")
                context_parts.append(summary)
            except Exception:
                pass
            context_parts.append("\n=== CLEANING DECISIONS (detail) ===")
            for _, row in logs.iterrows():
                step = row.get('Step', 'N/A')
                action = row.get('Action', 'N/A')
                reason = row.get('Technical_Reason', row.get('AI Insight', 'N/A'))
                affected = row.get('Rows Affected', 0)
                context_parts.append(f"• {step}: {action} ({affected} rows) - {reason}")
        
        # 5. Correlations (if numeric columns exist)
        if len(numeric_cols) >= 2:
            context_parts.append("\n=== TOP CORRELATIONS ===")
            try:
                corr_matrix = df[numeric_cols].corr().abs()
                # Get top correlations
                corr_pairs = []
                for i in range(len(corr_matrix.columns)):
                    for j in range(i+1, len(corr_matrix.columns)):
                        corr_pairs.append({
                            "col1": corr_matrix.columns[i],
                            "col2": corr_matrix.columns[j],
                            "corr": corr_matrix.iloc[i, j]
                        })
                corr_pairs = sorted(corr_pairs, key=lambda x: x['corr'], reverse=True)[:5]
                for pair in corr_pairs:
                    context_parts.append(f"• {pair['col1']} ↔ {pair['col2']}: {pair['corr']:.2f}")
            except:
                pass
        # 6. Auto Relationship Discovery (category → metric)
        try:
            from modules.relationship_discovery import discover_relationships
            rels = discover_relationships(df, top_n=5)
            if rels:
                context_parts.append("\n=== TOP RELATIONSHIPS (category explains metric variance) ===")
                for r in rels:
                    context_parts.append(f"• {r['category']} explains {r['explained_pct']}% of {r['metric']}")
        except Exception:
            pass
        
        return "\n".join(context_parts)
    
    def update_context(self, df: pd.DataFrame, logs: pd.DataFrame = None):
        """Update the chatbot's data context."""
        self.df = df
        self.cleaning_logs = logs
        self.context = self._build_context(df, logs)

    def get_suggested_questions(self, lang: str = "ar", max_questions: int = 5) -> List[str]:
        """
        Returns 3-5 suggested questions based on schema. Uses LLM if available for richer questions.
        """
        if self.df is None or self.df.empty:
            return []
        questions = []
        num_cols = self.df.select_dtypes(include=["number"]).columns.tolist()
        cat_cols = self.df.select_dtypes(include=["object", "category"]).columns.tolist()
        n_rows = len(self.df)
        # Heuristic questions
        if lang == "ar":
            questions.append(f"كم عدد الصفوف في البيانات؟ ({n_rows:,})")
            if num_cols:
                questions.append(f"ما إجمالي عمود {num_cols[0]}؟")
                if len(num_cols) > 1:
                    questions.append(f"ما العلاقة بين {num_cols[0]} و {num_cols[1]}؟")
            if cat_cols:
                questions.append(f"ما أعلى القيم تكراراً في عمود {cat_cols[0]}؟")
            questions.append("ما أبرز القيم الشاذة أو الناقصة؟")
        else:
            questions.append(f"How many rows? ({n_rows:,})")
            if num_cols:
                questions.append(f"What is the total of {num_cols[0]}?")
                if len(num_cols) > 1:
                    questions.append(f"What is the relationship between {num_cols[0]} and {num_cols[1]}?")
            if cat_cols:
                questions.append(f"What are the top values in {cat_cols[0]}?")
            questions.append("What outliers or missing values were found?")
        # Optionally ask LLM for 1-2 smarter questions (once)
        if getattr(self.ai_config, "client", None) and len(questions) < max_questions:
            try:
                from modules.i18n import t
                prompt = f"""Dataset: {len(self.df.columns)} columns, {n_rows} rows. Columns: {list(self.df.columns)[:15]}.
Suggest 2 short, specific questions a user could ask an AI analyst about this data. Return ONLY a JSON array of strings, e.g. ["Question 1?", "Question 2?"]. No other text."""
                resp = self.ai_config.chat(prompt, system_role="You output only a JSON array of 2 strings.")
                if isinstance(resp, str):
                    import json
                    resp = resp.strip().replace("```json", "").replace("```", "").strip()
                    extra = json.loads(resp)
                    if isinstance(extra, list):
                        questions = (questions[:3] + extra)[:max_questions]
            except Exception:
                pass
        return questions[:max_questions]
    
    def ask(self, question: str, language: str = "ar") -> str:
        """
        Answers user question using AI with data context.
        
        Args:
            question: User's question
            language: Language code for response
            
        Returns:
            AI response string
        """
        if not self.ai_config.client:
            return self._get_error_message("api_not_configured", language)
        
        if not self.context:
            return self._get_error_message("no_data", language)
        
        # Build language-aware system prompt
        lang_instructions = {
            "ar": "أجب باللغة العربية. كن مختصراً ومفيداً. استخدم الأرقام والإحصائيات من البيانات المقدمة.",
            "en": "Answer in English. Be concise and helpful. Use numbers and statistics from the provided data.",
            "fr": "Répondez en français. Soyez concis et utile. Utilisez les chiffres et statistiques des données fournies.",
            "zh": "用中文回答。简洁有帮助。使用提供的数据中的数字和统计信息。"
        }
        
        system_prompt = f"""You are an AI Data Analyst assistant. You help users understand their data.

{lang_instructions.get(language, lang_instructions['en'])}

You have access to the following data context:

{self.context}

Rules:
1. Primary Goal: Help users understand their data using the provided context.
2. Expertise: Be a professional data analyst. Use metrics and facts from the context whenever possible.
3. General Knowledge: If the user asks general questions (e.g., marketing advice, business formulas, or even general topics), you ARE ALLOWED to answer using your pre-trained AI knowledge to be a helpful companion. 
4. Transparency: If you answer based on general knowledge rather than the specific dataset, mention that your advice is based on general best practices.
5. Be conversational but professional.

CONVERSATIONAL ACTIONS (use only when user clearly asks):
- If user asks to open/go to/navigate to dashboard or insights hub → first line of your reply must be exactly: ACTION:NAVIGATE:insights_hub then newline then short confirmation.
- If user asks to go to data lab or pipeline → first line: ACTION:NAVIGATE:data_lab then newline then confirmation.
- If user asks to go to logic/semantic → first line: ACTION:NAVIGATE:logic_engine then newline then confirmation.
- If user asks to go to forecasting → first line: ACTION:NAVIGATE:forecasting then newline then confirmation.
Use these only for explicit navigation requests; otherwise reply normally.
"""
        
        # Add chat history for context
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add recent history (last 4 exchanges)
        for msg in self.chat_history[-8:]:
            messages.append(msg)
        
        # Add current question
        messages.append({"role": "user", "content": question})
        
        try:
            response = self.ai_config.client.chat.completions.create(
                model=self.ai_config.model,
                messages=messages,
                temperature=0.3,
                max_tokens=1000
            )
            
            answer = response.choices[0].message.content
            # Parse conversational action (e.g. ACTION:NAVIGATE:insights_hub)
            if answer.strip().startswith("ACTION:NAVIGATE:"):
                key = answer.strip().split("\n")[0].replace("ACTION:NAVIGATE:", "").strip()
                if key in ("insights_hub", "data_lab", "logic_engine", "forecasting"):
                    st.session_state["chatbot_pending_nav_key"] = key
                    # Return user-friendly part (after first newline) for display
                    lines = answer.strip().split("\n")
                    answer = "\n".join(lines[1:]).strip() if len(lines) > 1 else ("جاري التحويل..." if language == "ar" else "Redirecting...")
            
            # Update chat history
            self.chat_history.append({"role": "user", "content": question})
            self.chat_history.append({"role": "assistant", "content": answer})
            
            return answer
            
        except Exception as e:
            return f"Error: {str(e)}"
    
    def _get_error_message(self, error_type: str, language: str) -> str:
        """Returns localized error messages."""
        messages = {
            "api_not_configured": {
                "ar": "⚠️ لم يتم تكوين API للذكاء الاصطناعي. يرجى إدخال مفتاح API في الشريط الجانبي.",
                "en": "⚠️ AI API not configured. Please enter an API key in the sidebar.",
                "fr": "⚠️ API IA non configurée. Veuillez entrer une clé API dans la barre latérale.",
                "zh": "⚠️ AI API未配置。请在侧边栏中输入API密钥。"
            },
            "no_data": {
                "ar": "⚠️ لا توجد بيانات محملة. يرجى رفع ملف أولاً.",
                "en": "⚠️ No data loaded. Please upload a file first.",
                "fr": "⚠️ Aucune donnée chargée. Veuillez d'abord télécharger un fichier.",
                "zh": "⚠️ 没有加载数据。请先上传文件。"
            }
        }
        return messages.get(error_type, {}).get(language, messages[error_type]["en"])
    
    def clear_history(self):
        """Clears the chat history."""
        self.chat_history = []
    
    def render_chat_ui(self, lang: str = "ar"):
        """
        Renders the chat interface in Streamlit.
        
        Args:
            lang: Language code
        """
        from modules.i18n import t
        
        st.markdown(f"### {t('chatbot_title', lang)}")
        
        # Initialize chat history in session state
        if "chatbot_messages" not in st.session_state:
            st.session_state.chatbot_messages = []
        
        # Process pending suggested question (from clicked suggestion button)
        if st.session_state.get("chatbot_pending_question"):
            q = st.session_state.pop("chatbot_pending_question")
            st.session_state.chatbot_messages.append({"role": "user", "content": q})
            with st.spinner(t("chatbot_thinking", lang)):
                answer = self.ask(q, lang)
            st.session_state.chatbot_messages.append({"role": "assistant", "content": answer})
            st.rerun()
        
        # Display chat history
        for message in st.session_state.chatbot_messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        
        # Suggested questions (buttons)
        suggested = self.get_suggested_questions(lang)
        if suggested:
            st.caption(t("suggested_questions_caption", lang))
            for i, q in enumerate(suggested):
                if st.button(q[:50] + ("..." if len(q) > 50 else ""), key=f"chat_suggest_{i}"):
                    st.session_state["chatbot_pending_question"] = q
                    st.rerun()
        
        # Chat input
        if prompt := st.chat_input(t("chatbot_placeholder", lang)):
            # Add user message
            st.session_state.chatbot_messages.append({"role": "user", "content": prompt})
            
            with st.chat_message("user"):
                st.markdown(prompt)
            
            # Get AI response
            with st.chat_message("assistant"):
                with st.spinner(t("chatbot_thinking", lang)):
                    response = self.ask(prompt, lang)
                    st.markdown(response)
            
            # Add assistant message
            st.session_state.chatbot_messages.append({"role": "assistant", "content": response})
        
        # Clear button
        if st.button("🗑️ مسح المحادثة" if lang == "ar" else "🗑️ Clear Chat"):
            st.session_state.chatbot_messages = []
            self.clear_history()
            st.rerun()


def create_chatbot(ai_config, df: pd.DataFrame = None, logs: pd.DataFrame = None) -> DataChatbot:
    """
    Factory function to create a chatbot instance.
    
    Args:
        ai_config: AIConfig instance
        df: Optional DataFrame
        logs: Optional cleaning logs
        
    Returns:
        DataChatbot instance
    """
    return DataChatbot(ai_config, df, logs)
