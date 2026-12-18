"""Save/load user projects (DB-backed, replaces file-based projects.py)."""
import json

from sqlalchemy.orm import Session

from app.models.project import Project


def list_projects(db: Session, owner_id: int, limit: int = 20) -> list[Project]:
    return (db.query(Project).filter(Project.owner_id == owner_id)
            .order_by(Project.updated_at.desc()).limit(limit).all())


def save_project(db: Session, owner_id: int, name: str, state: dict,
                 file_name: str | None = None, fingerprint: str | None = None) -> Project:
    existing = (db.query(Project)
                .filter(Project.owner_id == owner_id, Project.name == name).first())
    if existing:
        existing.state_json = json.dumps(state, ensure_ascii=False)
        existing.file_name = file_name or existing.file_name
        existing.file_fingerprint = fingerprint or existing.file_fingerprint
        db.commit(); db.refresh(existing)
        return existing
    project = Project(owner_id=owner_id, name=name, file_name=file_name,
                      file_fingerprint=fingerprint,
                      state_json=json.dumps(state, ensure_ascii=False))
    db.add(project); db.commit(); db.refresh(project)
    return project


def get_project(db: Session, owner_id: int, project_id: int) -> Project | None:
    return (db.query(Project)
            .filter(Project.id == project_id, Project.owner_id == owner_id).first())


def delete_project(db: Session, owner_id: int, project_id: int) -> bool:
    p = get_project(db, owner_id, project_id)
    if not p:
        return False
    db.delete(p); db.commit()
    return True