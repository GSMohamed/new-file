"""
Project Management Module
Handles per-user project storage, loading, and switching.
"""
import json
import os
import datetime
from typing import Optional, List, Dict, Any, Tuple
import hashlib

# Projects directory
PROJECTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "projects")

def ensure_projects_dir():
    """Ensure the projects directory exists."""
    if not os.path.exists(PROJECTS_DIR):
        os.makedirs(PROJECTS_DIR, exist_ok=True)

def get_user_projects_file(user_email: str) -> str:
    """Get the path to user's projects file."""
    ensure_projects_dir()
    # Hash email for filename safety
    safe_name = hashlib.md5(user_email.encode()).hexdigest()[:12]
    return os.path.join(PROJECTS_DIR, f"projects_{safe_name}.json")

def load_user_projects(user_email: str) -> List[Dict[str, Any]]:
    """Load all projects for a user."""
    filepath = get_user_projects_file(user_email)
    if os.path.exists(filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    return []

def save_user_projects(user_email: str, projects: List[Dict[str, Any]]):
    """Save all projects for a user."""
    filepath = get_user_projects_file(user_email)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(projects, f, ensure_ascii=False, indent=2, default=str)

def create_project(user_email: str, project_name: str, data_summary: Dict[str, Any] = None) -> str:
    """
    Create a new project and return its ID.
    """
    projects = load_user_projects(user_email)
    
    project_id = hashlib.md5(f"{user_email}_{project_name}_{datetime.datetime.now().isoformat()}".encode()).hexdigest()[:16]
    
    new_project = {
        "id": project_id,
        "name": project_name,
        "created_at": datetime.datetime.now().isoformat(),
        "updated_at": datetime.datetime.now().isoformat(),
        "data_summary": data_summary or {},
        "settings": {},
        "chart_titles": {},
        "notes": ""
    }
    
    projects.insert(0, new_project)  # Add to beginning
    save_user_projects(user_email, projects)
    
    return project_id

def update_project(user_email: str, project_id: str, updates: Dict[str, Any]):
    """Update a project's data."""
    projects = load_user_projects(user_email)
    
    for project in projects:
        if project["id"] == project_id:
            project.update(updates)
            project["updated_at"] = datetime.datetime.now().isoformat()
            break
    
    save_user_projects(user_email, projects)

def get_project(user_email: str, project_id: str) -> Optional[Dict[str, Any]]:
    """Get a specific project by ID."""
    projects = load_user_projects(user_email)
    for project in projects:
        if project["id"] == project_id:
            return project
    return None

def delete_project(user_email: str, project_id: str):
    """Delete a project."""
    projects = load_user_projects(user_email)
    projects = [p for p in projects if p["id"] != project_id]
    save_user_projects(user_email, projects)

def get_recent_projects(user_email: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Get the most recent projects."""
    projects = load_user_projects(user_email)
    # Sort by updated_at descending
    projects.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
    return projects[:limit]


class ProjectManager:
    """
    High-level project manager class for session integration.
    """
    def __init__(self, user_email: str):
        self.user_email = user_email
        self.current_project_id = None
    
    def list_projects(self) -> List[Dict[str, Any]]:
        return load_user_projects(self.user_email)
    
    def create(self, name: str, data_summary: Dict = None) -> str:
        project_id = create_project(self.user_email, name, data_summary)
        self.current_project_id = project_id
        return project_id
    
    def load(self, project_id: str) -> Optional[Dict[str, Any]]:
        project = get_project(self.user_email, project_id)
        if project:
            self.current_project_id = project_id
        return project
    
    def save(self, updates: Dict[str, Any]):
        if self.current_project_id:
            update_project(self.user_email, self.current_project_id, updates)
    
    def delete(self, project_id: str):
        delete_project(self.user_email, project_id)
        if self.current_project_id == project_id:
            self.current_project_id = None
    
    def get_current(self) -> Optional[Dict[str, Any]]:
        if self.current_project_id:
            return get_project(self.user_email, self.current_project_id)
        return None

    def export_all_as_json(self) -> str:
        """Export all user projects as JSON string for backup."""
        projects = load_user_projects(self.user_email)
        return json.dumps({"version": 1, "user": self.user_email, "projects": projects}, ensure_ascii=False, indent=2, default=str)

    def import_from_json(self, json_str: str, merge: bool = False) -> Tuple[bool, str]:
        """
        Import projects from JSON backup. Returns (success, message).
        If merge=True, append to existing; else replace.
        """
        try:
            data = json.loads(json_str)
            projects = data.get("projects", data) if isinstance(data, dict) else data
            if not isinstance(projects, list):
                return False, "Invalid format: expected list of projects."
            if merge:
                existing = load_user_projects(self.user_email)
                seen = {p["id"] for p in existing}
                for p in projects:
                    if p.get("id") not in seen:
                        existing.append(p)
                        seen.add(p.get("id"))
                save_user_projects(self.user_email, existing)
                return True, f"Merged {len(projects)} project(s)."
            save_user_projects(self.user_email, projects)
            return True, f"Restored {len(projects)} project(s)."
        except json.JSONDecodeError as e:
            return False, f"Invalid JSON: {e}"
        except Exception as e:
            return False, str(e)
