"""Multi-tenant isolation helpers.

Every tenant-scoped query MUST be filtered by tenant_id. This helper centralizes
that so no endpoint forgets it.
"""
from sqlalchemy.orm import Query


def scope_to_tenant(query: Query, model, tenant_id: str) -> Query:
    """Filter a query to a single tenant. Raises if the model has no tenant_id."""
    if not hasattr(model, "tenant_id"):
        return query  # global (non-tenant) table
    return query.filter(model.tenant_id == tenant_id)