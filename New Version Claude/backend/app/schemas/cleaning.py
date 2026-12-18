from pydantic import BaseModel


class CleaningOptions(BaseModel):
    mode: str = "Standard"                 # Standard | Strict
    impute_strategy: str = "Smart"
    outlier_strategy: str = "Auto"
    iterative_imputation: bool = False
    deep_learning: bool = False
    outlier_removal: bool = False
    harmonization: bool = False
    synthetic_data: bool = False
    lang: str = "ar"


class DecisionRecord(BaseModel):
    step: str
    action: str
    affected_data: str
    rows_affected: int
    ai_insight: str
    confidence_score: str
    reason: str
    time: str


class CleaningResult(BaseModel):
    health_score: int
    rows_before: int
    rows_after: int
    columns: int
    decision_log: list[DecisionRecord]
    preview: list[dict]                    # first N cleaned rows
    strategy_memo: str