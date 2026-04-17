"""Fix corrupted app.py with error logging."""
import sys
import traceback

try:
    filepath = r"d:\Data Recovery\Google Anti gravity\new file\app.py"
    print(f"Reading from {filepath}")
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    print(f"Total lines before fix: {len(lines)}")

    clean_function = '''def _collect_platform_health_snapshot() -> dict:
    """Collect unified platform health snapshot."""
    snapshot: dict = {
        "timestamp": datetime.utcnow().isoformat(),
        "system_metrics": {},
        "system_summary": {},
        "health_checks": {},
        "cache": {},
        "queue_status": {},
        "queue_stats": {},
        "refresh": {},
        "performance": {},
        "api": {},
    }

    try:
        snapshot["system_metrics"] = system_metrics.collect_metrics()
        snapshot["system_summary"] = system_metrics.get_summary()
    except Exception as e:
        snapshot["system_metrics"] = {"error": str(e)}

    try:
        snapshot["health_checks"] = health_checker.run_all_checks()
    except Exception as e:
        snapshot["health_checks"] = {"error": str(e)}

    try:
        snapshot["cache"] = cache.get_stats()
    except Exception as e:
        snapshot["cache"] = {"error": str(e)}

    try:
        snapshot["queue_status"] = job_queue.get_queue_status()
        snapshot["queue_stats"] = job_queue.get_job_stats(hours=24)
    except Exception as e:
        snapshot["queue_status"] = {"error": str(e)}

    sched = st.session_state.get("refresh_schedule", {})
    snapshot["refresh"] = {
        "enabled": bool(sched.get("enabled")),
        "last_run": sched.get("last_run"),
        "next_run": sched.get("next_run"),
        "alerts_count": len(st.session_state.get("refresh_alerts", [])),
    }
    snapshot["performance"] = {
        "status": st.session_state.get("perf_extract_status", "idle"),
        "meta": st.session_state.get("perf_extract_meta", {}),
    }

    api_enabled = os.environ.get("DDE_API_ENABLED", "false").lower() == "true"
    snapshot["api"] = {
        "enabled": api_enabled,
        "port": os.environ.get("DDE_API_PORT", "8000"),
        "status": "configured" if api_enabled else "disabled",
    }
    return snapshot
'''

    new_lines = lines[:679]
    new_lines.append('\n')
    new_lines.extend(clean_function.splitlines(keepends=True))
    new_lines.append('\n')
    new_lines.extend(lines[931:])

    print(f"Writing {len(new_lines)} lines to {filepath}")
    with open(filepath, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)

    print("Fix applied successfully!")
except Exception as e:
    print(f"Error: {e}")
    traceback.print_exc()
    sys.exit(1)
