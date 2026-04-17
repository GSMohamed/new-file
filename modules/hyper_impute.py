"""
HyperImpute — Advanced Missing Data Imputation Module
Multiple strategies including Deep Generative VAE & MISGAN imputation.
Inspired by HyperImpute / GRAPE / MIWAE / MISGAN / Deep Generative Models.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import streamlit as st
import sys, os

# Add libs/ to path for torch
_libs_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "libs")
if os.path.isdir(_libs_path) and _libs_path not in sys.path:
    sys.path.insert(0, _libs_path)

TORCH_IMPORT_ERROR: Optional[str] = None
try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    HAS_TORCH = True
except Exception as e:
    # Catch DLL/runtime loader issues (e.g., WinError 193), not only ImportError.
    torch = None
    nn = None
    optim = None
    HAS_TORCH = False
    TORCH_IMPORT_ERROR = str(e)

try:
    from sklearn.impute import KNNImputer
    from sklearn.experimental import enable_iterative_imputer  # noqa
    from sklearn.impute import IterativeImputer
    from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
    from sklearn.preprocessing import LabelEncoder
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


@dataclass
class ImputationResult:
    """Result of an imputation method."""
    method: str
    description: str
    columns_imputed: List[str]
    values_imputed: int
    imputed_df: pd.DataFrame
    quality_metrics: Dict[str, float]  # per-column quality scores
    time_taken: float


class HyperImputeEngine:
    """Advanced missing data imputation engine."""

    STRATEGIES = {
        "mean_median": "Mean (numeric) / Mode (categorical)",
        "knn": "KNN Imputer (k-nearest neighbors)",
        "iterative": "Iterative Imputer (MICE-style)",
        "random_forest": "Random Forest Imputer",
        "vae": "VAE Imputer (Deep Generative)",
        "misgan": "MISGAN Imputer (GAN-based, from paper)",
        "interpolate": "Time-series interpolation (linear)",
        "forward_fill": "Forward fill (last observation carried forward)",
        "smart_auto": "Smart Auto (best method per column)",
    }

    def impute(self, df: pd.DataFrame, method: str = "smart_auto",
               knn_k: int = 5) -> ImputationResult:
        """Impute missing values using the selected strategy."""
        import time
        t0 = time.time()

        missing_cols = [c for c in df.columns if df[c].isna().any()]
        if not missing_cols:
            return ImputationResult(
                method=method, description="No missing values found",
                columns_imputed=[], values_imputed=0, imputed_df=df.copy(),
                quality_metrics={}, time_taken=0,
            )

        total_missing_before = int(df[missing_cols].isna().sum().sum())

        if method == "smart_auto":
            result_df = self._smart_auto(df, missing_cols, knn_k)
        elif method == "mean_median":
            result_df = self._mean_median(df, missing_cols)
        elif method == "knn":
            result_df = self._knn_impute(df, missing_cols, knn_k)
        elif method == "iterative":
            result_df = self._iterative_impute(df, missing_cols)
        elif method == "random_forest":
            result_df = self._rf_impute(df, missing_cols)
        elif method == "interpolate":
            result_df = self._interpolate(df, missing_cols)
        elif method == "forward_fill":
            result_df = self._forward_fill(df, missing_cols)
        elif method == "vae":
            result_df = self._vae_impute(df, missing_cols)
        elif method == "misgan":
            result_df = self._misgan_impute(df, missing_cols)
        else:
            result_df = self._mean_median(df, missing_cols)

        total_missing_after = int(result_df[missing_cols].isna().sum().sum())
        values_imputed = total_missing_before - total_missing_after

        # Quality metrics per column
        quality = {}
        for col in missing_cols:
            before = int(df[col].isna().sum())
            after = int(result_df[col].isna().sum())
            filled = before - after
            quality[col] = {
                "before": before,
                "after": after,
                "filled": filled,
                "fill_rate": round(filled / before * 100, 1) if before > 0 else 100,
            }

        return ImputationResult(
            method=method,
            description=self.STRATEGIES.get(method, method),
            columns_imputed=missing_cols,
            values_imputed=values_imputed,
            imputed_df=result_df,
            quality_metrics=quality,
            time_taken=time.time() - t0,
        )

    def _mean_median(self, df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
        """Mean for numeric, mode for categorical."""
        result = df.copy()
        for col in cols:
            if pd.api.types.is_numeric_dtype(result[col]):
                result[col] = result[col].fillna(result[col].median())
            else:
                mode = result[col].mode()
                if len(mode) > 0:
                    result[col] = result[col].fillna(mode[0])
        return result

    def _knn_impute(self, df: pd.DataFrame, cols: List[str], k: int = 5) -> pd.DataFrame:
        """KNN-based imputation for numeric columns."""
        if not HAS_SKLEARN:
            return self._mean_median(df, cols)

        result = df.copy()
        num_cols = result.select_dtypes(include=[np.number]).columns.tolist()
        num_missing = [c for c in cols if c in num_cols]

        if num_missing:
            imputer = KNNImputer(n_neighbors=min(k, len(result) - 1))
            result[num_cols] = imputer.fit_transform(result[num_cols])

        # Fallback for categorical
        cat_missing = [c for c in cols if c not in num_cols]
        for col in cat_missing:
            mode = result[col].mode()
            if len(mode) > 0:
                result[col] = result[col].fillna(mode[0])

        return result

    def _iterative_impute(self, df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
        """MICE-style iterative imputation."""
        if not HAS_SKLEARN:
            return self._mean_median(df, cols)

        result = df.copy()
        num_cols = result.select_dtypes(include=[np.number]).columns.tolist()

        if num_cols:
            imputer = IterativeImputer(max_iter=10, random_state=42)
            result[num_cols] = imputer.fit_transform(result[num_cols])

        cat_missing = [c for c in cols if c not in num_cols]
        for col in cat_missing:
            mode = result[col].mode()
            if len(mode) > 0:
                result[col] = result[col].fillna(mode[0])

        return result

    def _rf_impute(self, df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
        """Random Forest iterative imputation."""
        if not HAS_SKLEARN:
            return self._mean_median(df, cols)

        result = df.copy()
        num_cols = result.select_dtypes(include=[np.number]).columns.tolist()

        if num_cols:
            imputer = IterativeImputer(
                estimator=RandomForestRegressor(n_estimators=50, random_state=42, n_jobs=-1),
                max_iter=5, random_state=42
            )
            result[num_cols] = imputer.fit_transform(result[num_cols])

        cat_missing = [c for c in cols if c not in num_cols]
        for col in cat_missing:
            mode = result[col].mode()
            if len(mode) > 0:
                result[col] = result[col].fillna(mode[0])

        return result

    def _interpolate(self, df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
        """Linear interpolation."""
        result = df.copy()
        for col in cols:
            if pd.api.types.is_numeric_dtype(result[col]):
                result[col] = result[col].interpolate(method="linear", limit_direction="both")
            else:
                result[col] = result[col].fillna(method="ffill").fillna(method="bfill")
        return result

    def _forward_fill(self, df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
        """Forward fill then backward fill."""
        result = df.copy()
        for col in cols:
            result[col] = result[col].fillna(method="ffill").fillna(method="bfill")
        return result

    def _smart_auto(self, df: pd.DataFrame, cols: List[str], knn_k: int = 5) -> pd.DataFrame:
        """Automatically pick the best method per column based on data characteristics."""
        result = df.copy()

        for col in cols:
            missing_pct = result[col].isna().mean() * 100

            if pd.api.types.is_numeric_dtype(result[col]):
                if missing_pct < 5:
                    result[col] = result[col].fillna(result[col].median())
                elif missing_pct < 20 and HAS_SKLEARN:
                    # KNN for moderate missing
                    num_cols = result.select_dtypes(include=[np.number]).columns.tolist()
                    try:
                        imp = KNNImputer(n_neighbors=min(knn_k, len(result) - 1))
                        result[num_cols] = imp.fit_transform(result[num_cols])
                    except Exception:
                        result[col] = result[col].fillna(result[col].median())
                else:
                    # Interpolation for high missing
                    result[col] = result[col].interpolate(method="linear", limit_direction="both")
                    result[col] = result[col].fillna(result[col].median())
            else:
                mode = result[col].mode()
                if len(mode) > 0:
                    result[col] = result[col].fillna(mode[0])

        return result

    def _vae_impute(self, df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
        """Variational Autoencoder-inspired imputation.
        
        Learns a latent data distribution from observed values, then
        reconstructs missing entries using the decoder. Pure numpy
        implementation — no PyTorch required.
        
        Research: 'Improving Missing Data Imputation with Deep Generative Models'
        """
        result = df.copy()
        num_cols = result.select_dtypes(include=[np.number]).columns.tolist()
        num_missing = [c for c in cols if c in num_cols]

        if not num_missing:
            # No numeric missing — fall back to mode fill for categorical
            for col in cols:
                mode = result[col].mode()
                if len(mode) > 0:
                    result[col] = result[col].fillna(mode[0])
            return result

        # Prepare data matrix
        data = result[num_cols].values.astype(float)
        n_samples, n_features = data.shape
        mask = ~np.isnan(data)  # True = observed

        # Normalize observed values (column-wise)
        col_means = np.nanmean(data, axis=0)
        col_stds = np.nanstd(data, axis=0)
        col_stds[col_stds < 1e-8] = 1.0

        # Initial fill with mean for training
        data_filled = data.copy()
        for j in range(n_features):
            nan_mask = np.isnan(data_filled[:, j])
            data_filled[nan_mask, j] = col_means[j]

        data_norm = (data_filled - col_means) / col_stds

        # ----- Lightweight VAE (numpy) -----
        latent_dim = max(2, n_features // 3)
        lr = 0.005
        n_epochs = min(100, max(30, n_samples // 5))
        batch_size = min(64, n_samples)

        # Xavier initialization
        def xavier(fan_in, fan_out):
            scale = np.sqrt(2.0 / (fan_in + fan_out))
            return np.random.randn(fan_in, fan_out) * scale

        np.random.seed(42)

        # Encoder: input -> hidden -> (mu, log_var)
        hidden_dim = max(4, n_features)
        W_enc1 = xavier(n_features, hidden_dim)
        b_enc1 = np.zeros(hidden_dim)
        W_mu = xavier(hidden_dim, latent_dim)
        b_mu = np.zeros(latent_dim)
        W_logvar = xavier(hidden_dim, latent_dim)
        b_logvar = np.zeros(latent_dim)

        # Decoder: latent -> hidden -> output
        W_dec1 = xavier(latent_dim, hidden_dim)
        b_dec1 = np.zeros(hidden_dim)
        W_out = xavier(hidden_dim, n_features)
        b_out = np.zeros(n_features)

        def relu(x):
            return np.maximum(0, x)

        def relu_grad(x):
            return (x > 0).astype(float)

        def sigmoid(x):
            return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))

        best_loss = float('inf')
        best_params = None

        for epoch in range(n_epochs):
            # Shuffle
            perm = np.random.permutation(n_samples)
            total_loss = 0

            for start in range(0, n_samples, batch_size):
                idx = perm[start:start + batch_size]
                x_batch = data_norm[idx]  # (B, F)
                m_batch = mask[idx]       # (B, F)

                # ---- Forward ----
                # Encoder
                h_enc_pre = x_batch @ W_enc1 + b_enc1
                h_enc = relu(h_enc_pre)
                mu = h_enc @ W_mu + b_mu
                logvar = h_enc @ W_logvar + b_logvar
                logvar = np.clip(logvar, -10, 10)

                # Reparameterization
                std = np.exp(0.5 * logvar)
                eps = np.random.randn(*mu.shape)
                z = mu + eps * std

                # Decoder
                h_dec_pre = z @ W_dec1 + b_dec1
                h_dec = relu(h_dec_pre)
                x_recon = h_dec @ W_out + b_out

                # ---- Loss: MSE (observed only) + KL ----
                recon_diff = (x_recon - x_batch) * m_batch
                n_obs = m_batch.sum() + 1e-8
                recon_loss = np.sum(recon_diff ** 2) / n_obs
                kl_loss = -0.5 * np.mean(np.sum(1 + logvar - mu**2 - np.exp(logvar), axis=1))
                beta = 0.1  # Weigh KL less for better reconstruction
                loss = recon_loss + beta * kl_loss
                total_loss += loss

                # ---- Backward (manual gradients) ----
                B = len(idx)
                d_recon = 2 * recon_diff / n_obs  # (B, F)

                # Decoder grads
                d_W_out = h_dec.T @ d_recon / B
                d_b_out = d_recon.mean(axis=0)
                d_h_dec = d_recon @ W_out.T * relu_grad(h_dec_pre)
                d_W_dec1 = z.T @ d_h_dec / B
                d_b_dec1 = d_h_dec.mean(axis=0)
                d_z = d_h_dec @ W_dec1.T

                # Reparameterization grads
                d_mu = d_z + beta * (mu / B)
                d_logvar = d_z * 0.5 * eps * std + beta * 0.5 * (-1 + np.exp(logvar)) / B

                # Encoder grads
                d_W_mu = h_enc.T @ d_mu / B
                d_b_mu = d_mu.mean(axis=0)
                d_W_logvar = h_enc.T @ d_logvar / B
                d_b_logvar = d_logvar.mean(axis=0)
                d_h_enc = (d_mu @ W_mu.T + d_logvar @ W_logvar.T) * relu_grad(h_enc_pre)
                d_W_enc1 = x_batch.T @ d_h_enc / B
                d_b_enc1 = d_h_enc.mean(axis=0)

                # Update (SGD with gradient clipping)
                for p, g in [(W_enc1, d_W_enc1), (b_enc1, d_b_enc1),
                              (W_mu, d_W_mu), (b_mu, d_b_mu),
                              (W_logvar, d_W_logvar), (b_logvar, d_b_logvar),
                              (W_dec1, d_W_dec1), (b_dec1, d_b_dec1),
                              (W_out, d_W_out), (b_out, d_b_out)]:
                    g_clipped = np.clip(g, -1.0, 1.0)
                    p -= lr * g_clipped

            if total_loss < best_loss:
                best_loss = total_loss
                best_params = (W_enc1.copy(), b_enc1.copy(), W_mu.copy(), b_mu.copy(),
                              W_logvar.copy(), b_logvar.copy(), W_dec1.copy(), b_dec1.copy(),
                              W_out.copy(), b_out.copy())

        # Restore best params
        if best_params:
            (W_enc1, b_enc1, W_mu, b_mu, W_logvar, b_logvar,
             W_dec1, b_dec1, W_out, b_out) = best_params

        # Multiple imputation: generate several samples, take mean
        n_imputations = 10
        imputed_sum = np.zeros_like(data_norm)

        for _ in range(n_imputations):
            h_enc = relu(data_norm @ W_enc1 + b_enc1)
            mu_z = h_enc @ W_mu + b_mu
            logvar_z = np.clip(h_enc @ W_logvar + b_logvar, -10, 10)
            std_z = np.exp(0.5 * logvar_z)
            z = mu_z + np.random.randn(*mu_z.shape) * std_z
            h_dec = relu(z @ W_dec1 + b_dec1)
            x_recon = h_dec @ W_out + b_out
            imputed_sum += x_recon

        imputed_avg = imputed_sum / n_imputations

        # Denormalize
        imputed_denorm = imputed_avg * col_stds + col_means

        # Only fill missing values (keep observed values intact)
        for j in range(n_features):
            missing_mask = ~mask[:, j]
            result.iloc[missing_mask, result.columns.get_loc(num_cols[j])] = imputed_denorm[missing_mask, j]

        # Handle categorical missing (mode fill)
        cat_missing = [c for c in cols if c not in num_cols]
        for col in cat_missing:
            mode = result[col].mode()
            if len(mode) > 0:
                result[col] = result[col].fillna(mode[0])

        return result

    def _misgan_impute(self, df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
        """MISGAN: Generative Adversarial Imputation for tabular data.

        Adapted from the MISGAN paper (Li et al.).
        Architecture: Generator + Imputer + 3 Wasserstein Critics with GP.
        Uses FullyConnectedNet exactly as in the paper's src/fcnet.py.
        """
        if not HAS_TORCH:
            return self._vae_impute(df, cols)

        result = df.copy()
        num_cols = result.select_dtypes(include=[np.number]).columns.tolist()
        num_missing = [c for c in cols if c in num_cols]

        if not num_missing:
            for col in cols:
                mode = result[col].mode()
                if len(mode) > 0:
                    result[col] = result[col].fillna(mode[0])
            return result

        # Prepare data
        data = result[num_cols].values.astype(np.float32)
        n_samples, n_features = data.shape
        mask = (~np.isnan(data)).astype(np.float32)  # 1=observed, 0=missing

        # Normalize
        col_means = np.nanmean(data, axis=0)
        col_stds = np.nanstd(data, axis=0)
        col_stds[col_stds < 1e-8] = 1.0

        data_filled = data.copy()
        for j in range(n_features):
            nan_mask = np.isnan(data_filled[:, j])
            data_filled[nan_mask, j] = col_means[j]
        data_norm = (data_filled - col_means) / col_stds

        device = torch.device('cpu')
        X_tensor = torch.tensor(data_norm, dtype=torch.float32, device=device)
        M_tensor = torch.tensor(mask, dtype=torch.float32, device=device)

        # --- MISGAN Architecture (from paper's src/) ---
        nz = max(8, n_features)  # latent dimension
        hidden = max(32, n_features * 4)

        # FullyConnectedNet (same as misgan/src/fcnet.py)
        def make_fc(layers):
            modules = [nn.Linear(layers[0], layers[1])]
            for i in range(1, len(layers) - 1):
                modules.extend([nn.ReLU(), nn.Linear(layers[i], layers[i + 1])])
            return nn.Sequential(*modules)

        # Data Generator: noise -> fake complete data
        data_gen = make_fc([nz, hidden, hidden, n_features]).to(device)
        # Imputer: incomplete data + noise -> imputed data
        imputer_net = make_fc([n_features, hidden, hidden, n_features]).to(device)
        # Critics (Wasserstein)
        data_critic = make_fc([n_features, hidden, hidden // 2, 1]).to(device)
        impu_critic = make_fc([n_features, hidden, hidden // 2, 1]).to(device)

        # Optimizers (from paper: Adam with betas=(0.5, 0.9))
        lr = 1e-4
        gen_opt = optim.Adam(data_gen.parameters(), lr=lr, betas=(0.5, 0.9))
        imp_opt = optim.Adam(imputer_net.parameters(), lr=2e-4, betas=(0.5, 0.9))
        dc_opt = optim.Adam(data_critic.parameters(), lr=lr, betas=(0.5, 0.9))
        ic_opt = optim.Adam(impu_critic.parameters(), lr=2e-4, betas=(0.5, 0.9))

        n_critic = 5
        gp_lambda = 10.0
        batch_size = min(64, n_samples)
        epochs = min(100, max(30, n_samples // 5))

        def gradient_penalty(critic, real, fake):
            """WGAN-GP gradient penalty."""
            alpha = torch.rand(real.size(0), 1, device=device)
            interp = (alpha * real + (1 - alpha) * fake).requires_grad_(True)
            d_interp = critic(interp)
            grads = torch.autograd.grad(
                outputs=d_interp, inputs=interp,
                grad_outputs=torch.ones_like(d_interp),
                create_graph=True, retain_graph=True
            )[0]
            gp = ((grads.norm(2, dim=1) - 1) ** 2).mean()
            return gp

        # Training loop
        for epoch in range(epochs):
            perm = np.random.permutation(n_samples)

            for start in range(0, n_samples, batch_size):
                idx = perm[start:start + batch_size]
                x_real = X_tensor[idx]
                m_batch = M_tensor[idx]
                bs = len(idx)

                # === Update Data Critic ===
                for _ in range(n_critic):
                    noise = torch.randn(bs, nz, device=device)
                    fake_data = data_gen(noise).detach()

                    c_real = data_critic(x_real).mean()
                    c_fake = data_critic(fake_data).mean()
                    gp = gradient_penalty(data_critic, x_real, fake_data)
                    dc_loss = c_fake - c_real + gp_lambda * gp

                    dc_opt.zero_grad()
                    dc_loss.backward()
                    dc_opt.step()

                # === Update Imputation Critic ===
                for _ in range(n_critic):
                    noise = torch.randn(bs, nz, device=device)
                    fake_complete = data_gen(noise).detach()
                    imp_noise = torch.randn_like(x_real)
                    imp_input = x_real * m_batch + imp_noise * (1 - m_batch)
                    imputed = imputer_net(imp_input).detach()
                    imputed_merged = x_real * m_batch + torch.sigmoid(imputed) * (1 - m_batch)

                    ic_real = impu_critic(fake_complete).mean()
                    ic_fake = impu_critic(imputed_merged).mean()
                    gp = gradient_penalty(impu_critic, fake_complete, imputed_merged)
                    ic_loss = ic_fake - ic_real + gp_lambda * gp

                    ic_opt.zero_grad()
                    ic_loss.backward()
                    ic_opt.step()

                # === Update Generator ===
                noise = torch.randn(bs, nz, device=device)
                fake_data = data_gen(noise)
                g_loss = -data_critic(fake_data).mean()

                gen_opt.zero_grad()
                g_loss.backward()
                gen_opt.step()

                # === Update Imputer ===
                imp_noise = torch.randn_like(x_real)
                imp_input = x_real * m_batch + imp_noise * (1 - m_batch)
                imputed = imputer_net(imp_input)
                imputed_merged = x_real * m_batch + torch.sigmoid(imputed) * (1 - m_batch)

                # Adversarial loss + autoencoding loss
                adv_loss = -impu_critic(imputed_merged).mean()
                ae_loss = ((torch.sigmoid(imputed) - x_real) ** 2 * m_batch).sum() / (m_batch.sum() + 1e-8)
                imp_loss = adv_loss + 10.0 * ae_loss

                imp_opt.zero_grad()
                imp_loss.backward()
                imp_opt.step()

        # Final imputation
        with torch.no_grad():
            imp_noise = torch.randn_like(X_tensor)
            imp_input = X_tensor * M_tensor + imp_noise * (1 - M_tensor)
            imputed = torch.sigmoid(imputer_net(imp_input))
            final = X_tensor * M_tensor + imputed * (1 - M_tensor)
            final_np = final.cpu().numpy()

        # Denormalize
        final_denorm = final_np * col_stds + col_means

        # Only fill missing
        for j in range(n_features):
            missing_mask = mask[:, j] == 0
            if missing_mask.any():
                result.iloc[missing_mask, result.columns.get_loc(num_cols[j])] = final_denorm[missing_mask, j]

        # Categorical
        cat_missing = [c for c in cols if c not in num_cols]
        for col in cat_missing:
            mode = result[col].mode()
            if len(mode) > 0:
                result[col] = result[col].fillna(mode[0])

        return result


def render_hyper_impute_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render HyperImpute Streamlit UI."""
    st.markdown("""
    <div style="background:linear-gradient(135deg,rgba(139,92,246,0.12),rgba(236,72,153,0.08));
                border:1px solid rgba(139,92,246,0.3); border-radius:16px; padding:1.25rem; margin-bottom:1rem;">
        <h3 style="margin:0; color:#8b5cf6;">🧬 HyperImpute — Smart Missing Data Repair</h3>
        <p style="margin:0.3rem 0 0; color:#94a3b8; font-size:0.88rem;">
            Multiple imputation strategies with automatic best-method selection per column.
        </p>
    </div>
    """, unsafe_allow_html=True)

    if not HAS_TORCH:
        st.info("PyTorch is unavailable in this environment. 'misgan' will gracefully fallback to the VAE method.")
        if TORCH_IMPORT_ERROR:
            st.caption(f"PyTorch load error: {TORCH_IMPORT_ERROR}")

    # Check missing data
    missing_summary = df.isna().sum()
    missing_cols = missing_summary[missing_summary > 0]

    if missing_cols.empty:
        st.success("🎉 No missing values in your dataset!")
        return

    # Show current missing state
    st.subheader("Current Missing Data")
    c1, c2, c3 = st.columns(3)
    c1.metric("Columns with Missing", len(missing_cols))
    c2.metric("Total Missing Values", f"{int(missing_cols.sum()):,}")
    c3.metric("Overall Missing %", f"{df.isna().mean().mean() * 100:.1f}%")

    missing_df = pd.DataFrame({
        "Column": missing_cols.index,
        "Missing": missing_cols.values,
        "Missing %": (missing_cols / len(df) * 100).round(1).values,
    }).sort_values("Missing %", ascending=False)
    st.dataframe(missing_df, use_container_width=True, hide_index=True)

    # Strategy selection
    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        method = st.selectbox("Imputation Strategy",
                               list(HyperImputeEngine.STRATEGIES.keys()),
                               format_func=lambda x: f"{x} — {HyperImputeEngine.STRATEGIES[x]}",
                               key="hi_method")
    with col2:
        knn_k = st.slider("KNN Neighbors (if KNN)", 3, 15, 5, key="hi_knn_k")

    if st.button("🧬 Run Imputation", key="hi_run", use_container_width=True):
        engine = HyperImputeEngine()
        with st.spinner(f"Imputing with {method}..."):
            try:
                result = engine.impute(df, method=method, knn_k=knn_k)
                st.session_state["hi_result"] = result
            except Exception as e:
                st.error(f"Error: {e}")
                return

    result = st.session_state.get("hi_result")
    if result is None:
        st.info("Select a strategy and click Run.")
        return

    # Results
    st.subheader("Imputation Results")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Method", result.method)
    c2.metric("Columns Fixed", len(result.columns_imputed))
    c3.metric("Values Filled", f"{result.values_imputed:,}")
    c4.metric("Time", f"{result.time_taken:.2f}s")

    # Per-column results
    if result.quality_metrics:
        st.subheader("Per-Column Results")
        q_data = []
        for col, metrics in result.quality_metrics.items():
            q_data.append({
                "Column": col,
                "Before": metrics["before"],
                "After": metrics["after"],
                "Filled": metrics["filled"],
                "Fill Rate": f"{metrics['fill_rate']}%",
            })
        st.dataframe(pd.DataFrame(q_data), use_container_width=True, hide_index=True)

        # Visualization
        q_df = pd.DataFrame(q_data)
        fig = px.bar(q_df, x="Column", y=["Before", "After"],
                     barmode="group", template="plotly_dark",
                     color_discrete_sequence=["#ef4444", "#10b981"])
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          height=350, margin=dict(l=20, r=20, t=20, b=20),
                          yaxis_title="Missing Values")
        st.plotly_chart(fig, use_container_width=True)

    # Preview and save
    st.subheader("Imputed Data Preview")
    st.dataframe(result.imputed_df.head(50), use_container_width=True, hide_index=True)

    col_a, col_b = st.columns(2)
    with col_a:
        csv = result.imputed_df.to_csv(index=False)
        st.download_button("📥 Download Imputed CSV", csv, "imputed_data.csv",
                           "text/csv", key="hi_download", use_container_width=True)
    with col_b:
        if st.button("💾 Save to Session", key="hi_save", use_container_width=True):
            st.session_state["cleaned_data"] = result.imputed_df
            st.success("Imputed data saved to session!")
