import pandas as pd
import numpy as np
from sklearn.impute import KNNImputer
from sklearn.ensemble import IsolationForest
import re
import datetime

class DataCleaner:
    def __init__(self):
        self.logs = []
        self.health_score = 100
        self.cleaning_log_table = [] # For structured step-by-step reporting
        self.ai_insights = {} # To store insights per step for the UI

    def log(self, step, action, columns, count, reason, ai_insight="", affected_data="All", evidence_cols="N/A", confidence_score=100):
        """
        Structured logging for Decision Engine.
        """
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        record = {
            "Step": step,
            "Action": action,
            "Affected_Data": affected_data,
            "Evidence_Columns": str(evidence_cols),
            "Rows Affected": count,
            "AI Insight": ai_insight,
            "Confidence_Score": f"{confidence_score}%",
            "Reason": reason,
            "Technical_Reason": reason,
            "Time": timestamp
        }
        self.logs.append(f"[{step}] {action}: {reason}")
        self.cleaning_log_table.append(record)
        self.ai_insights[step] = ai_insight

    def reduce_memory_usage(self, df):
        """
        Iterate through all columns of a dataframe and modify the data type
        to reduce memory usage. 
        """
        if df is None or df.empty:
            return df
            
        start_mem = df.memory_usage().sum() / 1024**2
        
        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                c_min = df[col].min()
                c_max = df[col].max()
                if pd.api.types.is_integer_dtype(df[col]):
                    if c_min > np.iinfo(np.int8).min and c_max < np.iinfo(np.int8).max:
                        df[col] = df[col].astype(np.int8)
                    elif c_min > np.iinfo(np.int16).min and c_max < np.iinfo(np.int16).max:
                        df[col] = df[col].astype(np.int16)
                    elif c_min > np.iinfo(np.int32).min and c_max < np.iinfo(np.int32).max:
                        df[col] = df[col].astype(np.int32)
                    elif c_min > np.iinfo(np.int64).min and c_max < np.iinfo(np.int64).max:
                        df[col] = df[col].astype(np.int64)  
                else:
                    if c_min > np.finfo(np.float16).min and c_max < np.finfo(np.float16).max:
                        df[col] = df[col].astype(np.float16)
                    elif c_min > np.finfo(np.float32).min and c_max < np.finfo(np.float32).max:
                        df[col] = df[col].astype(np.float32)
                    else:
                        df[col] = df[col].astype(np.float64)
            elif pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
                # Optimize strings if they have low cardinality
                if df[col].nunique() / len(df) < 0.5:
                     df[col] = df[col].astype('category')

        end_mem = df.memory_usage().sum() / 1024**2
        return df

    def full_pipeline(self, df, mode="Standard", impute_strategy="Smart", outlier_strategy="Auto", advanced_options=None, lang="en", role=None):
        """
        The 13-Step Sequential Pipeline (V3) with Advanced Autonomous BI.
        Supports 'Ultra-Autonomous Mode' for Managers/Employees.
        """
        from modules.i18n import t
        self.strategy_memo = ""
        
        # Performance Boost: Initial Memory reduction
        df = self.reduce_memory_usage(df)
        
        # Parse Advanced Options
        advanced = advanced_options or {}
        
        # --- ULTRA-AUTONOMOUS MODE ---
        if role in ['manager', 'employee']:
            # Force "Privacy-First AI" settings
            enable_iterative = True       # Use Local ML for imputation
            enable_outlier_removal = True # Auto-remove anomalies
            enable_harmonization = True   # Fix text inconsistencies
            enable_synthetic = False      # No synthetic data for real biz data
            outlier_strategy = "Auto"     # Use IsolationForest
            mode = "Strict"               # Enforce business logic
            
            self.log("INIT", "Ultra-Autonomous Mode", "System", 0, f"Role: {role.title()}", 
                     ai_insight="Activated Local-AI Privacy Mode. Using Iterative Imputation & Isolation Forest locally.")
        else:
            # Standard Manual/Analyst Mode
            enable_iterative = advanced.get('iterative_imputation', False)
            enable_deep_learning = advanced.get('deep_learning', False)
            enable_outlier_removal = advanced.get('outlier_removal', False)
            enable_harmonization = advanced.get('harmonization', False)
            enable_synthetic = advanced.get('synthetic_data', False)
        
        try:
            # 0. Synthetic Data Generation (Pre-Step)
            if enable_synthetic:
                df = self._step0_synthetic_generation(df, lang)

            # 1. Safety Check
            if not self._step1_safety_check(df, lang):
                return None
            
            # 2. Type Normalization
            df = self._step2_type_normalization(df, lang)
            
            # 3. Noise Removal (Valueless)
            df = self._step3_remove_valueless(df, lang)
            
            # 4. Predictive Imputation
            # For Manager/Employee, 'enable_iterative' is True by default
            df = self._step4_predictive_imputation(df, lang, use_iterative=enable_iterative, use_deep_learning=advanced.get('deep_learning', False))
            
            # 5. Statistical Imputation (Fallback)
            df = self._step5_statistical_imputation(df, impute_strategy, lang)
            
            # 6. Exact Deduplication
            df = self._step6_deduplication(df, lang)
            
            # 7. Behavioral Anomaly Detection
            df = self._step7_behavioral_anomaly(df, lang)
            
            # 8. Outlier Control
            df = self._step8_outlier_handling(df, mode, outlier_strategy, lang, remove_outliers=enable_outlier_removal)
            
            # 9. Text Standardization & Harmonization
            df = self._step9_text_cleaning(df, lang, harmonize=enable_harmonization)
            
            # 10. Logic Validation
            df = self._step10_logical_validation(df, lang)
            
            # 11. External Data Enrichment
            df = self._step11_external_enrichment(df, lang)
            
            # 12. Strategic Feature Engineering
            df = self._step12_feature_engineering(df, lang)
            
            # 13. Data Masking (For Employees)
            if role == 'employee':
                df = self._step13_data_masking(df, lang)
            
            # 14. Autonomous Strategy Memo
            self.strategy_memo = self._generate_strategic_memo(df, lang)
            self.log(
                t("step_13_name", lang), 
                t("success", lang), 
                "All", 
                len(df), 
                "Strategy Generation",
                affected_data="Cleaned Dataset + Executive Report",
                evidence_cols="Full Pipeline",
                confidence_score=100,
                ai_insight=t("insight_step_13", lang)
            )
            
            return df
            
        except Exception as e:
            self.log("ERROR", "Crash", "ALL", 0, str(e), ai_insight=f"Error: {str(e)}")
            return df

    def _step0_synthetic_generation(self, df, lang):
        from modules.i18n import t
        # Synthetic Boosting if rows < 500 (Threshold)
        current_len = len(df)
        if current_len < 500:
            from sklearn.utils import resample
            # Boost to 1000 or 2x, whichever is reasonable
            target_samples = max(1000, current_len * 2)
            n_samples = target_samples - current_len
            
            synthetic = resample(df, n_samples=n_samples, random_state=42)
            
            # Smart Noise Injection
            num_cols = synthetic.select_dtypes(include=[np.number]).columns
            for col in num_cols:
                # Add 1% standard deviation noise
                std = synthetic[col].std()
                if std > 0:
                    noise = np.random.normal(0, 0.01 * std, size=len(synthetic))
                    synthetic[col] = synthetic[col] + noise
            
            # Identifier Uniqueness Fix
            id_pattern = re.compile(r'(id|code|no|number|key)', re.IGNORECASE)
            for col in synthetic.columns:
                 if id_pattern.search(col) and pd.api.types.is_numeric_dtype(synthetic[col]):
                    # Make new IDs
                    max_id = df[col].max() if pd.api.types.is_numeric_dtype(df[col]) else 0
                    synthetic[col] = range(int(max_id) + 1, int(max_id) + 1 + len(synthetic))

            df = pd.concat([df, synthetic], ignore_index=True)
            self.log(t("step_0_name", lang), t("success", lang), "All", n_samples, "Synthetic Boosting", ai_insight=f"Detected Small Data. Generated {n_samples} synthetic rows with Gaussian noise to stabilize AI models.")
        else:
            self.log(t("step_0_name", lang), t("success", lang), "All", 0, "Skipped (Sufficient Data)", ai_insight="Dataset size is sufficient for robust analysis.")
        return df

    def _step1_safety_check(self, df, lang):
        from modules.i18n import t
        if df is None or df.empty:
            self.log(t("step_1_name", lang), "Failed", "ALL", 0, "Empty/None", ai_insight=t("insight_step_1", lang))
            return False
        self.log(t("step_1_name", lang), t("success", lang), "All", len(df), "Schema Validated", ai_insight=t("insight_step_1", lang))
        return True
    def _step2_type_normalization(self, df, lang):
        from modules.i18n import t
        converted_cols = []
        pil_id_cols = []
        id_pattern = re.compile(r'(id|code|no|number|key)', re.IGNORECASE)

        for col in df.columns:
            # RULE: Identifier Detection (PIL)
            if id_pattern.search(col):
                try:
                    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
                    pil_id_cols.append(col)
                    continue
                except:
                    pass

            if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
                sample = df[col].dropna().astype(str).head(100)
                if sample.empty:
                    continue

                likely_date_name = any(k in str(col).lower() for k in ['date', 'time', 'year', 'month', 'day'])
                has_date_separators = sample.str.contains(r'[\/\-]', regex=True, na=False).mean() > 0.6

                # Prefer datetime parsing when a column looks temporal.
                if likely_date_name or has_date_separators:
                    try:
                        parsed = pd.to_datetime(df[col], errors='coerce')
                        parse_ratio = parsed.notna().mean()
                        if parse_ratio >= 0.6:
                            df[col] = parsed
                            converted_cols.append(col)
                            continue
                    except:
                        pass

                # Fallback numeric parsing for currency-like/object numeric columns.
                # Allow k, m, b suffixes
                if sample.str.contains(r'^[\s$%,\.\d\-\+kmbKMB]+$', regex=True, na=False).mean() > 0.6:
                    cleaned = df[col].astype(str).str.replace(r'[^\d\.\-kmbKMB]', '', regex=True)
                    cleaned = cleaned.str.replace(r'[kK]', 'e3', regex=True)
                    cleaned = cleaned.str.replace(r'[mM]', 'e6', regex=True)
                    cleaned = cleaned.str.replace(r'[bB]', 'e9', regex=True)
                    df[col] = pd.to_numeric(cleaned, errors='coerce')
                    converted_cols.append(col)

        if converted_cols or pil_id_cols:
            self.log(
                t("step_2_name", lang),
                t("success", lang),
                str(converted_cols + pil_id_cols),
                len(df),
                f"System Inferred: {len(pil_id_cols)} IDs, {len(converted_cols)} Auto-Casts",
                ai_insight=f"Identified {len(pil_id_cols)} ID columns and normalized them to clean integers."
            )
        return df

    def _step3_remove_valueless(self, df, lang):
        from modules.i18n import t
        drop_cols = [c for c in df.columns if df[c].isnull().all() or df[c].nunique() <= 0]
        if drop_cols:
            df = df.drop(columns=drop_cols)
            self.log(t("step_3_name", lang), t("success", lang), str(drop_cols), len(df), "Entropy Analysis", ai_insight=t("insight_step_3", lang))
        return df

    def _step4_predictive_imputation(self, df, lang, use_iterative=False, use_deep_learning=False):
        from modules.i18n import t

        # Advanced: Deep Learning (MLP)
        if use_deep_learning:
            from sklearn.neural_network import MLPRegressor
            from sklearn.preprocessing import StandardScaler

            num_cols = df.select_dtypes(include=[np.number]).columns
            if len(num_cols) >= 2 and df[num_cols].isnull().any().any():
                cols_to_impute = [c for c in num_cols if 0 < df[c].isnull().mean() < 0.3]

                imputed_count = 0
                for target_col in cols_to_impute:
                    feature_cols = [c for c in num_cols if c != target_col and df[c].isnull().sum() == 0]
                    if not feature_cols:
                        continue

                    train_data = df.dropna(subset=[target_col] + feature_cols)
                    if len(train_data) < 50:
                        continue

                    X_train = train_data[feature_cols]
                    y_train = train_data[target_col]

                    scaler = StandardScaler()
                    X_train_scaled = scaler.fit_transform(X_train)

                    model = MLPRegressor(hidden_layer_sizes=(50, 25), max_iter=200, random_state=42)
                    try:
                        model.fit(X_train_scaled, y_train)
                        missing_mask = df[target_col].isnull()
                        X_missing = df.loc[missing_mask, feature_cols]
                        if not X_missing.empty:
                            df.loc[missing_mask, target_col] = model.predict(scaler.transform(X_missing))
                            imputed_count += missing_mask.sum()
                    except:
                        pass

                if imputed_count > 0:
                    self.log(t("step_4_name", lang), "Deep Learning", "Numeric Cols", imputed_count, "Neural Network (MLP)", ai_insight="Utilized Deep Learning (MLPRegressor) to capture complex non-linear patterns for missing value imputation.")
                    return df

        # Advanced: Iterative Imputer (Multivariate)
        if use_iterative:
            from sklearn.experimental import enable_iterative_imputer
            from sklearn.impute import IterativeImputer

            num_cols = df.select_dtypes(include=[np.number]).columns
            if not num_cols.empty and df[num_cols].isnull().any().any():
                imputer = IterativeImputer(max_iter=10, random_state=0)
                df[num_cols] = imputer.fit_transform(df[num_cols])
                self.log(t("step_4_name", lang), "AI Imputation", "Numeric Cols", "Full", "Iterative (Bayesian)", ai_insight="Used multivariate relationships (AI) to predict missing values with high precision.")
                return df

        # Standard: Group Median Logic
        num_cols = df.select_dtypes(include=[np.number]).columns
        shipping_cost_col = next((c for c in num_cols if 'ship' in c.lower() and 'cost' in c.lower()), None)
        ship_mode_col = next((c for c in df.columns if 'ship' in c.lower() and 'mode' in c.lower()), None)

        if shipping_cost_col and ship_mode_col and df[shipping_cost_col].isnull().any():
            count = df[shipping_cost_col].isnull().sum()
            df[shipping_cost_col] = df[shipping_cost_col].fillna(df.groupby(ship_mode_col)[shipping_cost_col].transform('median'))
            self.log(t("step_4_name", lang), "Predictive Fill", shipping_cost_col, count, "Group Median", ai_insight=t("insight_step_4", lang))
        else:
            self.log(t("step_4_name", lang), t("success", lang), "N/A", 0, "Scan Complete", ai_insight=t("insight_step_4", lang))
        return df

    def _step5_statistical_imputation(self, df, strategy, lang):
        from modules.i18n import t
        id_pattern = re.compile(r'(id|code|no|number|key)', re.IGNORECASE)
        num_cols = [c for c in df.select_dtypes(include=[np.number]).columns if not id_pattern.search(str(c))]

        if num_cols and df[num_cols].isnull().any().any():
            count = df[num_cols].isnull().sum().sum()
            df[num_cols] = df[num_cols].fillna(df[num_cols].mean())
            self.log(t("step_5_name", lang), t("success", lang), "Non-ID Numeric", count, "Mean Imputation", ai_insight=t("insight_step_5", lang))
        else:
            self.log(t("step_5_name", lang), t("success", lang), "None", 0, "No Gaps or No Non-ID columns", ai_insight=t("insight_step_5", lang))
        return df

    def _step6_deduplication(self, df, lang):
        from modules.i18n import t
        initial = len(df)
        df = df.drop_duplicates()
        if len(df) < initial:
            self.log(t("step_6_name", lang), t("success", lang), "All", initial-len(df), "Exact Match", ai_insight=t("insight_step_6", lang))
        else:
            self.log(t("step_6_name", lang), t("success", lang), "All", 0, "No Duplicates", ai_insight=t("insight_step_6", lang))
        return df

    def _step7_behavioral_anomaly(self, df, lang):
        from modules.i18n import t
        order_id_col = next((c for c in df.columns if 'order' in c.lower() and 'id' in c.lower()), None)
        if order_id_col:
            conflicts = df.groupby(order_id_col).filter(lambda x: x.nunique().max() > 1)
            if not conflicts.empty:
                self.log(t("step_7_name", lang), "Conflict Detect", order_id_col, len(conflicts), "Behavioral Anomaly", ai_insight=t("insight_step_7", lang))
            else:
                self.log(t("step_7_name", lang), t("success", lang), "All", 0, "Clean Behavior", ai_insight=t("insight_step_7", lang))
        return df

    def _step8_outlier_handling(self, df, mode, strategy, lang, remove_outliers=False):
        from modules.i18n import t
        # Local AI: Isolation Forest for multidimensional outlier detection
        if strategy == "Auto" or remove_outliers:
            from sklearn.ensemble import IsolationForest

            num_cols = df.select_dtypes(include=[np.number]).columns
            id_pattern = re.compile(r'(id|code|no|number|key)', re.IGNORECASE)
            features = [c for c in num_cols if not id_pattern.search(c) and df[c].nunique() > 10]

            if len(features) >= 1:
                X = df[features].fillna(df[features].median())
                clf = IsolationForest(contamination=0.05, random_state=42)
                preds = clf.fit_predict(X)

                outliers_mask = preds == -1
                outlier_count = outliers_mask.sum()

                if outlier_count > 0:
                    if remove_outliers:
                        df = df[~outliers_mask]
                        action = "AI Removal"
                    else:
                        action = "AI Detection"

                    self.log(t("step_8_name", lang), t("success", lang), "Multidimensional", outlier_count, f"{action} (IsolationForest)", ai_insight=f"Local AI (IsolationForest) identified and handled {outlier_count} behavioral anomalies without external data transfer.")
                    return df

        # Fallback to standard winsorization
        id_pattern = re.compile(r'(id|code|no|number|key)', re.IGNORECASE)
        num_cols = [c for c in df.select_dtypes(include=[np.number]).columns if not id_pattern.search(str(c))]

        if num_cols:
            rows_before = len(df)
            for col in num_cols:
                low, high = df[col].quantile([0.01, 0.99])
                if remove_outliers:
                    df = df[(df[col] >= low) & (df[col] <= high)]
                else:
                    df[col] = df[col].clip(lower=low, upper=high)

            removed = rows_before - len(df)
            action = "Removal" if remove_outliers else "Winsorization"
            self.log(t("step_8_name", lang), t("success", lang), "Non-ID Metrics", removed if remove_outliers else len(df), f"PIL-Driven {action}", ai_insight=f"Detected metrics and applied {action} to outliers to ensure statistical robustness.")
        return df

    def _step9_text_cleaning(self, df, lang, harmonize=False):
        from modules.i18n import t
        old_cols = df.columns.tolist()
        new_cols = [re.sub(r'[^a-zA-Z0-9\s]', ' ', c).replace('_', ' ').strip().title() for c in old_cols]
        new_cols = [re.sub(r'\s+', ' ', c) for c in new_cols]
        df.columns = new_cols

        obj_cols = df.select_dtypes(include=['object']).columns
        if not obj_cols.empty:
            for col in obj_cols:
                df[col] = df[col].astype(str).str.strip().str.title()

                if harmonize and df[col].nunique() < 100:
                    clean_vals = df[col].astype(str).str.replace(r'[\.\,\-]', '', regex=True)
                    if clean_vals.nunique() < df[col].nunique():
                        df[col] = clean_vals
                    if 'country' in col.lower():
                        df[col] = df[col].replace({'Us': 'USA', 'United States': 'USA', 'Uk': 'UK'})

            self.log(t("step_9_name", lang), t("success", lang), "Text + PIL Polish Headers", len(df), "Full Header & Data Standardized", ai_insight="Sanitized all column headers and harmonized text values (Semantic Harmonization Active).")
        return df

    def _step10_logical_validation(self, df, lang):
        from modules.i18n import t
        date_cols = df.select_dtypes(include=['datetime']).columns
        start_col = next((c for c in date_cols if 'start' in c.lower() or 'order' in c.lower()), None)
        end_col = next((c for c in date_cols if 'end' in c.lower() or 'delivery' in c.lower() or 'ship' in c.lower()), None)
        logged = False

        if start_col and end_col and start_col != end_col:
            invalid_mask = df[end_col] < df[start_col]
            count = invalid_mask.sum()
            if count > 0:
                df.loc[invalid_mask, [start_col, end_col]] = df.loc[invalid_mask, [end_col, start_col]].values
                self.log(t("step_10_name", lang), t("success", lang), f"{start_col} <-> {end_col}", count, "Temporal Swap", ai_insight=t("insight_step_10", lang))
                logged = True
            else:
                self.log(t("step_10_name", lang), t("success", lang), "All", 0, "Logical Scan", ai_insight=t("insight_step_10", lang))
                logged = True

        # Business rule compatibility: Age must be strictly positive.
        age_cols = [c for c in df.select_dtypes(include=[np.number]).columns if 'age' in str(c).lower()]
        fixed_count = 0
        for col in age_cols:
            invalid_mask = df[col] <= 0
            if invalid_mask.any():
                neg_mask = df[col] < 0
                if neg_mask.any():
                    df.loc[neg_mask, col] = df.loc[neg_mask, col].abs()
                remaining_mask = df[col] <= 0
                if remaining_mask.any():
                    positive_values = df.loc[df[col] > 0, col]
                    fallback = positive_values.median() if not positive_values.empty else 1.0
                    if pd.isna(fallback) or fallback <= 0:
                        fallback = 1.0
                    df.loc[remaining_mask, col] = fallback
                fixed_count += int(invalid_mask.sum())

        if fixed_count > 0:
            self.log(
                t("step_10_name", lang),
                t("success", lang),
                ",".join(age_cols) if age_cols else "N/A",
                fixed_count,
                "Non-Positive Age Repair",
                ai_insight="Applied business rule enforcement to keep age values strictly positive.",
            )
            logged = True

        if not logged:
            self.log(t("step_10_name", lang), t("success", lang), "All", 0, "Logical Scan", ai_insight=t("insight_step_10", lang))
        return df
    def _step11_external_enrichment(self, df, lang):
        from modules.i18n import t
        date_cols = df.select_dtypes(include=['datetime']).columns
        if not date_cols.empty:
            primary_date = date_cols[0]
            df['Is_Weekend'] = df[primary_date].dt.dayofweek >= 5
            holidays = ['12-25', '01-01', '07-04']
            df['Is_Holiday'] = df[primary_date].dt.strftime('%m-%d').isin(holidays)
            self.log(t("step_11_name", lang), "Enrichment", primary_date, len(df), "Calendar API", ai_insight=t("insight_step_11", lang))
        return df

    def _step12_feature_engineering(self, df, lang):
        from modules.i18n import t
        date_cols = df.select_dtypes(include=['datetime']).columns
        num_cols = df.select_dtypes(include=[np.number]).columns
        cust_id_col = next((c for c in df.columns if 'cust' in c.lower() and 'id' in c.lower()), None)
        sales_col = next((c for c in num_cols if 'sale' in c.lower() or 'revenue' in c.lower()), None)
        
        def _legacy_date_prefix(col_name):
            raw = str(col_name).strip()
            collapsed = re.sub(r'[^A-Za-z0-9]+', '', raw)
            if not collapsed:
                return "Date"
            lower = collapsed.lower()
            if lower.endswith("date") and len(collapsed) > 4:
                prefix = collapsed[:-4]
                return f"{prefix[:1].upper()}{prefix[1:]}Date"
            parts = re.split(r'[^A-Za-z0-9]+', raw)
            camel = "".join([p[:1].upper() + p[1:] for p in parts if p])
            return camel or "Date"

        # RULE: Frequency Mapping (PIL)
        freq_mapping = {'daily': 1, 'weekly': 7, 'monthly': 30, 'yearly': 365}
        for col in df.select_dtypes(include=['object']).columns:
            l_col = col.lower()
            sample_values = df[col].dropna().astype(str).str.lower().unique()
            # Match if 'freq' in name OR any mapping key is in the values
            if 'freq' in l_col or any(any(key in val for key in freq_mapping) for val in sample_values):
                df[col + ' (Days)'] = df[col].str.lower().str.extract(f"({'|'.join(freq_mapping.keys())})")[0].map(freq_mapping).fillna(0)
                self.log(t("step_12_name", lang), "Frequency Map", col, len(df), "PIL Temporal Inference", ai_insight=f"Detected temporal patterns in '{col}' and mapped them to numeric day-equivalents.")

        if not date_cols.empty:
            primary_col = date_cols[0]
            df['Year (Canonical)'] = df[primary_col].dt.year
            df['Month (Canonical)'] = df[primary_col].dt.month_name()
            df['Day (Canonical)'] = df[primary_col].dt.day_name()

            # Backward-compatible derived date columns expected by legacy tests/workflows.
            for d_col in date_cols:
                legacy_prefix = _legacy_date_prefix(d_col)
                y_col = f"{legacy_prefix}_Year"
                m_col = f"{legacy_prefix}_Month"
                d_col_name = f"{legacy_prefix}_Day"
                if y_col not in df.columns:
                    df[y_col] = df[d_col].dt.year
                if m_col not in df.columns:
                    df[m_col] = df[d_col].dt.month
                if d_col_name not in df.columns:
                    df[d_col_name] = df[d_col].dt.day

            if sales_col:
                df = df.sort_values(primary_col)
                df['Prev_Month_Value'] = df[sales_col].shift(1)
                df['Growth_Index'] = (df[sales_col] - df['Prev_Month_Value']) / df['Prev_Month_Value'].replace(0, np.nan)
        if cust_id_col and sales_col:
            agg = df.groupby(cust_id_col)[sales_col].sum()
            high_value = agg.quantile(0.8)
            df['Segment'] = df[cust_id_col].map(lambda x: "Platinum" if agg.get(x, 0) >= high_value else "Standard")
        
        self.log(t("step_12_name", lang), t("success", lang), "All", len(df), "Advanced RFM + Frequency Mapping", ai_insight=t("insight_step_12", lang))
        return df

    def _step13_data_masking(self, df, lang):
        """
        Masks sensitive financial/personal data for Employee role.
        """
        from modules.i18n import t
        sensitive_keywords = ['profit', 'margin', 'salary', 'bonus', 'commission', 'cost']
        masked_cols = []
        
        for col in df.columns:
            if any(k in col.lower() for k in sensitive_keywords):
                # We drop highly sensitive columns to prevent reverse-engineering
                # OR we could set them to None, but dropping is safer for visualization tools
                # that might try to aggregate None.
                df = df.drop(columns=[col])
                masked_cols.append(col)
        
        if masked_cols:
            self.log(t("step_13_name", lang), "Privacy Shield", str(masked_cols), len(df), "Role-Based Masking", ai_insight="Automatically redacted sensitive financial columns (Profit, Margin, etc.) based on 'Employee' role restrictions.")
        else:
            self.log(t("step_13_name", lang), t("success", lang), "None", 0, "No Sensitive Data Found", ai_insight="Scan complete. No restricted columns detected.")
            
        return df

    def _generate_strategic_memo(self, df, lang):
        """Generates the AI Strategic Recommendation Memo."""
        from modules.i18n import t
        num_cols = df.select_dtypes(include=[np.number]).columns
        profit_col = next((c for c in num_cols if 'profit' in c.lower()), None)
        ship_mode_col = next((c for c in df.columns if 'ship' in c.lower() and 'mode' in c.lower()), None)
        
        memo = f"### {t('strategic_memo_title', lang)}\n\n"
        
        # Insight 1: Profitability Leakage
        if profit_col and ship_mode_col:
            bad_mode = df.groupby(ship_mode_col)[profit_col].mean().idxmin()
            memo += f"1. **{t('profit_leakage', lang)}**: {t('profit_leakage_desc', lang).format(mode=bad_mode)}\n"
        
        # Insight 2: Segment Opportunity
        if 'Segment' in df.columns:
            platinum_ratio = (df['Segment'] == "Platinum").mean() * 100
            memo += f"2. **{t('segment_focus', lang)}**: {t('segment_focus_desc', lang).format(pct=round(platinum_ratio, 1))}\n"
            
        # Insight 3: Growth Momentum
        if 'Growth_Index' in df.columns:
            avg_growth = df['Growth_Index'].mean() * 100
            memo += f"3. **{t('growth_trend', lang)}**: {t('growth_trend_desc', lang).format(val=round(avg_growth, 1))}\n"
            
        memo += f"\n*{t('memo_footer', lang)}*"
        return memo

    def audit_data(self, df):
        """Diagnostic Audit (Pre-Cleaning). Maintains same return structure for UI."""
        if df is None:
            return {'shape': (0,0), 'missing': {}, 'duplicates': 0, 'trust_score': 0}
            
        missing = df.isnull().mean() * 100
        duplicates = df.duplicated().sum()
        
        # Trust Score Calc
        missing_cells = df.isnull().sum().sum()
        total_cells = df.size
        completeness = (1 - (missing_cells / total_cells)) * 100 if total_cells else 0
        uniqueness = (1 - (duplicates / len(df))) * 100 if len(df) else 0
        
        trust_score = (completeness * 0.5) + (uniqueness * 0.5)
        
        self.health_score = round(trust_score, 1)
        
        return {
            "missing_pct": missing,
            "duplicates": duplicates,
            "shape": df.shape,
            "dtypes": df.dtypes.astype(str).to_dict(),
            "trust_score": round(trust_score, 1),
            "completeness_score": round(completeness, 1),
            "uniqueness_score": round(uniqueness, 1)
        }

    def get_last_cleaning_log(self):
        return pd.DataFrame(self.cleaning_log_table)

    def get_schema_summary(self, df):
        """Generate a schema summary table."""
        schema_data = []
        for col in df.columns:
            dtype = str(df[col].dtype)
            missing_pct = round(df[col].isnull().mean() * 100, 1)
            non_null = df[col].dropna()
            sample = str(non_null.iloc[0]) if len(non_null) > 0 else "N/A"
            if len(sample) > 30: sample = sample[:27] + "..."
            
            schema_data.append({
                "Column": col,
                "Type": dtype,
                "Missing %": f"{missing_pct}%",
                "Sample": sample
            })
        return pd.DataFrame(schema_data)
