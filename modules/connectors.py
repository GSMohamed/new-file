"""
Connectors Module
Handles external data connections for Google Drive and SQL Server.
"""
import pandas as pd
import streamlit as st
import os

class DataConnector:
    """Base class for data connectors."""
    def fetch_data(self):
        raise NotImplementedError

class GoogleDriveConnector(DataConnector):
    """
    Connects to Google Drive public/shared links.
    Uses 'gdown' for robust file downloading.
    """
    def __init__(self):
        try:
            import gdown
        except ImportError:
            # Auto-healing: Try to install it if missing in the current runtime
            try:
                import subprocess
                import sys
                st.warning("Installing missing dependency 'gdown'...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", "gdown"])
                import gdown
                st.success("Dependency installed! Please rerun the app or click the button below.")
            except Exception as e:
                st.error(f"Failed to auto-install gdown: {e}. Please install it manually via 'pip install gdown'.")
            
    def fetch_data(self, url: str):
        """
        Downloads file from Google Drive URL and reads it into a DataFrame.
        """
        try:
            import gdown
            import shutil
            import re
            
            # Helper to extract ID from various GDrive URL formats
            def extract_id(url_str):
                # Standard patterns: /d/ID/ or id=ID
                id_match = re.search(r'[-\w]{25,}', url_str)
                return id_match.group(0) if id_match else None

            # Create a localized cache directory
            cache_dir = "temp_downloads"
            os.makedirs(cache_dir, exist_ok=True)
            
            file_id = extract_id(url)
            
            with st.spinner("Downloading from Google Drive..."):
                if file_id:
                    # Downloading by ID is generally more robust than URL + fuzzy
                    downloaded_file = gdown.download(id=file_id, output=None, quiet=False)
                else:
                    # Fallback to fuzzy URL download if ID extraction fails
                    downloaded_file = gdown.download(url, output=None, quiet=False, fuzzy=True)
            
            if downloaded_file:
                # Move to cache dir to keep things clean
                target_path = os.path.join(cache_dir, downloaded_file)
                # Overwrite if exists
                if os.path.exists(target_path):
                    os.remove(target_path)
                shutil.move(downloaded_file, target_path)
                
                # Detect file type and read based on extension first
                ext = os.path.splitext(target_path)[1].lower()
                
                try:
                    if ext == '.csv':
                        df = pd.read_csv(target_path)
                    elif ext in ['.xls', '.xlsx', '.xlsm']:
                        df = pd.read_excel(target_path)
                    elif ext == '.parquet':
                        df = pd.read_parquet(target_path)
                    elif ext == '.json':
                        df = pd.read_json(target_path)
                    elif ext == '.feather':
                        df = pd.read_feather(target_path)
                    elif ext == '.h5':
                        df = pd.read_hdf(target_path)
                    else:
                        # Fallback heuristics
                        try:
                            df = pd.read_csv(target_path)
                        except:
                            df = pd.read_excel(target_path)
                            
                    return df
                except Exception as read_err:
                     st.error(f"Error reading file {downloaded_file}: {read_err}")
                     return None
            else:
                st.error("Download failed (gdown returned None).")
                return None
        except Exception as e:
            st.error(f"Google Drive Download Error: {str(e)}")
            return None

class SQLServerConnector(DataConnector):
    """
    Connects to MS SQL Server using SQLAlchemy and PyODBC.
    """
    def __init__(self):
        try:
            import sqlalchemy
            import pyodbc
        except ImportError:
            # Auto-healing: Try to install it if missing in the current runtime
            try:
                import subprocess
                import sys
                st.warning("Installing missing SQL dependencies (sqlalchemy, pyodbc)...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", "sqlalchemy", "pyodbc"])
                import sqlalchemy
                import pyodbc
                st.success("SQL Dependencies installed! Please rerun or try again.")
            except Exception as e:
                st.error(f"Failed to auto-install SQL dependencies: {e}. Please install them manually via 'pip install sqlalchemy pyodbc'.")

    def fetch_data(self, server, database, query, username=None, password=None, driver='ODBC Driver 17 for SQL Server'):
        """
        Executes a SQL query and returns a DataFrame.
        """
        status = st.status("🚀 Initializing SQL Connection...", expanded=True)
        try:
            from sqlalchemy import create_engine
            import urllib
            import time
            
            # 1. Driver Validation
            available_drivers = self._get_available_drivers()
            if driver not in available_drivers:
                # Try to auto-detect the best driver if the default isn't found
                for d in available_drivers:
                    if "ODBC Driver" in d and "SQL Server" in d:
                        driver = d
                        status.write(f"ℹ️ Default driver not found. Using: {driver}")
                        break
            
            # 2. Connection String Construction
            # Added Connection Timeout to prevent indefinite hanging
            params_dict = {
                "DRIVER": f"{{{driver}}}",
                "SERVER": server,
                "DATABASE": database,
                "TrustServerCertificate": "yes",
                "Connect Timeout": "15", # 15 seconds timeout
            }
            
            if username and password:
                params_dict["UID"] = username
                params_dict["PWD"] = password
            else:
                params_dict["Trusted_Connection"] = "yes"
            
            odbc_conn_str = ";".join([f"{k}={v}" for k, v in params_dict.items()])
            params_quoted = urllib.parse.quote_plus(odbc_conn_str)
            conn_url = f"mssql+pyodbc:///?odbc_connect={params_quoted}"
            
            status.update(label="🔌 Connecting to Server...", state="running")
            engine = create_engine(conn_url, connect_args={'timeout': 15})
            
            start_time = time.time()
            with engine.connect() as connection:
                status.write("✅ Connected! Executing Query...")
                status.update(label="⌛ Executing SQL Query...", state="running")
                
                # Use a chunked reader or just read_sql
                df = pd.read_sql(query, connection)
                
            elapsed = round(time.time() - start_time, 2)
            status.update(label=f"✅ Data Fetched ({len(df)} rows) in {elapsed}s", state="complete", expanded=False)
                
            return df
        
        except Exception as e:
            error_msg = str(e)
            status.update(label="❌ Connection Failed", state="error", expanded=True)
            status.error(f"Error: {error_msg}")
            
            # Deep Diagnostic Help
            if "can't open lib" in error_msg.lower() or "driver not found" in error_msg.lower():
                status.info(f"💡 Driver issue detected. Drivers installed on this PC: {available_drivers}")
            elif "login failed" in error_msg.lower():
                status.info("💡 Login failed. Check credentials. If using Windows Auth, ensure the SQL user has permissions.")
            elif "network-related" in error_msg.lower() or "timeout" in error_msg.lower():
                status.warning("💡 Network timeout. Possible causes:\n1. SQL Browser service is stopped.\n2. Server name/IP is wrong.\n3. Firewall is blocking port 1433.")
            
            return None

    def _get_available_drivers(self):
        """Helper to list available ODBC drivers."""
        try:
            import pyodbc
            return pyodbc.drivers()
        except:
            return "Unable to list drivers."

class WebScraperConnector(DataConnector):
    """
    Scrapes HTML tables from a URL.
    """
    def fetch_data(self, url: str):
        with st.spinner(f"Scraping HTML tables from {url}..."):
            try:
                # pandas read_html returns a list of dataframes
                dfs = pd.read_html(url)
                if not dfs:
                    st.error("No HTML tables found on this page.")
                    return None
                
                if len(dfs) > 1:
                    st.info(f"Found {len(dfs)} tables. Using the first one (largest by default).")
                    # Heuristic: return the one with most rows
                    return max(dfs, key=len)
                return dfs[0]
            except Exception as e:
                st.error(f"Web Scraping Error: {e}")
                return None

class PDFConnector(DataConnector):
    """
    Extracts tables from PDF files using pdfplumber.
    """
    def __init__(self):
        try:
            import pdfplumber
        except ImportError:
            try:
                import subprocess, sys
                st.warning("Installing 'pdfplumber' for PDF analysis...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", "pdfplumber"])
                import pdfplumber
            except:
                st.error("Failed to install pdfplumber.")

    def fetch_data(self, file_path_or_buffer):
        with st.spinner("Analyzing PDF structure..."):
            try:
                import pdfplumber
                all_data = []
                with pdfplumber.open(file_path_or_buffer) as pdf:
                    for page in pdf.pages:
                        table = page.extract_table()
                        if table:
                            df = pd.DataFrame(table[1:], columns=table[0])
                            all_data.append(df)
                
                if not all_data:
                    st.error("No tables detected in PDF.")
                    return None
                
                # Combine all tables (assuming similar structure)
                final_df = pd.concat(all_data, ignore_index=True)
                return final_df
            except Exception as e:
                st.error(f"PDF Extraction Error: {e}")
                return None

def get_connector(type: str):
    if type == "Google Drive":
        return GoogleDriveConnector()
    elif type == "SQL Server":
        return SQLServerConnector()
    elif type == "Web URL (Scraper)":
        return WebScraperConnector()
    elif type == "PDF Document":
        return PDFConnector()
    return None
