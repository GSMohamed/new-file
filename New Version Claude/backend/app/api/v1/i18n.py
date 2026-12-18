"""Translation endpoints (public: needed before login for the language switcher)."""
from fastapi import APIRouter, HTTPException

from app.core.i18n import LANGUAGES, bundle, direction

router = APIRouter(prefix="/i18n", tags=["i18n"])


@router.get("/languages")
def languages():
    return [{"code": c, "name": n, "dir": direction(c)} for c, n in LANGUAGES.items()]


@router.get("/{lang}")
def translations(lang: str):
    if lang not in LANGUAGES:
        raise HTTPException(status_code=404, detail="Language not supported.")
    return {"lang": lang, "dir": direction(lang), "strings": bundle(lang)}