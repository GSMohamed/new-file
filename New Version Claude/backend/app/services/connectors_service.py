"""External data connectors (port of connectors.py, hardened).

Removed the legacy runtime pip auto-install (security risk). Optional deps are
imported lazily and raise a clear error if missing.
"""
import io
import re

import pandas as pd

from app.core.errors import validate_sql_single_statement, validate_url_basic


def _read_any(raw: bytes, ext: str) -> pd.DataFrame:
    buf = io.BytesIO(raw)
    if ext in (".xlsx", ".xls", ".xlsm"):
        return pd.read_excel(buf)
    if ext == ".parquet":
        return pd.read_parquet(buf)
    if ext == ".json":
        return pd.read_json(buf)
    return pd.read_csv(buf)


class GoogleDriveConnector:
    def fetch(self, url: str) -> pd.DataFrame:
        if not validate_url_basic(url):
            raise ValueError("Invalid URL.")
        try:
            import gdown
        except ImportError:
            raise RuntimeError("Install 'gdown' to use Google Drive import.")
        file_id = (re.search(r"[-\w]{25,}", url) or [None])[0] if re.search(r"[-\w]{25,}", url) else None
        path = gdown.download(id=file_id, output=None, quiet=True) if file_id else gdown.download(url, output=None, quiet=True, fuzzy=True)
        if not path:
            raise RuntimeError("Download failed.")
        import os
        return _read_any(open(path, "rb").read(), os.path.splitext(path)[1].lower())


class SQLServerConnector:
    def fetch(self, server, database, query, username=None, password=None,
              driver="ODBC Driver 17 for SQL Server") -> pd.DataFrame:
        if not validate_sql_single_statement(query):
            raise ValueError("Invalid query (single SELECT statement only).")
        try:
            import urllib.parse
            from sqlalchemy import create_engine
        except ImportError:
            raise RuntimeError("Install 'sqlalchemy' and 'pyodbc' to use SQL Server import.")
        params = {"DRIVER": f"{{{driver}}}", "SERVER": server, "DATABASE": database,
                  "TrustServerCertificate": "yes", "Connect Timeout": "15"}
        if username and password:
            params["UID"], params["PWD"] = username, password
        else:
            params["Trusted_Connection"] = "yes"
        conn = urllib.parse.quote_plus(";".join(f"{k}={v}" for k, v in params.items()))
        engine = create_engine(f"mssql+pyodbc:///?odbc_connect={conn}", connect_args={"timeout": 15})
        with engine.connect() as c:
            return pd.read_sql(query, c)


class WebScraperConnector:
    def fetch(self, url: str) -> pd.DataFrame:
        if not validate_url_basic(url):
            raise ValueError("Invalid URL.")
        dfs = pd.read_html(url)
        if not dfs:
            raise RuntimeError("No HTML tables found on this page.")
        return max(dfs, key=len)


class PDFConnector:
    def fetch(self, raw: bytes) -> pd.DataFrame:
        try:
            import pdfplumber
        except ImportError:
            raise RuntimeError("Install 'pdfplumber' to use PDF import.")
        tables = []
        with pdfplumber.open(io.BytesIO(raw)) as pdf:
            for page in pdf.pages:
                t = page.extract_table()
                if t:
                    tables.append(pd.DataFrame(t[1:], columns=t[0]))
        if not tables:
            raise RuntimeError("No tables detected in PDF.")
        return pd.concat(tables, ignore_index=True)


def get_connector(kind: str):
    return {
        "google_drive": GoogleDriveConnector,
        "sql_server": SQLServerConnector,
        "web": WebScraperConnector,
        "pdf": PDFConnector,
    }.get(kind, lambda: None)()