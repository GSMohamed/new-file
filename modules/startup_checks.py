"""
Startup dependency and environment checks for early diagnostics.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from importlib.metadata import PackageNotFoundError, version
from typing import Any, Dict, List


CRITICAL_MODULES = [
    ("streamlit", "streamlit"),
    ("pandas", "pandas"),
    ("numpy", "numpy"),
    ("plotly", "plotly"),
    ("openpyxl", "openpyxl"),
]

OPTIONAL_MODULES = [
    ("scikit-learn", "sklearn"),
    ("scipy", "scipy"),
    ("seaborn", "seaborn"),
    ("torch", "torch"),
]


def _has_module(module_name: str) -> bool:
    return importlib.util.find_spec(module_name) is not None


def _package_version(package_name: str) -> str | None:
    try:
        return version(package_name)
    except (PackageNotFoundError, Exception):
        return None


def _python_check() -> Dict[str, str]:
    current = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    minor = sys.version_info.minor
    if sys.version_info.major != 3 or minor < 10:
        return {
            "group": "runtime",
            "name": "Python runtime",
            "status": "fail",
            "details": f"Detected Python {current}. Minimum recommended is 3.10.",
        }
    if minor >= 13:
        return {
            "group": "runtime",
            "name": "Python runtime",
            "status": "warn",
            "details": (
                f"Detected Python {current}. Some ML packages (notably torch wheels) "
                "can fail on 3.13 in Windows environments."
            ),
        }
    return {
        "group": "runtime",
        "name": "Python runtime",
        "status": "pass",
        "details": f"Detected Python {current}.",
    }


def run_startup_checks(project_root: str | None = None) -> Dict[str, Any]:
    """
    Return structured startup checks:
    - runtime compatibility
    - critical/optional dependencies
    - core project paths
    """
    checks: List[Dict[str, str]] = [_python_check()]

    for pkg_name, module_name in CRITICAL_MODULES:
        found = _has_module(module_name)
        pkg_ver = _package_version(pkg_name)
        checks.append(
            {
                "group": "critical",
                "name": pkg_name,
                "status": "pass" if found else "fail",
                "details": f"Installed ({pkg_ver})" if found and pkg_ver else ("Installed" if found else "Missing"),
            }
        )

    python_minor = sys.version_info.minor
    for pkg_name, module_name in OPTIONAL_MODULES:
        found = _has_module(module_name)
        pkg_ver = _package_version(pkg_name)
        status = "pass" if found else "warn"
        details = f"Installed ({pkg_ver})" if found and pkg_ver else ("Installed" if found else "Optional dependency not installed")
        if pkg_name == "torch" and found and python_minor >= 13:
            status = "warn"
            details = "Installed but may fail to load on Python 3.13 (WinError 193 risk)."
        checks.append({"group": "optional", "name": pkg_name, "status": status, "details": details})

    base_dir = project_root or os.getcwd()
    path_checks = [
        ("assets/style.css", os.path.join(base_dir, "assets", "style.css")),
        ("modules/", os.path.join(base_dir, "modules")),
        ("data/", os.path.join(base_dir, "data")),
    ]
    for label, path in path_checks:
        exists = os.path.exists(path)
        checks.append(
            {
                "group": "paths",
                "name": label,
                "status": "pass" if exists else "fail",
                "details": "Found" if exists else f"Missing path: {path}",
            }
        )

    summary = {
        "pass": sum(1 for c in checks if c["status"] == "pass"),
        "warn": sum(1 for c in checks if c["status"] == "warn"),
        "fail": sum(1 for c in checks if c["status"] == "fail"),
        "total": len(checks),
    }
    return {
        "summary": summary,
        "checks": checks,
        "has_failures": summary["fail"] > 0,
        "has_warnings": summary["warn"] > 0,
    }
