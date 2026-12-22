"""
FinOps tools for VibOps MCP.

Covers GPU cost visibility, budget tracking, chargeback reporting and waste
detection. All tools are read-only (no write operations).
"""
from vibops_mcp import client


async def get_budget() -> dict:
    """
    Return the current GPU budget configuration and consumption for the organisation.

    Shows budget limits (tokens, cost in USD/EUR), current consumption for the
    active period, percentage used, and the behaviour configured at the limit
    (queue / throttle / reject). Use set_cluster_rate to configure per-GPU
    hourly rates before relying on cost figures.
    """
    return await client.get("/api/v1/finops/budget")


async def get_chargeback(year: int, month: int) -> dict:
    """
    Return the chargeback report for a given month, broken down by tenant and agent.

    Chargeback allocates GPU costs to cost centres based on elapsed_hours ×
    gpu_count × ClusterRate per workload. Useful for inter-department billing
    or to validate cloud invoices against actual AI workload consumption.

    Args:
        year: Four-digit year (e.g. 2026).
        month: Month number 1–12 (e.g. 5 for May).
    """
    return await client.get(f"/api/v1/finops/chargeback/{year}/{month}")


async def get_spend_trend(days: int = 30) -> dict:
    """
    Return GPU spend trend over the specified number of days.

    Provides daily cost series per cluster and per tenant, enabling detection
    of cost regressions after new deployments. Anomalous spikes are flagged
    automatically. Requires cluster rates to be configured via set_cluster_rate.

    Args:
        days: Lookback window in days (default 30, max 90).
    """
    return await client.get("/api/v1/finops/spend/trend", params={"days": days})


async def get_agent_usage(
    period: str = "30d",
    agent_id: str | None = None,
    team: str | None = None,
    model: str | None = None,
) -> dict:
    """
    Return LLM inference usage aggregated by agent — token consumption, GPU cost,
    and request counts. Use this to understand which AI agents are consuming the
    most inference resources and how costs distribute across teams.

    This is the only tool that bridges agent-level identity with GPU-level cost.
    Typical questions it answers:
    - "Which agent costs the most in GPU this month?"
    - "How much does the pricing agent spend on Llama-70B vs Mistral-7B?"
    - "Which team is over budget on LLM inference?"

    Args:
        period: Lookback period — "7d", "30d", or "mtd" (month-to-date). Default "30d".
        agent_id: Filter to a specific agent (optional).
        team: Filter to a specific team (optional).
        model: Filter to a specific LLM model (optional).
    """
    params: dict = {"period": period}
    if agent_id:
        params["agent_id"] = agent_id
    if team:
        params["team"] = team
    if model:
        params["model"] = model
    return await client.get("/api/v1/finops/agent-usage", params=params)


async def get_agent_usage_detail(agent_id: str) -> dict:
    """
    Return detailed LLM inference usage for a specific agent — daily breakdown,
    model distribution, cost trend, and optimisation recommendations.

    Use after get_agent_usage identifies an agent of interest. Shows:
    - Daily request count, token usage, and cost over the last 30 days
    - Breakdown by LLM model (which models this agent uses and how much each costs)
    - Cost trend (increasing / stable / decreasing)

    Args:
        agent_id: The agent identifier (as reported via X-VibOps-Agent-Id header).
    """
    return await client.get(f"/api/v1/finops/agent-usage/{agent_id}")


async def get_agent_budget(agent_id: str) -> dict:
    """
    Return the inference budget for a specific agent — monthly limit, current spend,
    and enforcement action (reject/warn).

    Args:
        agent_id: The agent identifier.
    """
    return await client.get(f"/api/v1/finops/agent-budgets/{agent_id}")


async def set_agent_budget(
    agent_id: str,
    monthly_limit_usd: float,
    soft_cap_pct: float = 80.0,
    hard_cap_pct: float = 100.0,
    action: str = "reject",
) -> dict:
    """
    Set or update the monthly inference budget for an agent. When the agent
    exceeds the hard cap, the LLM proxy blocks further requests (429).

    Args:
        agent_id: The agent identifier.
        monthly_limit_usd: Monthly spend limit in USD.
        soft_cap_pct: Percentage at which a warning is emitted (default 80).
        hard_cap_pct: Percentage at which requests are blocked (default 100).
        action: Enforcement action at hard cap — "reject" (default) or "warn".
    """
    return await client.post("/api/v1/finops/agent-budgets", body={
        "agent_id": agent_id,
        "monthly_limit_usd": monthly_limit_usd,
        "soft_cap_pct": soft_cap_pct,
        "hard_cap_pct": hard_cap_pct,
        "action": action,
    })


async def get_waste_analysis() -> dict:
    """
    Return GPU waste analysis — idle resources consuming budget without doing work.

    Identifies: GPU nodes with <10 % utilisation over the past 24 h, deployments
    with zero jobs in the past 7 days, over-provisioned replicas relative to
    queue depth. Each finding includes an estimated wasted cost and a
    recommended remediation action (scale down, suspend, or reassign).
    """
    return await client.get("/api/v1/finops/waste")

# ── Read-only endpoints opened to the MCP on 21/12/2026 ──────────────────────
#
# The free server exposed 41 of the API's 151 GET routes. These are the rest of
# the infrastructure, cost and compliance reads; what reads costs nothing in
# governance, so it belongs in the acquisition hook. Tenant administration,
# identity, secrets and the training dataset stay out of it on purpose.


async def cloud_pricing_lookup(provider: str | None = None, instance_type: str | None = None, region: str | None = None, pricing_tier: str | None = None) -> dict:
    """
    Cloud Pricing Lookup

    Preview the cloud price for any (provider, instance_type, region, tier)

    Args:
        provider: required (str).
        instance_type: required (str).
        region: required (str).
        pricing_tier: optional (str).
    """
    params: dict = {}
    if provider is not None:
        params["provider"] = provider
    if instance_type is not None:
        params["instance_type"] = instance_type
    if region is not None:
        params["region"] = region
    if pricing_tier is not None:
        params["pricing_tier"] = pricing_tier
    return await client.get("/api/v1/cloud-pricing/lookup", params=params)

async def list_agent_budgets() -> dict:
    """
    List Agent Budgets

    List all active agent budgets for this org.
    """
    return await client.get("/api/v1/finops/agent-budgets")

async def export_billing(month: str | None = None) -> dict:
    """
    Billing Export

    Export a chargeback report as a cryptographically signed document.

    Args:
        month: required (str).
    """
    params: dict = {}
    if month is not None:
        params["month"] = month
    return await client.get("/api/v1/finops/billing/export", params=params)

async def get_budget_alerts() -> dict:
    """
    Get Budget Alerts

    Return all budget alerts for this org, newest first.
    """
    return await client.get("/api/v1/finops/budget/alerts")

async def list_chargeback_reports() -> dict:
    """
    List Chargeback Reports

    Return up to 12 months of chargeback reports for this org.
    """
    return await client.get("/api/v1/finops/chargeback")

async def list_inference_logs(page: int | None = None, page_size: int | None = None, agent_id: str | None = None, team: str | None = None, model: str | None = None, endpoint: str | None = None, status_code: str | None = None, period: str | None = None) -> dict:
    """
    List Inference Logs

    Paginated list of raw inference log entries with filters.

    Args:
        page: optional (int).
        page_size: optional (int).
        agent_id: optional (str).
        team: optional (str).
        model: optional (str).
        endpoint: optional (str).
        status_code: optional (str).
        period: optional (str).
    """
    params: dict = {}
    if page is not None:
        params["page"] = page
    if page_size is not None:
        params["page_size"] = page_size
    if agent_id is not None:
        params["agent_id"] = agent_id
    if team is not None:
        params["team"] = team
    if model is not None:
        params["model"] = model
    if endpoint is not None:
        params["endpoint"] = endpoint
    if status_code is not None:
        params["status_code"] = status_code
    if period is not None:
        params["period"] = period
    return await client.get("/api/v1/finops/inference-logs", params=params)

async def list_llm_backend_rates() -> dict:
    """
    List Backend Rates
    """
    return await client.get("/api/v1/finops/llm-backend-rates")

async def list_vm_chargebacks() -> dict:
    """
    List Vm Chargebacks

    List all VM chargeback snapshots for this org (up to 12 months).
    """
    return await client.get("/api/v1/finops/vm-chargeback")

async def get_vm_chargeback(year: int, month: int) -> dict:
    """
    Get Vm Chargeback

    Return VM chargeback snapshot for a given period. 404 if not generated.

    Args:
        year: required (int).
        month: required (int).
    """
    return await client.get(f"/api/v1/finops/vm-chargeback/{year}/{month}")

async def get_live_workload_cost(cluster: str | None = None) -> dict:
    """
    Live Workload Cost

    Real-time cost attribution per running workload.

    Args:
        cluster: optional (str).
    """
    params: dict = {}
    if cluster is not None:
        params["cluster"] = cluster
    return await client.get("/api/v1/finops/workloads/live-cost", params=params)

async def list_pricing_rates() -> dict:
    """
    List Rates

    Return all ClusterRates configured for this org, ordered by cluster_name.
    """
    return await client.get("/api/v1/pricing/rates")

async def list_vm_rates() -> dict:
    """
    List Vm Rates

    Return all VM rates configured for this org.
    """
    return await client.get("/api/v1/pricing/vm-rates")
