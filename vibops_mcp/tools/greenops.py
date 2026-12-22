"""
GreenOps tools (read-only) — 5 tools.

Energy, carbon and the environmental reporting the RGESN asks for. Every tool
reads; none of them changes anything on a fleet.
"""
from vibops_mcp import client

async def get_energy_and_carbon(year: str | None = None, month: str | None = None) -> dict:
    """
    Period Energy

    Energy and carbon for a period, computed now rather than read from a report.

    Args:
        year: optional (str).
        month: optional (str).
    """
    params: dict = {}
    if year is not None:
        params["year"] = year
    if month is not None:
        params["month"] = month
    return await client.get("/api/v1/greenops/energy", params=params)

async def export_numecoeval(year: str | None = None, month: str | None = None) -> dict:
    """
    Export Numecoeval

    The inventory VibOps can supply — **not** the NumEcoEval CSV schema.

    Args:
        year: optional (str).
        month: optional (str).
    """
    params: dict = {}
    if year is not None:
        params["year"] = year
    if month is not None:
        params["month"] = month
    return await client.get("/api/v1/greenops/export/numecoeval", params=params)

async def export_sci(year: str | None = None, month: str | None = None, functional_unit: str | None = None) -> dict:
    """
    Export Sci

    SCI components under ISO/IEC 21031:2024 — and no score, for now.

    Args:
        year: optional (str).
        month: optional (str).
        functional_unit: optional (str).
    """
    params: dict = {}
    if year is not None:
        params["year"] = year
    if month is not None:
        params["month"] = month
    if functional_unit is not None:
        params["functional_unit"] = functional_unit
    return await client.get("/api/v1/greenops/export/sci", params=params)

async def list_grid_factors() -> dict:
    """
    List Grid Factors
    """
    return await client.get("/api/v1/greenops/grid-factors")

async def list_measurement_sources() -> dict:
    """
    Measurement Sources

    What each cluster can and cannot measure, and what that implies.
    """
    return await client.get("/api/v1/greenops/measurement-sources")
