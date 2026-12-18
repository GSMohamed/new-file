"""Team collaboration: threaded comments on charts/dashboards."""
from sqlalchemy.orm import Session

from app.models.comment import ChartComment


def add_comment(db: Session, author_id: int, author_name: str, chart_key: str, text: str) -> ChartComment:
    c = ChartComment(author_id=author_id, author_name=author_name,
                     chart_key=chart_key, comment_text=text.strip())
    db.add(c); db.commit(); db.refresh(c)
    return c


def list_comments(db: Session, chart_key: str) -> list[ChartComment]:
    return (db.query(ChartComment).filter(ChartComment.chart_key == chart_key)
            .order_by(ChartComment.created_at.asc()).all())


def delete_comment(db: Session, author_id: int, comment_id: int) -> bool:
    c = db.query(ChartComment).filter(ChartComment.id == comment_id,
                                      ChartComment.author_id == author_id).first()
    if not c:
        return False
    db.delete(c); db.commit()
    return True