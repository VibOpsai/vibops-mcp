"""
Governance, compliance, security and observability tools for VibOps MCP.

Covers:
  - Anomaly detection & resolution
  - AI Act compliance controls & scoring
  - SOC 2 / RGPD / HIPAA compliance report generation
  - Immutable audit log inspection & chain verification
  - Organisation policy management
  - Agent identity lifecycle (create / rotate / revoke)
  - Agent dependency graph
  - LLM-as-judge evaluation rubrics & job evaluations
"""
from vibops_mcp import client


# ── Anomalies ─────────────────────────────────────────────────────────────────

async def list_anomalies(
    cluster_name: str | None = None,
    status: str | None = None,
) -> dict:
    """
    List GPU anomalies detected by VibOps across all clusters.

    Anomalies are detected automatically every 5 minutes: gpu_idle (<10 %
    utilisation), gpu_spike (>90 %), node_loss (node disappeared from scrape),
    utilization_drop (>30 pt drop in one window). Duplicates are suppressed —
    only one open event per anomaly type per cluster exists at a time.

    Args:
        cluster_name: Filter by cluster name (optional).
        status: Filter by status — "open" or "resolved" (optional, returns all if omitted).
    """
    params: dict = {}
    if cluster_name:
        params["cluster_name"] = cluster_name
    if status:
        params["status"] = status
    return await client.get("/api/v1/anomalies", params=params or None)


async def get_open_anomalies() -> dict:
    """
    Return all currently open (unresolved) GPU anomalies across the fleet.

    Use this for a quick fleet health check alongside list_alerts. An open
    anomaly means the triggering condition is still active. Resolution is
    automatic once the condition disappears, or manual via resolve_anomaly.
    """
    return await client.get("/api/v1/anomalies/open")


async def resolve_anomaly(anomaly_id: str, reason: str | None = None) -> dict:
    """
    Manually mark an anomaly as resolved.

    Use when the underlying issue has been addressed outside VibOps (e.g.
    a workload was restarted manually). Automatic resolution still applies
    when the condition normalises on the next detection cycle.

    Write operation — recorded in the audit log.

    Args:
        anomaly_id: UUID of the anomaly to resolve (from list_anomalies).
        reason: Optional free-text explanation of how the issue was resolved.
    """
    body: dict = {}
    if reason:
        body["reason"] = reason
    return await client.post(f"/api/v1/anomalies/{anomaly_id}/resolve", body=body)


# ── Compliance controls (multi-framework) ────────────────────────────────────

async def list_compliance_controls(framework: str | None = None) -> dict:
    """
    List compliance controls and their current status.

    Supports 19 regulatory frameworks: ai_act, gdpr, uk_gdpr, fadp, bdsg,
    kvkk, pdpl_saudi, appi, dpa_philippines, privacy_act_au, hipaa, ccpa,
    lfpdppp, pipl, dpdp, lgpd, pipeda, pdpa_singapore, pipa_korea.

    Each control has a framework, article, title, status (compliant / partial /
    non_compliant / not_applicable), optional notes, and an evidence URL.

    Use get_compliance_score to get the aggregated compliance percentage.

    Args:
        framework: Filter by regulatory framework key (optional, returns all if omitted).
    """
    params: dict = {}
    if framework:
        params["framework"] = framework
    return await client.get("/api/v1/compliance/controls", params=params or None)


async def get_compliance_score(framework: str | None = None) -> dict:
    """
    Return the organisation's compliance score (0–100) for a framework.

    Score is the weighted average of applicable controls: compliant=1.0,
    partial=0.5, non_compliant=0.0. Controls marked not_applicable are
    excluded from the denominator so they do not penalise the score.

    Use list_compliance_controls to see per-article breakdown and identify gaps.

    Args:
        framework: Regulatory framework key (optional — omit for aggregate across all).
    """
    params: dict = {}
    if framework:
        params["framework"] = framework
    return await client.get("/api/v1/compliance/controls/score", params=params or None)


async def update_compliance_control(
    control_id: str,
    status: str,
    notes: str | None = None,
    evidence_url: str | None = None,
) -> dict:
    """
    Update the status, notes or evidence URL of a compliance control.

    Works across all frameworks (AI Act, GDPR, PDPL, HIPAA, etc.).
    Write operation — recorded in the audit log.

    Args:
        control_id: UUID of the control to update (from list_compliance_controls).
        status: New compliance status — one of: compliant, partial,
                non_compliant, not_applicable.
        notes: Free-text justification or implementation notes (optional).
        evidence_url: URL to supporting evidence document or test report (optional).
    """
    body: dict = {"status": status}
    if notes is not None:
        body["notes"] = notes
    if evidence_url is not None:
        body["evidence_url"] = evidence_url
    return await client.patch(f"/api/v1/compliance/controls/{control_id}", body=body)


# ── Compliance reports ────────────────────────────────────────────────────────

async def list_compliance_reports(report_type: str | None = None) -> dict:
    """
    List generated compliance reports for the organisation.

    Reports are generated asynchronously; status moves from "pending" to
    "ready" (or "failed") once the audit log analysis completes. Use
    get_compliance_report to retrieve the full findings once ready.

    Args:
        report_type: Filter by framework — "soc2", "gdpr", or "hipaa" (optional).
    """
    params: dict = {}
    if report_type:
        params["report_type"] = report_type
    return await client.get("/api/v1/compliance/reports", params=params or None)


async def generate_compliance_report(report_type: str, period: str) -> dict:
    """
    Trigger generation of a compliance report by analysing the audit log.

    Generation is asynchronous — this call returns immediately with a report
    object in "pending" status. Poll get_compliance_report until status is
    "ready". Generation time depends on audit log volume for the period.

    Write operation — recorded in the audit log.

    Args:
        report_type: Compliance framework — "soc2", "gdpr", or "hipaa".
        period: Time period to analyse. Formats accepted:
                  "2026-Q1"  (quarter),
                  "2026-05"  (month),
                  "2026"     (full year).
    """
    return await client.post("/api/v1/compliance/reports", body={
        "report_type": report_type,
        "period": period,
    })


async def get_compliance_report(report_id: str) -> dict:
    """
    Retrieve a compliance report by ID, including its findings once ready.

    Poll this after generate_compliance_report until status == "ready".
    The "summary" field contains per-control findings, counts of passing /
    failing events, and remediation recommendations.

    Args:
        report_id: UUID of the report (from generate_compliance_report or
                   list_compliance_reports).
    """
    return await client.get(f"/api/v1/compliance/reports/{report_id}")


# ── Audit log ─────────────────────────────────────────────────────────────────

async def list_audit_logs(
    from_dt: str | None = None,
    to_dt: str | None = None,
    action: str | None = None,
    limit: int = 50,
) -> dict:
    """
    Query the immutable VibOps audit log.

    Every operation (deploy, scale, policy change, identity rotation…) is
    recorded with full context: actor, org, cluster, parameters, result,
    duration, cost. Entries are HMAC-chained — use verify_audit_chain to
    confirm integrity.

    Args:
        from_dt: Start of time window, ISO 8601 (e.g. "2026-05-01T00:00:00Z"). Optional.
        to_dt: End of time window, ISO 8601. Optional.
        action: Filter by action type (e.g. "helm_upgrade", "scale_cluster"). Optional.
        limit: Maximum number of entries to return (default 50, max 500).
    """
    params: dict = {"limit": limit}
    if from_dt:
        params["from"] = from_dt
    if to_dt:
        params["to"] = to_dt
    if action:
        params["action"] = action
    return await client.get("/api/v1/audit", params=params)


async def verify_audit_chain() -> dict:
    """
    Verify the cryptographic integrity of the entire audit log chain.

    Each audit entry is signed with HMAC-SHA256 chaining the previous entry's
    hash. This endpoint traverses the full chain and reports the first broken
    link if tampering is detected, or confirms the chain is intact.

    Returns: {"valid": true} if the chain is intact, or {"valid": false,
    "broken_at": <entry_id>, "detail": "..."} if corruption is found.
    """
    return await client.get("/api/v1/audit/verify")


# ── Policy ────────────────────────────────────────────────────────────────────

async def get_policy() -> dict:
    """
    Return the active policy configuration for the current organisation.

    Policy controls: allowed LLM models, budget limits per agent, tool
    permission matrix, rate limits, escalation rules and default-deny
    behaviour. Changes take effect immediately on all active agents.
    """
    return await client.get("/api/v1/policy")


async def update_policy(policy: dict) -> dict:
    """
    Replace the organisation policy configuration.

    The full policy object must be supplied (not a partial patch). Retrieve
    the current policy with get_policy, modify the desired fields, then submit.
    Changes are applied immediately — active agents will reflect the new policy
    within seconds. All changes are recorded in the audit log.

    Write operation — recorded in the audit log.

    Args:
        policy: Complete policy object as returned by get_policy, with
                modifications applied. Unknown keys are rejected.
    """
    return await client.put("/api/v1/policy", body=policy)


# ── Agent identity lifecycle ──────────────────────────────────────────────────

async def list_agent_identities() -> dict:
    """
    List all agent machine identities for the organisation.

    Each identity has a name, key prefix (vib_…), creation date, last-used
    timestamp, rotation history, and revocation status. The raw key is never
    stored — only its SHA-256 hash is retained after creation.

    Use create_agent_identity to issue a new identity for a service or agent.
    """
    return await client.get("/api/v1/agent-identities")


async def create_agent_identity(
    name: str,
    expires_at: str | None = None,
) -> dict:
    """
    Create a new agent machine identity and return its API key.

    The raw key is returned ONCE in this response and never again — store it
    securely immediately. The key is prefixed with "vib_" and stored as a
    SHA-256 hash in VibOps. If the key is lost, rotate the identity instead
    of recreating it.

    Write operation — recorded in the audit log.

    Args:
        name: Human-readable label for this identity (e.g. "pricing-agent-prod").
        expires_at: Optional expiry date in ISO 8601 format (e.g. "2027-01-01T00:00:00Z").
                    If omitted, the identity does not expire.
    """
    body: dict = {"name": name}
    if expires_at:
        body["expires_at"] = expires_at
    return await client.post("/api/v1/agent-identities", body=body)


async def rotate_agent_identity(identity_id: str) -> dict:
    """
    Rotate the API key for an agent identity.

    Generates a new key and immediately invalidates the previous one. The new
    raw key is returned ONCE in this response — store it securely. The identity
    itself (ID, name, history) is preserved; only the key changes.

    Use this for scheduled key rotation or if a key is suspected of being
    compromised. To permanently disable an identity, use revoke_agent_identity.

    Write operation — recorded in the audit log.

    Args:
        identity_id: UUID of the identity to rotate (from list_agent_identities).
    """
    return await client.post(f"/api/v1/agent-identities/{identity_id}/rotate")


async def revoke_agent_identity(identity_id: str) -> dict:
    """
    Permanently revoke an agent identity, blocking all future authentication.

    Revocation is immediate and irreversible. The identity record is retained
    for audit purposes but the key is rejected on all subsequent API calls.
    Use rotate_agent_identity instead if you simply want to cycle the key.

    Write operation — recorded in the audit log.

    Args:
        identity_id: UUID of the identity to revoke (from list_agent_identities).
    """
    return await client.post(f"/api/v1/agent-identities/{identity_id}/revoke")


# ── Agent dependency graph ────────────────────────────────────────────────────

async def get_agent_dependency_graph() -> dict:
    """
    Return the full directed dependency graph for all agents in the organisation.

    Edges represent runtime relationships: agent→model (which LLM an agent
    calls), agent→connector (which data sources it uses), agent→agent (which
    sub-agents it orchestrates). Each edge records call_count, first_seen and
    last_seen timestamps.

    Key use case: impact analysis — "if I replace this LLM model, which agents
    are affected and how frequently do they call it?"
    """
    return await client.get("/api/v1/agents/graph")


async def get_agent_dependencies(agent_id: str) -> dict:
    """
    Return the dependency edges for a single agent.

    Shows what models, connectors and sub-agents this agent depends on, with
    call counts and timestamps. Use get_agent_dependency_graph for the full
    organisation-wide view.

    Args:
        agent_id: ID or name of the agent (as registered in the tool catalogue).
    """
    return await client.get(f"/api/v1/agents/{agent_id}/dependencies")


# ── LLM-as-judge evaluation ───────────────────────────────────────────────────

async def list_eval_rubrics() -> dict:
    """
    List LLM-as-judge evaluation rubrics defined for the organisation.

    A rubric defines evaluation criteria (accuracy, safety, relevance…), a
    scoring grid (0–10 with justification), and the LLM provider used as judge
    (Claude, OpenAI, Ollama, Groq). Rubrics marked is_auto_scanner=true trigger
    automatically after every completed job.
    """
    return await client.get("/api/v1/eval/rubrics")


async def evaluate_job(job_id: str, rubric_id: str) -> dict:
    """
    Trigger an LLM-as-judge evaluation of a completed job against a rubric.

    The evaluation runs asynchronously: the judge LLM scores the job's
    input/output against each criterion in the rubric and produces a numeric
    score with a textual justification. Results are retrievable via
    get_job_evaluations.

    Write operation — recorded in the audit log.

    Args:
        job_id: UUID of the job to evaluate (must be in "success" or "failed" state).
        rubric_id: UUID of the rubric to apply (from list_eval_rubrics).
    """
    return await client.post(f"/api/v1/eval/jobs/{job_id}/evaluate", body={
        "rubric_id": rubric_id,
    })


async def get_job_evaluations(job_id: str) -> dict:
    """
    Return all LLM-as-judge evaluation results for a specific job.

    Each evaluation includes: rubric applied, overall score (0–10), per-criterion
    breakdown, textual justification from the judge LLM, evaluation timestamp
    and the provider used. A job may have multiple evaluations if different
    rubrics were applied or if it was re-evaluated.

    Args:
        job_id: UUID of the job (from list_jobs or get_job).
    """
    return await client.get(f"/api/v1/eval/jobs/{job_id}/evaluations")


# ── LDAP / Active Directory ───────────────────────────────────────────────────

async def get_ldap_config() -> dict:
    """
    Return the LDAP / Active Directory authentication configuration for the
    current organisation.

    Shows whether LDAP is enabled, the server URL, bind DN, search base,
    search filter, JIT provisioning flag, and default role. The bind password
    is never returned — ldap_bind_password_set indicates whether one is stored.
    """
    return await client.get("/api/v1/ldap/config")


async def update_ldap_config(
    ldap_server_url: str | None = None,
    ldap_bind_dn: str | None = None,
    ldap_bind_password: str | None = None,
    ldap_search_base: str | None = None,
    ldap_search_filter: str | None = None,
    ldap_default_role: str | None = None,
    ldap_jit_provisioning: bool | None = None,
    ldap_enabled: bool | None = None,
) -> dict:
    """
    Update the LDAP / Active Directory configuration for the current organisation.

    Only supplied fields are updated — omitted fields are left unchanged.
    To enable LDAP (ldap_enabled=True), ldap_server_url, ldap_bind_dn,
    ldap_bind_password, and ldap_search_base must already be set (or provided
    in the same call). Requires org_admin role.

    Search filter examples:
      OpenLDAP  : (uid={username})
      Active Directory: (sAMAccountName={username})
      Azure AD on-prem: (userPrincipalName={username}@domain.com)

    Args:
        ldap_server_url: LDAP server URL, e.g. ldap://dc.corp.local or ldaps://dc.corp.local.
        ldap_bind_dn: Service account DN, e.g. cn=svc-vibops,ou=users,dc=corp,dc=local.
        ldap_bind_password: Service account password (stored Fernet-encrypted).
        ldap_search_base: Search base DN, e.g. ou=users,dc=corp,dc=local.
        ldap_search_filter: User search filter with {username} placeholder (default: (uid={username})).
        ldap_default_role: Role assigned to JIT-provisioned users — member, admin, or viewer.
        ldap_jit_provisioning: If True, unknown users are auto-provisioned on first login.
        ldap_enabled: Set True to activate LDAP login, False to disable without clearing config.
    """
    body: dict = {}
    if ldap_server_url is not None:
        body["ldap_server_url"] = ldap_server_url
    if ldap_bind_dn is not None:
        body["ldap_bind_dn"] = ldap_bind_dn
    if ldap_bind_password is not None:
        body["ldap_bind_password"] = ldap_bind_password
    if ldap_search_base is not None:
        body["ldap_search_base"] = ldap_search_base
    if ldap_search_filter is not None:
        body["ldap_search_filter"] = ldap_search_filter
    if ldap_default_role is not None:
        body["ldap_default_role"] = ldap_default_role
    if ldap_jit_provisioning is not None:
        body["ldap_jit_provisioning"] = ldap_jit_provisioning
    if ldap_enabled is not None:
        body["ldap_enabled"] = ldap_enabled
    return await client.put("/api/v1/ldap/config", body=body)


# ── SIEM push export ──────────────────────────────────────────────────────────

async def get_siem_config() -> dict:
    """
    Return the SIEM push export configuration for the current organisation.

    Shows the configured provider (splunk or datadog), the destination endpoint,
    and whether a token is stored. The token itself is never returned.
    """
    return await client.get("/api/v1/audit/siem/config")


async def update_siem_config(
    siem_provider: str | None = None,
    siem_endpoint: str | None = None,
    siem_token: str | None = None,
) -> dict:
    """
    Configure the SIEM push export destination for the current organisation.

    Only supplied fields are updated. Requires org_admin role.

    Splunk:  siem_provider="splunk",  siem_endpoint="https://splunk.corp.local:8088",
             siem_token="<HEC token>"
    Datadog: siem_provider="datadog", siem_endpoint="datadoghq.com" (or datadoghq.eu),
             siem_token="<DD API key>"

    Once configured, use push_to_siem to push audit events on demand.

    Args:
        siem_provider: Destination type — "splunk" or "datadog".
        siem_endpoint: Splunk HEC base URL or Datadog site (e.g. datadoghq.com).
        siem_token: Splunk HEC token or Datadog API key (stored Fernet-encrypted).
    """
    body: dict = {}
    if siem_provider is not None:
        body["siem_provider"] = siem_provider
    if siem_endpoint is not None:
        body["siem_endpoint"] = siem_endpoint
    if siem_token is not None:
        body["siem_token"] = siem_token
    return await client.put("/api/v1/audit/siem/config", body=body)


async def push_to_siem(
    since: str | None = None,
    until: str | None = None,
    action: str | None = None,
    limit: int = 10000,
) -> dict:
    """
    Push audit log events to the configured SIEM (Splunk HEC or Datadog Logs API).

    Sends matching audit rows to the SIEM in a single batched request.
    Returns the number of events pushed and the provider used.
    Requires org_admin role and a configured SIEM destination (update_siem_config).

    The pull-based export (GET /audit/export?format=cef|leef|json) remains
    available as an alternative for batch ingestion.

    Args:
        since: ISO 8601 start timestamp (e.g. 2026-06-01T00:00:00Z). Defaults to all history.
        until: ISO 8601 end timestamp. Defaults to now.
        action: Filter by action name (e.g. "scale_cluster", "deploy_model").
        limit: Maximum number of events to push (default 10 000).
    """
    params: dict = {"limit": limit}
    if since:
        params["since"] = since
    if until:
        params["until"] = until
    if action:
        params["action"] = action
    return await client.post("/api/v1/audit/siem/push", body=params)


async def get_agent_model_rules() -> dict:
    """
    List all active agent model access rules for the organisation.

    Rules control which LLM models each agent is allowed to use. Uses glob
    patterns for agent_id matching (e.g. "data-pipeline-*") and model matching
    (e.g. "llama-*"). Deny takes precedence over allow.
    """
    return await client.get("/api/v1/policy/agent-model-rules")


async def update_agent_model_rule(
    agent_id_pattern: str,
    allowed_models: list[str] | None = None,
    denied_models: list[str] | None = None,
) -> dict:
    """
    Create a new agent model access rule. Controls which LLM models an agent
    can use through the VibOps LLM proxy.

    Examples:
    - Allow pricing agents only Llama models: pattern="pricing-*", allowed=["llama-*"]
    - Block all agents from GPT-4o: pattern="*", denied=["gpt-4o*"]

    Args:
        agent_id_pattern: Glob pattern matching agent IDs (e.g. "pricing-*", "*").
        allowed_models: List of model glob patterns the agent MAY use. Empty = all allowed.
        denied_models: List of model glob patterns the agent MUST NOT use. Deny overrides allow.
    """
    body: dict = {"agent_id_pattern": agent_id_pattern}
    if allowed_models is not None:
        body["allowed_models"] = allowed_models
    if denied_models is not None:
        body["denied_models"] = denied_models
    return await client.post("/api/v1/policy/agent-model-rules", body=body)

# ── Read-only endpoints opened to the MCP on 21/12/2026 ──────────────────────
#
# The free server exposed 41 of the API's 151 GET routes. These are the rest of
# the infrastructure, cost and compliance reads; what reads costs nothing in
# governance, so it belongs in the acquisition hook. Tenant administration,
# identity, secrets and the training dataset stay out of it on purpose.


async def list_alert_rules(rule_type: str | None = None) -> dict:
    """
    List Alert Rules

    Args:
        rule_type: optional (str).
    """
    params: dict = {}
    if rule_type is not None:
        params["rule_type"] = rule_type
    return await client.get("/api/v1/alert-rules", params=params)

async def list_alert_channels() -> dict:
    """
    List Alert Channels

    Returns the currently configured notification channels (env-vars + DB).
    """
    return await client.get("/api/v1/alerts/channels")

async def list_correlated_groups(limit: int | None = None) -> dict:
    """
    List Correlated Groups

    Lists correlation groups with summary info.

    Args:
        limit: optional (int).
    """
    params: dict = {}
    if limit is not None:
        params["limit"] = limit
    return await client.get("/api/v1/alerts/correlated", params=params)

async def get_correlated_group(group_id: str, limit: int | None = None) -> dict:
    """
    Get Correlated Group

    Returns all alerts belonging to a specific correlation group.

    Args:
        group_id: required (str).
        limit: optional (int).
    """
    params: dict = {}
    if limit is not None:
        params["limit"] = limit
    return await client.get(f"/api/v1/alerts/correlated/{group_id}", params=params)

async def list_approvals() -> dict:
    """
    List Approvals

    Returns all pending approval gates for the caller's org.
    """
    return await client.get("/api/v1/approvals")

async def get_approval(gate_id: str) -> dict:
    """
    Get Approval

    Returns a specific approval gate (any status) scoped to caller's org.

    Args:
        gate_id: required (str).
    """
    return await client.get(f"/api/v1/approvals/{gate_id}")

async def get_agent_tool_usage(days: int | None = None) -> dict:
    """
    Agent Tool Usage

    What this organisation's agent has actually called over the last `days`,

    Args:
        days: optional (int).
    """
    params: dict = {}
    if days is not None:
        params["days"] = days
    return await client.get("/api/v1/audit/agent-tool-usage", params=params)

async def export_audit(format: str | None = None, since: str | None = None, until: str | None = None, action: str | None = None, actor_user_id: str | None = None, limit: int | None = None) -> dict:
    """
    Export Audit

    Bulk export of the audit trail for a SIEM or an auditor.

    Args:
        format: optional (str).
        since: optional (str).
        until: optional (str).
        action: optional (str).
        actor_user_id: optional (str).
        limit: optional (int).
    """
    params: dict = {}
    if format is not None:
        params["format"] = format
    if since is not None:
        params["since"] = since
    if until is not None:
        params["until"] = until
    if action is not None:
        params["action"] = action
    if actor_user_id is not None:
        params["actor_user_id"] = actor_user_id
    if limit is not None:
        params["limit"] = limit
    return await client.get("/api/v1/audit/export", params=params)

async def get_audit_public_key() -> dict:
    """
    Audit Public Key
    """
    return await client.get("/api/v1/audit/public-key")

async def list_ai_act_controls(limit: int | None = None) -> dict:
    """
    List Ai Act Controls

    Args:
        limit: optional (int).
    """
    params: dict = {}
    if limit is not None:
        params["limit"] = limit
    return await client.get("/api/v1/compliance/ai-act", params=params)

async def get_ai_act_score() -> dict:
    """
    Ai Act Score
    """
    return await client.get("/api/v1/compliance/ai-act/score")

async def list_compliance_check_results(control_id: str | None = None, check_id: str | None = None, status: str | None = None, limit: int | None = None) -> dict:
    """
    List Compliance Check Results

    List recent compliance check results.

    Args:
        control_id: optional (str).
        check_id: optional (str).
        status: optional (str).
        limit: optional (int).
    """
    params: dict = {}
    if control_id is not None:
        params["control_id"] = control_id
    if check_id is not None:
        params["check_id"] = check_id
    if status is not None:
        params["status"] = status
    if limit is not None:
        params["limit"] = limit
    return await client.get("/api/v1/compliance/check/results", params=params)

async def list_compliance_frameworks() -> dict:
    """
    List Frameworks

    List all supported compliance frameworks with metadata.
    """
    return await client.get("/api/v1/compliance/controls/frameworks")

async def list_notification_channels() -> dict:
    """
    List Channels
    """
    return await client.get("/api/v1/notifications/channels")

async def list_notification_deliveries(status: str | None = None, limit: int | None = None) -> dict:
    """
    List Deliveries

    Args:
        status: optional (str).
        limit: optional (int).
    """
    params: dict = {}
    if status is not None:
        params["status"] = status
    if limit is not None:
        params["limit"] = limit
    return await client.get("/api/v1/notifications/deliveries", params=params)

async def get_notification_delivery(delivery_id: str) -> dict:
    """
    Get Delivery

    Args:
        delivery_id: required (str).
    """
    return await client.get(f"/api/v1/notifications/deliveries/{delivery_id}")

async def list_intervention_receipts(since: str | None = None, until: str | None = None, limit: int | None = None) -> dict:
    """
    List Receipts

    One entry per unattended run a trigger started, with an outcome hint

    Args:
        since: optional (str).
        until: optional (str).
        limit: optional (int).
    """
    params: dict = {}
    if since is not None:
        params["since"] = since
    if until is not None:
        params["until"] = until
    if limit is not None:
        params["limit"] = limit
    return await client.get("/api/v1/receipts", params=params)

async def get_intervention_receipt(receipt_id: str, format: str | None = None) -> dict:
    """
    Get Receipt

    The receipt: the ask, the mandate, what ran with its read-back verdict,

    Args:
        receipt_id: required (str).
        format: optional (str).
    """
    params: dict = {}
    if format is not None:
        params["format"] = format
    return await client.get(f"/api/v1/receipts/{receipt_id}", params=params)
