"""
Observation tools (read-only) — 17 tools.

These tools let the LLM inspect the state of the infrastructure
without triggering any side effects.
"""
from vibops_mcp import client


async def list_clusters() -> dict:
    """
    List all clusters registered in VibOps, with current GPU utilisation summary.

    Start with this tool when the user asks about available clusters or general
    fleet status. For raw kubeconfig contexts (including clusters not yet registered
    in VibOps), use list_kubectl_contexts instead.
    """
    return await client.get("/api/v1/clusters")


async def get_cluster_deployments(cluster_name: str, namespace: str | None = None) -> dict:
    """
    Return live Kubernetes deployment status for a cluster, including replica counts,
    pod health, and resource usage. Polls the cluster via the VibOps gateway (up to 20s).

    Call this when investigating deployment health, replica counts, or pod failures.

    Args:
        cluster_name: Name of the cluster as returned by list_clusters.
        namespace: Restrict results to a single namespace (optional).
    """
    params = {}
    if namespace:
        params["namespace"] = namespace
    return await client.get(f"/api/v1/clusters/{cluster_name}/deployments", params=params)


async def list_jobs(
    status: str | None = None,
    action: str | None = None,
    limit: int = 20,
) -> dict:
    """
    List recent VibOps operations (scale, deploy, helm, kubectl...).

    A VibOps job is not a Kubernetes Job — it represents any infrastructure operation
    submitted through VibOps. Use get_job to retrieve the full result of a specific
    operation.

    Args:
        status: Filter by status — pending | running | success | failed.
        action: Filter by action type — scale_cluster | deploy_model | helm_upgrade |
                helm_uninstall | kubectl_exec | git_clone.
        limit: Maximum number of jobs to return (default 20, max 100).
    """
    params: dict = {"limit": min(limit, 100)}
    if status:
        params["status"] = status
    if action:
        params["action"] = action
    return await client.get("/api/v1/jobs", params=params)


async def get_job(job_id: str) -> dict:
    """
    Return the details and result of a specific VibOps operation.

    Call this to check whether a previously submitted action succeeded or failed,
    and to retrieve its output (kubectl stdout, Helm output, error message).

    Args:
        job_id: Full UUID or short ID (first 8 characters) of the job.
    """
    job = await client.get(f"/api/v1/jobs/{job_id}")
    # Truncate logs to avoid token overflow (helm/kubectl output can be hundreds of KB)
    if job.get("logs") and len(job["logs"]) > 1000:
        job["logs"] = job["logs"][:1000] + f" ... [{len(job['logs']) - 1000} chars truncated]"
    return job


async def get_gpu_metrics(hours: int = 24) -> dict:
    """
    Return hourly GPU utilisation time-series for the last N hours.

    Use this to assess whether GPUs are idle, saturated, or trending toward failure.
    For cost implications of that utilisation, use get_cost_estimate.
    For a breakdown of what workloads are consuming the GPUs, use get_workload_breakdown.

    Args:
        hours: Look-back window in hours (default 24, max 168).
    """
    return await client.get("/api/v1/metrics/gpu", params={"hours": hours})


async def get_workload_breakdown(hours: int = 24) -> dict:
    """
    Return the distribution of GPU work by workload type for the last N hours.
    Types: inference | training | observation | operations | gitops | maintenance | other.

    Use this to understand what your GPU fleet is being used for.
    For raw utilisation percentages, use get_gpu_metrics.

    Args:
        hours: Look-back window in hours (default 24).
    """
    return await client.get("/api/v1/metrics/workloads", params={"hours": hours})


async def get_mttr(hours: int = 168) -> dict:
    """
    Return Mean Time To Resolve (MTTR) for GPU alerts, broken down by cluster and severity.

    Use this to assess operational reliability and incident response speed over time.

    Args:
        hours: Look-back window in hours (default 168 = 7 days).
    """
    return await client.get("/api/v1/metrics/mttr", params={"hours": hours})


async def get_cost_estimate(hours: int = 24) -> dict:
    """
    Return estimated GPU spend for the last N hours.

    Requires cost rates to be configured per cluster (use set_cluster_rate).
    Returns null costs if no rates are configured.
    For GPU utilisation data without cost, use get_gpu_metrics.

    Args:
        hours: Look-back window in hours (default 24).
    """
    return await client.get("/api/v1/metrics/cost", params={"hours": hours})


async def list_gateways() -> dict:
    """
    List all registered VibOps gateways and their connection status.

    A gateway is a remote agent installed in the customer infrastructure that bridges
    VibOps Core to local Kubernetes clusters and cloud APIs.
    To list clusters managed by those gateways, use list_clusters.
    """
    return await client.get("/api/v1/gateways")


async def list_alerts(severity: str | None = None, resolved: bool | None = None) -> dict:
    """
    List GPU infrastructure alerts (thermal throttling, OOM kills, low utilisation,
    hardware errors).

    Call this when investigating performance degradation, unexpected restarts, or before
    making scaling decisions. Open alerts (resolved=False) indicate active issues.

    Args:
        severity: Filter by severity — warning | critical.
        resolved: False for active alerts, True for resolved alerts. Omit for all.
    """
    params: dict = {}
    if severity:
        params["severity"] = severity
    if resolved is not None:
        params["resolved"] = str(resolved).lower()
    return await client.get("/api/v1/alert-history", params=params)


async def list_secrets(search: str | None = None) -> dict:
    """
    List secret names and metadata stored in the VibOps vault. Values are never returned.

    Use this to check which credentials are available before submitting jobs that
    require them. To store a new secret, use create_secret.

    Args:
        search: Filter by name (optional substring match).
    """
    params = {"search": search} if search else {}
    return await client.get("/api/v1/secrets", params=params)


async def list_providers() -> dict:
    """
    List configured custom AI and GPU cloud providers (e.g. DGX Cloud, Scaleway, Outscale).

    Providers extend VibOps with additional connectors beyond the built-in ones.
    """
    return await client.get("/api/v1/providers")


async def list_pipelines(limit: int = 10) -> dict:
    """
    List automation pipelines — named sequences of jobs that execute in order.

    A pipeline is distinct from a single job: it orchestrates multiple operations
    (e.g. deploy to staging → health check → promote to production).
    To trigger a pipeline, use trigger_pipeline with its UUID.

    Args:
        limit: Maximum number of pipelines to return (default 10, max 200).
    """
    return await client.get("/api/v1/pipelines", params={"limit": limit})


async def get_cluster_rate(cluster_name: str) -> dict:
    """
    Return the configured GPU cost rate for a cluster.

    Used to verify the rate before interpreting get_cost_estimate results.
    To set or update the rate, use set_cluster_rate.

    Args:
        cluster_name: Name of the cluster.
    """
    return await client.get(f"/api/v1/clusters/{cluster_name}/rate")


async def list_kubectl_contexts() -> dict:
    """
    List raw kubectl contexts from the gateway's kubeconfig.

    Use this only to discover clusters not yet registered in VibOps, or to debug
    context name mismatches. For normal cluster discovery, use list_clusters.
    """
    return await client.get("/api/v1/clusters/contexts")


async def get_job_metrics(hours: int = 24) -> dict:
    """
    Return job execution SLIs for the last N hours: throughput, success rate,
    and p50/p95 latency broken down by action type.

    Call this when the user asks whether operations are healthy, whether jobs are
    failing, or how long specific actions typically take. For individual job status,
    use get_job or list_jobs instead.

    Response shape:
      summary.total              — total jobs submitted
      summary.succeeded          — jobs that completed successfully
      summary.failed             — jobs that failed
      summary.in_flight          — jobs currently pending or running
      summary.success_rate_pct   — overall success rate (null if no jobs)
      by_action[].action         — action name (scale_cluster, deploy_model, …)
      by_action[].p50_seconds    — median execution time
      by_action[].p95_seconds    — 95th-percentile execution time
      hourly[]                   — per-hour succeeded/failed counts for sparklines

    Args:
        hours: Look-back window in hours (default 24, max 720).
    """
    return await client.get("/api/v1/metrics/jobs", params={"hours": hours})


async def get_vm_usage() -> dict:
    """Get VM cost attribution across all hypervisors.

    Returns per-VM cost estimate based on allocated vCPU, RAM, and disk.
    Includes hourly and monthly costs, sorted by most expensive first.
    """
    return await client.get("/api/v1/finops/vm-usage")

# ── Read-only endpoints opened to the MCP on 21/12/2026 ──────────────────────
#
# The free server exposed 41 of the API's 151 GET routes. These are the rest of
# the infrastructure, cost and compliance reads; what reads costs nothing in
# governance, so it belongs in the acquisition hook. Tenant administration,
# identity, secrets and the training dataset stay out of it on purpose.


async def list_bare_metal_nodes(managed: str | None = None) -> dict:
    """
    List Nodes

    Args:
        managed: optional (str).
    """
    params: dict = {}
    if managed is not None:
        params["managed"] = managed
    return await client.get("/api/v1/bare-metal/nodes", params=params)

async def list_action_catalog(tag: str | None = None, q: str | None = None) -> dict:
    """
    List Catalog

    Args:
        tag: optional (str).
        q: optional (str).
    """
    params: dict = {}
    if tag is not None:
        params["tag"] = tag
    if q is not None:
        params["q"] = q
    return await client.get("/api/v1/catalog", params=params)

async def get_action_history(action: str, limit: int | None = None) -> dict:
    """
    Get Action History

    Returns execution history and success rate for a specific action,

    Args:
        action: required (str).
        limit: optional (int).
    """
    params: dict = {}
    if limit is not None:
        params["limit"] = limit
    return await client.get(f"/api/v1/catalog/{action}/history", params=params)

async def get_top_workloads(cluster_name: str, limit: int | None = None, namespace: str | None = None) -> dict:
    """
    Get Top Workloads

    Top N workloads by GPU utilisation across the cluster (or filtered to a namespace).

    Args:
        cluster_name: required (str).
        limit: optional (int).
        namespace: optional (str).
    """
    params: dict = {}
    if limit is not None:
        params["limit"] = limit
    if namespace is not None:
        params["namespace"] = namespace
    return await client.get(f"/api/v1/clusters/{cluster_name}/gpu-metrics/top", params=params)

async def get_namespace_gpu(cluster_name: str, namespace: str) -> dict:
    """
    Get Namespace Gpu

    GPU metrics aggregated per workload within a namespace.

    Args:
        cluster_name: required (str).
        namespace: required (str).
    """
    return await client.get(f"/api/v1/clusters/{cluster_name}/namespaces/{namespace}/gpu-metrics")

async def get_pod_gpu(cluster_name: str, namespace: str, pod_name: str) -> dict:
    """
    Get Pod Gpu

    Deprecated. Use GET /{cluster}/workloads/{ns}/{workload_id}/gpu-metrics.

    Args:
        cluster_name: required (str).
        namespace: required (str).
        pod_name: required (str).
    """
    return await client.get(f"/api/v1/clusters/{cluster_name}/pods/{namespace}/{pod_name}/gpu-metrics")

async def get_workload_gpu(cluster_name: str, namespace: str, workload_id: str) -> dict:
    """
    Get Workload Gpu

    GPU metrics for a single workload (Kubernetes pod or future Slurm job).

    Args:
        cluster_name: required (str).
        namespace: required (str).
        workload_id: required (str).
    """
    return await client.get(f"/api/v1/clusters/{cluster_name}/workloads/{namespace}/{workload_id}/gpu-metrics")

async def get_last_discovery() -> dict:
    """
    Last Discovery

    Returns the result of the last successfully completed discovery.
    """
    return await client.get("/api/v1/discovery/last")

async def get_live_gpu_utilization() -> dict:
    """
    Gpu Utilization Live

    Return the latest GPU utilization % per cluster, from gpu_metrics_history.
    """
    return await client.get("/api/v1/gateways/gpu-utilization/live")

async def list_gateway_jobs(gateway_id: str) -> dict:
    """
    Gateway List Jobs

    Returns PENDING jobs assigned to this gateway.

    Args:
        gateway_id: required (str).
    """
    return await client.get(f"/api/v1/gateways/{gateway_id}/jobs")

async def get_health_predictions(cluster: str | None = None) -> dict:
    """
    Get Health Predictions

    Returns current GPU health predictions for this organisation.

    Args:
        cluster: optional (str).
    """
    params: dict = {}
    if cluster is not None:
        params["cluster"] = cluster
    return await client.get("/api/v1/gpu/health-predictions", params=params)

async def get_platform_health() -> dict:
    """
    Health Check

    Deep health endpoint — checks DB and Redis.
    """
    return await client.get("/api/v1/health")

async def list_insights(insight_type: str | None = None, severity: str | None = None, acknowledged: str | None = None, limit: int | None = None) -> dict:
    """
    List Insights

    List recent proactive insights for this organisation.

    Args:
        insight_type: optional (str).
        severity: optional (str).
        acknowledged: optional (str).
        limit: optional (int).
    """
    params: dict = {}
    if insight_type is not None:
        params["insight_type"] = insight_type
    if severity is not None:
        params["severity"] = severity
    if acknowledged is not None:
        params["acknowledged"] = acknowledged
    if limit is not None:
        params["limit"] = limit
    return await client.get("/api/v1/insights", params=params)

async def get_cluster_resource_metrics(hours: int | None = None, cluster: str | None = None) -> dict:
    """
    Cluster Resource Metrics

    Returns per-node CPU/memory metrics for the current org's clusters.

    Args:
        hours: optional (int).
        cluster: optional (str).
    """
    params: dict = {}
    if hours is not None:
        params["hours"] = hours
    if cluster is not None:
        params["cluster"] = cluster
    return await client.get("/api/v1/metrics/cluster-resources", params=params)

async def assess_migration_from_job(job_id: str) -> dict:
    """
    Assess From Job

    Assess the inventory a `vsphere_list_vms` job already gathered.

    Args:
        job_id: required (str).
    """
    return await client.get(f"/api/v1/migrations/assess/from-job/{job_id}")

async def list_migration_campaigns(limit: int | None = None) -> dict:
    """
    List Campaigns

    Args:
        limit: optional (int).
    """
    params: dict = {}
    if limit is not None:
        params["limit"] = limit
    return await client.get("/api/v1/migrations/campaigns", params=params)

async def get_migration_campaign(campaign_id: str, include_items: bool | None = None, item_status: str | None = None, item_limit: int | None = None) -> dict:
    """
    Get Campaign

    The campaign and where it stands; its items on request.

    Args:
        campaign_id: required (str).
        include_items: optional (bool).
        item_status: optional (str).
        item_limit: optional (int).
    """
    params: dict = {}
    if include_items is not None:
        params["include_items"] = include_items
    if item_status is not None:
        params["item_status"] = item_status
    if item_limit is not None:
        params["item_limit"] = item_limit
    return await client.get(f"/api/v1/migrations/campaigns/{campaign_id}", params=params)

async def get_migration_next_to_launch(campaign_id: str) -> dict:
    """
    Next To Launch

    What may leave now — and an empty list is the usual answer.

    Args:
        campaign_id: required (str).
    """
    return await client.get(f"/api/v1/migrations/campaigns/{campaign_id}/next")

async def list_pipeline_templates() -> dict:
    """
    List Pipeline Templates

    Returns the catalogue of built-in pipeline templates.
    """
    return await client.get("/api/v1/pipelines/templates")

async def get_pipeline(pipeline_id: str) -> dict:
    """
    Get Pipeline

    Args:
        pipeline_id: required (str).
    """
    return await client.get(f"/api/v1/pipelines/{pipeline_id}")

async def list_recommendations(pending_only: bool | None = None, limit: int | None = None) -> dict:
    """
    List Recommendations

    List recommendations for the current org, newest first.

    Args:
        pending_only: optional (bool).
        limit: optional (int).
    """
    params: dict = {}
    if pending_only is not None:
        params["pending_only"] = pending_only
    if limit is not None:
        params["limit"] = limit
    return await client.get("/api/v1/recommendations", params=params)

async def get_recommendation(event_id: str) -> dict:
    """
    Get Recommendation

    Args:
        event_id: required (str).
    """
    return await client.get(f"/api/v1/recommendations/{event_id}")

async def list_workloads(cluster_name: str | None = None, status: str | None = None, namespace: str | None = None, workload_type: str | None = None, limit: int | None = None, offset: int | None = None) -> dict:
    """
    List Workloads

    List workloads with real-time cost annotation.

    Args:
        cluster_name: optional (str).
        status: optional (str).
        namespace: optional (str).
        workload_type: optional (str).
        limit: optional (int).
        offset: optional (int).
    """
    params: dict = {}
    if cluster_name is not None:
        params["cluster_name"] = cluster_name
    if status is not None:
        params["status"] = status
    if namespace is not None:
        params["namespace"] = namespace
    if workload_type is not None:
        params["workload_type"] = workload_type
    if limit is not None:
        params["limit"] = limit
    if offset is not None:
        params["offset"] = offset
    return await client.get("/api/v1/workloads", params=params)

async def get_workload_cost_summary(cluster_name: str | None = None) -> dict:
    """
    Get Workload Cost Summary

    Aggregated GPU cost attribution for a cluster.

    Args:
        cluster_name: required (str).
    """
    params: dict = {}
    if cluster_name is not None:
        params["cluster_name"] = cluster_name
    return await client.get("/api/v1/workloads/cost-summary", params=params)

async def get_workload(workload_id: str) -> dict:
    """
    Get Workload

    Single workload detail with cost annotation.

    Args:
        workload_id: required (str).
    """
    return await client.get(f"/api/v1/workloads/{workload_id}")
