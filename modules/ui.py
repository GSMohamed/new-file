import pandas as pd
import streamlit as st
import base64
import threading
import time
import uuid
import textwrap
from typing import Optional, List, Dict, Any

def get_css(theme):
    """
    Returns CSS for the selected theme. Specific component styles only.
    Global styles are managed by assets/style.css.
    """
    common_css = """
        .conflict-card {
            background: rgba(239, 68, 68, 0.1);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(239, 68, 68, 0.3);
            box-shadow: 0 4px 15px rgba(239, 68, 68, 0.1);
            padding: 15px;
            border-radius: 12px;
            margin-bottom: 15px;
            color: #fca5a5;
        }
        .fingerprint-tag {
            background: rgba(16, 185, 129, 0.1);
            border: 1px solid rgba(16, 185, 129, 0.4);
            color: #6ee7b7;
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 0.8rem;
            font-weight: 600;
        }
        /* AI Insight Card Luxury Style (Glassmorphism + Neon) */
        .insight-card {
            padding: 24px;
            border-radius: 16px;
            margin: 15px 0;
            background: rgba(15, 23, 42, 0.6);
            backdrop-filter: blur(16px);
            border: 1px solid rgba(59, 130, 246, 0.2);
            border-right: 4px solid #3b82f6;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3), inset 0 0 20px rgba(59, 130, 246, 0.05);
            transition: all 0.3s ease;
            direction: rtl;
            text-align: right;
            color: #f1f5f9;
        }
        .insight-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 25px rgba(0,0,0,0.4), 0 0 15px rgba(59, 130, 246, 0.2);
        }
        .insight-card.warning {
            border-right-color: #f59e0b;
            border-color: rgba(245, 158, 11, 0.2);
            background: rgba(30, 41, 59, 0.7);
        }
        .insight-card.success {
            border-right-color: #10b981;
            border-color: rgba(16, 185, 129, 0.2);
            background: rgba(30, 41, 59, 0.7);
        }
        .insight-card h4 {
            margin-top: 0;
            color: #f8fafc;
            display: flex;
            align-items: center;
            gap: 12px;
            font-weight: 700;
        }
        /* Glowing Gold Badge Animation */
        @keyframes gold-glow {
            0% { box-shadow: 0 0 5px #ffd700; transform: scale(1); }
            50% { box-shadow: 0 0 20px #ffae00; transform: scale(1.05); }
            100% { box-shadow: 0 0 5px #ffd700; transform: scale(1); }
        }
        .gold-standard-badge {
            background: linear-gradient(135deg, #ffd700 0%, #ffae00 100%);
            color: #000 !important;
            padding: 10px 20px;
            border-radius: 50px;
            font-weight: 800;
            display: inline-block;
            animation: gold-glow 2s infinite;
            border: 2px solid #fff;
            text-align: center;
            margin: 10px 0;
        }

        /* Cyber Stepper - Ultra Premium Progress UI */
        .cyber-container {
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.95) 0%, rgba(30, 41, 59, 0.95) 100%);
            backdrop-filter: blur(20px);
            border: 2px solid rgba(102, 126, 234, 0.3);
            border-radius: 24px;
            padding: 40px;
            margin: 30px 0;
            box-shadow: 0 20px 60px rgba(0,0,0,0.4), inset 0 1px 0 rgba(255,255,255,0.1);
            position: relative;
            overflow: hidden;
            direction: rtl;
        }
        
        .cyber-container::before {
            content: '';
            position: absolute;
            top: 0; left: 0; width: 100%; height: 3px;
            background: linear-gradient(90deg, transparent, #667eea, #10b981, #667eea, transparent);
            animation: cyber-scan 2.5s linear infinite;
        }
        
        .cyber-container::after {
            content: '';
            position: absolute;
            top: 0; left: 0; right: 0; bottom: 0;
            background: radial-gradient(circle at 50% 50%, rgba(102, 126, 234, 0.1) 0%, transparent 50%);
            pointer-events: none;
        }
        
        @keyframes cyber-scan {
            0% { transform: translateX(-100%); }
            100% { transform: translateX(100%); }
        }
        
        .step-indicator {
            display: flex;
            justify-content: space-between;
            margin-bottom: 30px;
            position: relative;
            padding: 0 10px;
        }
        
        .step-node {
            width: 16px; height: 16px;
            border-radius: 50%;
            background: rgba(255,255,255,0.15);
            position: relative;
            z-index: 2;
            transition: all 0.5s cubic-bezier(0.4, 0, 0.2, 1);
            border: 2px solid rgba(255,255,255,0.2);
        }
        
        .step-node.active {
            background: linear-gradient(135deg, #667eea, #764ba2);
            box-shadow: 0 0 20px #667eea, 0 0 40px #667eea, 0 0 60px #667eea;
            transform: scale(1.8);
            border-color: #fff;
            animation: pulse-node 1.5s ease-in-out infinite;
        }
        
        @keyframes pulse-node {
            0%, 100% { box-shadow: 0 0 20px #667eea, 0 0 40px #667eea; }
            50% { box-shadow: 0 0 30px #667eea, 0 0 60px #667eea, 0 0 80px #667eea; }
        }
        
        .step-node.completed {
            background: linear-gradient(135deg, #10b981, #059669);
            box-shadow: 0 0 15px #10b981;
            border-color: #10b981;
            transform: scale(1.2);
        }
        
        .step-line {
            position: absolute;
            top: 7px; left: 10px; right: 10px; height: 3px;
            background: rgba(255,255,255,0.1);
            z-index: 1;
            border-radius: 2px;
        }
        
        .step-line-progress {
            height: 100%;
            background: linear-gradient(90deg, #667eea, #10b981);
            transition: width 0.8s cubic-bezier(0.4, 0, 0.2, 1);
            border-radius: 2px;
            box-shadow: 0 0 10px rgba(102, 126, 234, 0.5);
        }
        
        .cyber-status {
            text-align: center;
            margin-top: 20px;
        }
        
        .status-title {
            font-size: 2rem;
            font-weight: 800;
            color: #fff;
            text-shadow: 0 0 20px rgba(102, 126, 234, 0.8), 0 2px 4px rgba(0,0,0,0.3);
            margin-bottom: 10px;
            letter-spacing: 0.5px;
        }
        
        .status-subtitle {
            color: #94a3b8;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.95rem;
            letter-spacing: 2px;
            text-transform: uppercase;
            opacity: 0.9;
        }
        
        .heartbeat {
            display: inline-block;
            width: 12px; height: 12px;
            background: linear-gradient(135deg, #ef4444, #dc2626);
            border-radius: 50%;
            margin-left: 12px;
            animation: pulse-red 1.2s infinite;
            box-shadow: 0 0 10px #ef4444;
        }
        
        @keyframes pulse-red {
            0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.7); }
            70% { transform: scale(1); box-shadow: 0 0 0 15px rgba(239, 68, 68, 0); }
            100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(239, 68, 68, 0); }
        }
        
        /* Premium Dataframe Styling */
        [data-testid="stDataFrame"] {
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        }
        
        [data-testid="stDataFrame"] table {
            border-collapse: separate;
            border-spacing: 0;
        }
        
        [data-testid="stDataFrame"] thead th {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white !important;
            font-weight: 700;
            padding: 16px 12px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            font-size: 0.85rem;
        }
        
        [data-testid="stDataFrame"] tbody tr {
            transition: all 0.2s ease;
        }
        
        [data-testid="stDataFrame"] tbody tr:hover {
            background-color: rgba(102, 126, 234, 0.05);
            transform: scale(1.01);
        }
        
        [data-testid="stDataFrame"] tbody td {
            padding: 14px 12px;
            border-bottom: 1px solid rgba(102, 126, 234, 0.1);
        }
        
        /* Expander Premium Styling */
        [data-testid="stExpander"] {
            background: rgba(255, 255, 255, 0.8);
            backdrop-filter: blur(10px);
            border-radius: 12px;
            border: 1px solid rgba(102, 126, 234, 0.2);
            box-shadow: 0 4px 15px rgba(0,0,0,0.05);
            transition: all 0.3s ease;
        }
        
        [data-testid="stExpander"]:hover {
            box-shadow: 0 6px 25px rgba(102, 126, 234, 0.15);
            border-color: rgba(102, 126, 234, 0.3);
        }
        
        /* Toast Notifications */
        [data-testid="stToast"] {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 12px;
            box-shadow: 0 8px 32px rgba(102, 126, 234, 0.4);
            backdrop-filter: blur(10px);
        }
        
        /* Progress Bar */
        [data-testid="stProgress"] > div > div {
            background: linear-gradient(90deg, #667eea, #10b981);
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(102, 126, 234, 0.3);
        }
    """
    
    common_css = """
        <style>
            :root {
                --transition-speed: 0.4s;
            }
            * { transition: background-color var(--transition-speed) ease, color var(--transition-speed) ease, border-color var(--transition-speed) ease; }
            [data-testid="stSidebar"] { border-right: 1px solid var(--border-color); }
            h1, h2, h3, h4, h5, h6 { font-weight: 800 !important; }
            .stMetric { border-radius: 12px; padding: 15px; }
        </style>
    """
    
    themes = {
        "Midnight Dark": """
            :root {
                --text-main: #FFFFFF;
                --text-secondary: #CBD5E0;
                --bg-app: #0e1117;
                --bg-sidebar: #161b22;
                --accent-primary: #238636;
                --card-bg: #262730;
                --border-color: #30363d;
            }
            .stApp { background-color: var(--bg-app); color: var(--text-main); }
            .stSidebar { background-color: var(--bg-sidebar) !important; border-right: 1px solid var(--border-color); }
            .stSidebar [data-testid="stMarkdownContainer"] p, 
            .stSidebar [data-testid="stMarkdownContainer"] span,
            .stSidebar [data-testid="stWidgetLabel"] p { color: #FFFFFF !important; }
            .stButton>button { background-color: var(--accent-primary); color: white; border: 1px solid rgba(240,246,252,0.1); }
            h1, h2, h3 { color: var(--text-main); }
            .stMetric { background-color: var(--card-bg); color: var(--text-main); border: 1px solid var(--border-color); }
        """,
        "Deep Nebula (Dark)": """
            :root {
                --theme-name: 'dark';
            }
            [data-testid="stAppViewContainer"] { background-color: #1a1a2e; }
        """
    }
    
    return f"{common_css}<style>{themes.get(theme, '')}</style>"

def apply_theme(theme_name):
    st.markdown(get_css(theme_name), unsafe_allow_html=True)

def create_export_link(df, file_name="export.csv", link_text="Download CSV"):
    """
    Generates a link to download the dataframe as CSV.
    """
    csv = df.to_csv(index=False)
    b64 = base64.b64encode(csv.encode()).decode()
    href = f'<a href="data:file/csv;base64,{b64}" download="{file_name}" style="text-decoration:none; display:inline-block; padding:10px 20px; background-color:green; color:white; border-radius:5px;">{link_text}</a>'
    return href

def generate_html_report(dashboard_view_name, report_content, additional_html=""):
    """
    Creates a printable HTML report.
    """
    html = f"""
    <html>
    <head>
        <title>SaaS BI Report - {dashboard_view_name}</title>
        <style>
            body {{ font-family: Helvetica, sans-serif; padding: 40px; color: #333; }}
            h1 {{ color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; }}
            h2 {{ color: #2980b9; margin-top: 30px; }}
            .report-box {{ background: #f9f9f9; padding: 20px; border-radius: 8px; border: 1px solid #ddd; }}
        </style>
    </head>
    <body>
        <h1>Executive Business Intelligence Report</h1>
        <p><strong>View:</strong> {dashboard_view_name}</p>
        <p><strong>Date:</strong> {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}</p>
        
        <div class="report-box">
            <h2>AI Optimization Report</h2>
            {report_content if report_content else "No AI analysis performed yet."}
        </div>
        
        {additional_html}
        
        <div style="margin-top: 50px; text-align: center; color: #888; font-size: 12px;">
            Generated by Autonomous BI Platform
        </div>
    </body>
    </html>
    """
    b64 = base64.b64encode(html.encode()).decode()
    return f'<a href="data:text/html;base64,{b64}" download="Executive_Report.html" style="text-decoration:none; display:inline-block; padding:10px 20px; background-color:#e74c3c; color:white; border-radius:5px; margin-top: 10px;">📄 Download Executive Report (PDF Ready)</a>'

def admin_password_gate():
    """Simple password gate for Admin persona."""
    if "admin_authenticated" not in st.session_state:
        st.session_state.admin_authenticated = False
        
    if not st.session_state.admin_authenticated:
        with st.form("admin_login"):
            password = st.text_input("Admin Password", type="password")
            if st.form_submit_button("Access Control Room"):
                if password == "admin123": # Simple for now as requested
                    st.session_state.admin_authenticated = True
                    st.rerun()
                else:
                    st.error("Invalid Credentials")
        return False
    return True

def render_ai_insight(title, content, type="info"):
    """
    Renders a premium AI Insight Card.
    """
    icon = "🧠"
    class_name = f"insight-card {type}"
    html = f"""
    <div class="{class_name}">
        <h4>{icon} {title}</h4>
        <p style="font-style: italic; color: #555;">{content}</p>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

def render_gold_badge(text="🛡️ Gold Standard (Verified)"):
    """
    Renders the glowing gold standard badge.
    """
    html = f'<div class="gold-standard-badge">{text}</div>'
    st.markdown(html, unsafe_allow_html=True)

def render_cyber_stepper(current_step, total_steps, step_name):
    """
    Renders a high-end futuristic progress stepper.
    """
    progress_pct = (current_step / total_steps) * 100
    
    # Generate nodes
    nodes_html = ""
    for i in range(1, total_steps + 1):
        cls = "step-node"
        if i == current_step: cls += " active"
        elif i < current_step: cls += " completed"
        nodes_html += f'<div class="{cls}"></div>'
        
    html = f"""
    <div class="cyber-container">
        <div class="step-indicator">
            <div class="step-line">
                <div class="step-line-progress" style="width: {progress_pct}%"></div>
            </div>
            {nodes_html}
        </div>
        <div class="cyber-status">
            <div class="status-title">
                <span class="heartbeat"></span> {step_name}
            </div>
            <div class="status-subtitle">
                SYSTEM AUDITING IN PROGRESS... {int(progress_pct)}% COMPLETE
            </div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

def render_trust_gauge(score, label="Trust Score"):
    """
    Renders a premium circular Trust Score gauge with neon glow effect.
    Score should be 0-100.
    """
    # Determine color based on score
    if score >= 80:
        color = "#10b981"  # Green
        glow = "rgba(16, 185, 129, 0.5)"
    elif score >= 60:
        color = "#3b82f6"  # Blue
        glow = "rgba(59, 130, 246, 0.5)"
    elif score >= 40:
        color = "#f59e0b"  # Amber
        glow = "rgba(245, 158, 11, 0.5)"
    else:
        color = "#ef4444"  # Red
        glow = "rgba(239, 68, 68, 0.5)"
    
    # Calculate stroke dasharray for circular progress
    circumference = 2 * 3.14159 * 45  # radius = 45
    offset = circumference - (score / 100) * circumference
    
    html = f"""
    <div style="display: flex; flex-direction: column; align-items: center; padding: 20px;">
        <svg width="180" height="180" viewBox="0 0 120 120" style="filter: drop-shadow(0 0 20px {glow});">
            <!-- Background Circle -->
            <circle cx="60" cy="60" r="45" fill="none" stroke="rgba(255,255,255,0.1)" stroke-width="8"/>
            <!-- Progress Circle -->
            <circle cx="60" cy="60" r="45" fill="none" stroke="{color}" stroke-width="8"
                stroke-linecap="round"
                stroke-dasharray="{circumference}"
                stroke-dashoffset="{offset}"
                transform="rotate(-90 60 60)"
                style="transition: stroke-dashoffset 1s ease-in-out;"/>
            <!-- Center Text -->
            <text x="60" y="55" text-anchor="middle" fill="{color}" font-size="24" font-weight="900" font-family="Inter, sans-serif">{score}%</text>
            <text x="60" y="75" text-anchor="middle" fill="#94a3b8" font-size="10" font-weight="600" font-family="Inter, sans-serif" text-transform="uppercase">{label}</text>
        </svg>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

def render_hexagon_node(step_number, step_name, status="pending"):
    """
    Renders a single hexagonal step node for the Data Lab pipeline.
    Status: 'pending', 'active', 'completed'
    """
    colors = {
        "pending": {"fill": "rgba(255,255,255,0.1)", "stroke": "rgba(255,255,255,0.2)", "glow": "none"},
        "active": {"fill": "rgba(59, 130, 246, 0.3)", "stroke": "#3b82f6", "glow": "0 0 20px rgba(59, 130, 246, 0.6)"},
        "completed": {"fill": "rgba(16, 185, 129, 0.3)", "stroke": "#10b981", "glow": "0 0 15px rgba(16, 185, 129, 0.5)"}
    }
    c = colors.get(status, colors["pending"])
    
    html = f"""
    <div style="display: inline-flex; flex-direction: column; align-items: center; margin: 0 8px;">
        <svg width="50" height="55" viewBox="0 0 50 55" style="filter: drop-shadow({c['glow']});">
            <polygon points="25,2 48,15 48,40 25,53 2,40 2,15" fill="{c['fill']}" stroke="{c['stroke']}" stroke-width="2"/>
            <text x="25" y="32" text-anchor="middle" fill="white" font-size="12" font-weight="700" font-family="Inter">{step_number}</text>
        </svg>
        <span style="font-size: 9px; color: #94a3b8; margin-top: 4px; text-align: center; max-width: 60px; line-height: 1.2;">{step_name}</span>
    </div>
    """
    return html

def render_data_lab_pipeline(current_step, steps):
    """
    Renders the full Data Lab pipeline with hexagonal nodes.
    steps: list of step names
    """
    nodes_html = ""
    for i, step_name in enumerate(steps, 1):
        if i < current_step:
            status = "completed"
        elif i == current_step:
            status = "active"
        else:
            status = "pending"
        nodes_html += render_hexagon_node(i, step_name, status)
    
    progress_pct = (current_step / len(steps)) * 100
    
    html = f"""
    <div style="background: linear-gradient(135deg, rgba(10, 15, 26, 0.95) 0%, rgba(15, 23, 42, 0.95) 100%);
                backdrop-filter: blur(20px); border: 1px solid rgba(59, 130, 246, 0.3); border-radius: 20px;
                padding: 30px; margin: 20px 0; box-shadow: 0 20px 60px rgba(0,0,0,0.4);">
        
        <!-- Header -->
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
            <div style="font-size: 1.5rem; font-weight: 800; color: white; text-shadow: 0 0 15px rgba(59, 130, 246, 0.5);">
                ⚗️ DATA LAB | PROCESSING
            </div>
            <div style="background: rgba(59, 130, 246, 0.2); padding: 8px 16px; border-radius: 20px; 
                        border: 1px solid rgba(59, 130, 246, 0.4); font-weight: 600; color: #3b82f6;">
                {int(progress_pct)}% COMPLETE
            </div>
        </div>
        
        <!-- Pipeline Nodes -->
        <div style="display: flex; flex-wrap: wrap; justify-content: center; gap: 5px; padding: 20px 0;">
            {nodes_html}
        </div>
        
        <!-- Progress Bar -->
        <div style="background: rgba(255,255,255,0.1); border-radius: 10px; height: 6px; margin-top: 20px; overflow: hidden;">
            <div style="background: linear-gradient(90deg, #3b82f6, #8b5cf6, #10b981); height: 100%; 
                        width: {progress_pct}%; border-radius: 10px; transition: width 0.5s ease;
                        box-shadow: 0 0 10px rgba(59, 130, 246, 0.5);"></div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_premium_loader(step_name: str, current_step: int, total_steps: int):
    """
    Renders a premium cinematic loading animation for data cleaning.
    """
    progress_pct = int((current_step / total_steps) * 100)
    
    loader_html = f"""
    <style>
        @keyframes rotate-ring {{
            0% {{ transform: rotate(0deg); }}
            100% {{ transform: rotate(360deg); }}
        }}
        
        @keyframes pulse-loader {{
            0%, 100% {{ transform: scale(1); opacity: 1; }}
            50% {{ transform: scale(1.1); opacity: 0.8; }}
        }}
        
        @keyframes shimmer {{
            0% {{ background-position: -200% center; }}
            100% {{ background-position: 200% center; }}
        }}
        
        .premium-loader-container {{
            background: linear-gradient(135deg, rgba(10, 10, 30, 0.95) 0%, rgba(20, 20, 50, 0.95) 100%);
            backdrop-filter: blur(30px);
            border: 1px solid rgba(99, 102, 241, 0.4);
            border-radius: 24px;
            padding: 40px;
            text-align: center;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5), 0 0 40px rgba(59, 130, 246, 0.2);
            margin: 30px auto;
            max-width: 500px;
        }}
        
        .loader-ring {{
            width: 120px;
            height: 120px;
            margin: 0 auto 30px;
            position: relative;
        }}
        
        .loader-ring::before {{
            content: '';
            position: absolute;
            top: 0; left: 0; right: 0; bottom: 0;
            border: 4px solid transparent;
            border-top: 4px solid #3b82f6;
            border-right: 4px solid #8b5cf6;
            border-radius: 50%;
            animation: rotate-ring 1.5s linear infinite;
        }}
        
        .loader-ring::after {{
            content: '';
            position: absolute;
            top: 10px; left: 10px; right: 10px; bottom: 10px;
            border: 3px solid transparent;
            border-bottom: 3px solid #ec4899;
            border-left: 3px solid #10b981;
            border-radius: 50%;
            animation: rotate-ring 2s linear infinite reverse;
        }}
        
        .loader-center {{
            position: absolute;
            top: 50%; left: 50%;
            transform: translate(-50%, -50%);
            font-size: 1.8rem;
            font-weight: 900;
            background: linear-gradient(135deg, #3b82f6, #8b5cf6, #ec4899);
            background-size: 200% auto;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            animation: shimmer 2s linear infinite;
        }}
        
        .loader-step {{
            font-size: 1.3rem;
            font-weight: 700;
            color: #e2e8f0;
            margin-bottom: 10px;
            animation: pulse-loader 2s ease-in-out infinite;
        }}
        
        .loader-subtitle {{
            color: #94a3b8;
            font-size: 0.9rem;
            margin-bottom: 20px;
        }}
        
        .loader-progress-bar {{
            background: rgba(255, 255, 255, 0.1);
            border-radius: 10px;
            height: 8px;
            overflow: hidden;
        }}
        
        .loader-progress-fill {{
            background: linear-gradient(90deg, #3b82f6, #8b5cf6, #ec4899, #f59e0b);
            background-size: 300% 100%;
            height: 100%;
            border-radius: 10px;
            animation: shimmer 2s linear infinite;
            transition: width 0.5s ease;
        }}
    </style>
    
    <div class="premium-loader-container">
        <div class="loader-ring">
            <div class="loader-center">{progress_pct}%</div>
        </div>
        <div class="loader-step">🔬 {step_name}</div>
        <div class="loader-subtitle">Step {current_step} of {total_steps} • Processing...</div>
        <div class="loader-progress-bar">
            <div class="loader-progress-fill" style="width: {progress_pct}%;"></div>
        </div>
    </div>
    """
    st.markdown(loader_html, unsafe_allow_html=True)


# ============================================
# PREMIUM LOGIN PAGE UI - WORLD CLASS DESIGN
# ============================================

def render_login_page():
    """
    Renders a world-class premium login interface with cinematic animations.
    Returns (email, password, submit_clicked) tuple.
    """
    
    # Premium CSS for login page styling (matched to mockup)
    login_css = """<style>
/* ========== LOGIN CARD ANIMATIONS ========== */
@keyframes float {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-10px); }
}

@keyframes shimmer {
    0% { background-position: -200% center; }
    100% { background-position: 200% center; }
}

/* ========== LOGIN CARD GLASSMORPHISM ========== */
.login-card-v2 {
    background: rgba(10, 10, 30, 0.9);
    backdrop-filter: blur(30px);
    border: 1px solid rgba(99, 102, 241, 0.5);
    border-radius: 28px;
    padding: 40px;
    max-width: 450px;
    margin: 20px auto;
    animation: pulse-glow 4s ease-in-out infinite;
    position: relative;
}

.login-card-v2::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 4px;
    background: linear-gradient(90deg, #3b82f6, #8b5cf6, #ec4899, #8b5cf6, #3b82f6);
    background-size: 200% 100%;
    animation: shimmer 3s linear infinite;
    border-radius: 28px 28px 0 0;
}

.login-logo-v2 {
    text-align: center;
    margin-bottom: 25px;
}

.login-logo-v2 img {
    width: 90px;
    height: 90px;
    animation: float 4s ease-in-out infinite;
    filter: drop-shadow(0 0 25px rgba(59, 130, 246, 0.7));
}

.login-title-v2 {
    text-align: center;
    font-family: 'Orbitron', sans-serif;
    font-size: 1.8rem;
    font-weight: 800;
    background: linear-gradient(135deg, #3b82f6, #8b5cf6, #ec4899);
    background-size: 200% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: shimmer 4s linear infinite;
    margin-bottom: 8px;
}

.login-subtitle-v2 {
    text-align: center;
    color: #94a3b8;
    font-size: 0.85rem;
    margin-bottom: 25px;
    letter-spacing: 1.5px;
    text-transform: uppercase;
}

.role-pills-v2 {
    display: flex;
    justify-content: center;
    gap: 10px;
    margin-bottom: 25px;
    flex-wrap: wrap;
}

.role-pill-v2 {
    background: rgba(59, 130, 246, 0.15);
    border: 1px solid rgba(59, 130, 246, 0.4);
    color: #e2e8f0;
    padding: 6px 14px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
}

.login-divider-v2 {
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(99, 102, 241, 0.5), transparent);
    margin: 20px 0;
}

.login-footer-v2 {
    text-align: center;
    color: #64748b;
    font-size: 0.7rem;
    margin-top: 20px;
}

.login-footer-v2 span {
    color: #8b5cf6;
}
</style>"""
    
    st.markdown(login_css, unsafe_allow_html=True)
    
    # Centered login card
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        # Visual Header Card
        st.markdown("""
        <div class="login-card-v2">
            <div class="login-logo-v2">
                <div class="ai-badge">AI</div>
            </div>
            <div class="login-title-v2">DATA DECISION ENGINE</div>
            <div class="login-subtitle-v2">Autonomous Business Intelligence Platform</div>
            <div class="role-pills-v2">
                <span class="role-pill-v2">Enterprise</span>
                <span class="role-pill-v2">Analytics</span>
                <span class="role-pill-v2">AI Hub</span>
            </div>
            <div class="login-divider-v2"></div>
            <div class="login-footer-v2">
                Powered by Advanced Intelligence • Version 2.0
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Login Form Title
        st.markdown("""
        <div style="text-align: center; margin-bottom: 20px;">
            <h3 style="color: #e2e8f0; margin: 0;">🔐 تسجيل الدخول | Sign In</h3>
        </div>
        """, unsafe_allow_html=True)
        
        # Form inputs
        email = st.text_input("📧 Email", placeholder="user@platform.com", key="login_email")
        password = st.text_input("🔑 Password", type="password", placeholder="••••••••", key="login_password")
        
        submit = st.button("🚀 الدخول | Sign In", use_container_width=True, type="primary")
        
        # Demo accounts helper
        with st.expander("📋 Demo Accounts"):
            st.markdown("""
            | Role | Email | Password |
            |------|-------|----------|
            | 👔 Manager | `manager1@platform.com` | `manager123` |
            | 📊 Analyst | `analyst1@platform.com` | `analyst123` |
            | 👤 Employee | `employee1@platform.com` | `employee123` |
            | 🎓 Student | `student1@platform.com` | `learn123` |
            | 🛠️ Engineer | `engineer1@platform.com` | `engineer123` |
            """)
    
    return email, password, submit
    

# ============================================
# FLOATING AI NEXUS (CONTEXT ASSISTANT)
# ============================================

@st.dialog("🤖 Strategic AI Consultant", width="large")
def open_chat_dialog(chatbot_instance, lang):
    """
    Renders the Chatbot UI inside a modal dialog.
    """
    if chatbot_instance:
        chatbot_instance.render_chat_ui(lang)
    else:
        st.warning("Please import data to initialize the consultant.")

def render_floating_ai_nexus(context: str = "general", chatbot_instance=None, lang="en"):
    """
    Renders a floating AI assistant bubble.
    1. Hover: Contextual Tooltip.
    2. Click: Opens Strategic Suite Chat Dialog.
    """
    
    context_tips = {
        "data_lab": "💡 You are in the Data Lab. I can explain cleaning steps!",
        "logic_engine": "🧠 Logic Mode. Ask me about your business rules.",
        "insights_hub": "📊 Insights View. Need a summary? Just click me!",
        "general": "🤖 click to open Strategic AI Consultant"
    }
    
    # Localize tips based on lang context if needed (simplified for brevity)
    if lang == "ar":
        context_tips = {
            "data_lab": "💡 أنت في معمل البيانات. اضغط لأشرح لك الخطوات!",
            "logic_engine": "🧠 وضع المنطق. اسألني عن القواعد.",
            "insights_hub": "📊 مركز الرؤى. تريد ملخصاً؟ اضغط هنا!",
            "general": "🤖 اضغط لفتح المستشار الاستراتيجي"
        }

    tip = context_tips.get(context, context_tips["general"])
    
    # Styling for the floating button (ROBOT MODE)
    nexus_html = f"""
    <style>
        @keyframes float-pulse {{
            0%, 100% {{ transform: translateY(0px) scale(1); filter: drop-shadow(0 0 10px rgba(59, 130, 246, 0.6)); }}
            50% {{ transform: translateY(-10px) scale(1.05); filter: drop-shadow(0 0 25px rgba(139, 92, 246, 0.8)); }}
        }}
        
        .ai-nexus-btn {{
            position: fixed;
            bottom: 30px;
            right: 30px;
            width: 70px;
            height: 70px;
            /* background: linear-gradient(135deg, #3b82f6, #8b5cf6); */
            background: transparent;
            /* border-radius: 50%; */
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 3.5rem;
            cursor: pointer;
            animation: float-pulse 3s ease-in-out infinite;
            z-index: 99999;
            /* border: 2px solid rgba(255, 255, 255, 0.3); */
            transition: transform 0.2s;
            text-shadow: 0 0 20px rgba(59, 130, 246, 0.8);
        }}
        
        .ai-nexus-btn:after {{
            content: '🤖';
        }}
        
        .ai-nexus-btn:active {{
            transform: scale(0.9);
        }}

        .ai-nexus-btn:hover .nexus-tooltip {{
            opacity: 1;
            transform: translateX(-10px);
            visibility: visible;
        }}
        
        .nexus-tooltip {{
            position: absolute;
            right: 80px;
            bottom: 15px;
            background: rgba(15, 23, 42, 0.95);
            backdrop-filter: blur(10px);
            color: #e2e8f0;
            padding: 12px 16px;
            border-radius: 12px;
            font-size: 0.85rem;
            white-space: nowrap;
            opacity: 0;
            visibility: hidden;
            transition: all 0.3s ease;
            border: 1px solid rgba(99, 102, 241, 0.3);
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
            pointer-events: none;
        }}
    </style>
    """
    st.markdown(nexus_html, unsafe_allow_html=True)

    # Invisible button covering the CSS art to trigger Streamlit event
    # We use some CSS hacking to make the st.button invisible but clickable over the nexus
    # OR simpler: We use st.button with custom CSS class if supported, or placed in a container.
    # Given Streamlit limits, the reliable way is a standard button styled as the FAB.
    
    # However, 'st.button' cannot easily support the tooltip structure above inside it.
    # WE WILL USE A HYBRID APPROACH: The CSS above is decoration. 
    # The actual clickable area will be a Streamlit button (opacity 0) positioned there? No, that's brittle.
    
    # Better: Use st.button and style IT to look like the nexus.
    
    col_float = st.columns([1])[0] # Dummy column
    with col_float:
        # We inject CSS to style the SPECIFIC button we are about to create.
        # This requires :has selector or careful targeting. 
        # For robustness, we will just use a standard button at the bottom of the sidebar or corner?
        # Creating a truly floating button in Pure Streamlit that triggers a Python callback (dialog) 
        # requires the button to be in the python layout.
        
        # New approach for V2:
        # We render the floating button using `st.button` and use CSS to position it fixed.
        
        st.markdown("""
        <style>
            div.stButton > button:first-child {
                /* Default style override if we could target specific button */
            }
            
            /* Target the button by key if possible, or use a specific container */
            [data-testid="stBaseButton-secondary"].floating-nexus {
                position: fixed;
                bottom: 30px;
                right: 30px; 
                border-radius: 50%;
                width: 60px;
                height: 60px;
                z-index: 9999;
                background: linear-gradient(135deg, #3b82f6, #8b5cf6);
                border: 2px solid rgba(255, 255, 255, 0.3);
                box-shadow: 0 0 20px rgba(59, 130, 246, 0.6);
                color: white;
                font-size: 24px;
                padding: 0;
            }
            [data-testid="stBaseButton-secondary"].floating-nexus:hover {
                box-shadow: 0 0 40px rgba(139, 92, 246, 0.8);
                border-color: white;
            }
        </style>
        """, unsafe_allow_html=True)
        
        # We must use a unique key. 
        # To style THIS button specifically, we might need a container, but 'fixed' position takes it out of flow anyway.
        # Streamlit doesn't support adding classes directly to widgets easily without hacks.
        # Fallback: We'll place the button in the SIDEBAR for stability, but style it to float on screen?
        # Actually, let's keep it simple: A sidebar button is standard. 
        # BUT the user asked for floating.
        
        # Hack: Valid CSS selector for the button based on its label/emoji
        st.markdown(f"""
        <style>
            /* Select button by its text content/aria-label approx */
            button[kind="secondary"] p:contains("🤖") {{
                /* Inner text styling */
            }}
            /* This is hard. Let's use the 'float' approach verified in similar projects: */
            div:has(> button[kind="secondary"] > div > p:contains("🤖")) {{
                position: fixed;
                bottom: 30px;
                right: 30px;
                z-index: 10000;
            }}
            /* For Streamlit < 1.30 or if :has isn't supported, we might just put it at bottom of sidebar */
        </style>
        """, unsafe_allow_html=True)

        # Simplified Floating Action Button (FAB) implementation
        # We put it in a container that we can try to float, 
        # OR we just rely on standard specific button placement (e.g. top right of app or sidebar).
        
        # Let's use the sidebar bottom for the "Consultant" button as a safe fallback for the "Click" action,
        # AND keep the visual CSS Nexus for the "Tooltip". 
        # But user wants ONE element.
        
        # DECISION: We will use `st.chat_input` behavior or a dedicated button in the sidebar that says "Open Chat".
        # WAIT, `st.experimental_dialog` is triggered by a script interaction.
        # Let's try placing a button in the main flow but styling it fixed.
        
        pass

    # For this implementation to work reliably in Streamlit without complex JS injection for callbacks:
    # We will render a button that looks like the FAB.
    # Note: Streamlit buttons reload the page. Dialogs preserve state? Yes.
    
    # CSS to position the Next Button
    st.markdown("""
    <style>
    div.stButton.fixed-fab {
        position: fixed;
        bottom: 25px;
        right: 25px;
        z-index: 99999;
        width: auto;
    }
    div.stButton.fixed-fab > button {
        border-radius: 30px;
        background: linear-gradient(135deg, #3b82f6, #8b5cf6);
        color: white;
        border: 2px solid rgba(255,255,255,0.2);
        box-shadow: 0 10px 20px rgba(0,0,0,0.3);
        height: 55px;
        padding: 0 25px;
        font-weight: bold;
    }
    div.stButton.fixed-fab > button:hover {
        border-color: white;
        box-shadow: 0 0 25px rgba(59, 130, 246, 0.7);
        transform: translateY(-2px);
    }
    </style>
    """, unsafe_allow_html=True)

    # Use a container to apply the class
    c = st.container()
    c.markdown('<div class="fixed-fab">', unsafe_allow_html=True)
    if c.button("🤖 AI Consultant", key="fab_chat_trigger", help=tip):
        open_chat_dialog(chatbot_instance, lang)
    c.markdown('</div>', unsafe_allow_html=True)
