"""
Tests for vibops_mcp/server.py

Verifies that all tools are registered on the MCP server with correct names,
and that the server instructions include the routing guide.

Note: argument routing is tested at the tool level in test_actions.py,
test_observation.py, test_governance.py and test_finops.py — there are no
wrappers to test here since tools are registered directly from tools/*.py.
"""
from vibops_mcp import server


EXPECTED_TOOLS = {
    # Observation (16)
    "list_clusters",
    "get_cluster_deployments",
    "list_jobs",
    "get_job",
    "get_gpu_metrics",
    "get_workload_breakdown",
    "get_mttr",
    "get_cost_estimate",
    "get_job_metrics",
    "list_gateways",
    "list_alerts",
    "list_secrets",
    "list_providers",
    "list_pipelines",
    "get_cluster_rate",
    "list_kubectl_contexts",
    # Actions (14)
    "scale_deployment",
    "deploy_model",
    "helm_upgrade",
    "helm_uninstall",
    "run_kubectl",
    "git_clone",
    "create_secret",
    "trigger_pipeline",
    "slurm_get_cluster_info",
    "slurm_list_jobs",
    "slurm_get_job_status",
    "slurm_get_job_output",
    "slurm_submit_job",
    "slurm_cancel_job",
    # Config (3)
    "set_cluster_rate",
    "register_gateway",
    "delete_gateway",
    # Actions — Container Registry (4)
    "registry_list_repos",
    "registry_list_tags",
    "registry_check_image",
    "registry_delete_tag",
    # Governance (22)
    "list_anomalies",
    "get_open_anomalies",
    "resolve_anomaly",
    "list_compliance_controls",
    "get_compliance_score",
    "update_compliance_control",
    "list_compliance_reports",
    "generate_compliance_report",
    "get_compliance_report",
    "list_audit_logs",
    "verify_audit_chain",
    "get_policy",
    "update_policy",
    "list_agent_identities",
    "create_agent_identity",
    "rotate_agent_identity",
    "revoke_agent_identity",
    "get_agent_dependency_graph",
    "get_agent_dependencies",
    "list_eval_rubrics",
    "evaluate_job",
    "get_job_evaluations",
    # Governance — Sprint 6 (5)
    "get_ldap_config",
    "update_ldap_config",
    "get_siem_config",
    "update_siem_config",
    "push_to_siem",
    # FinOps (5)
    "get_budget",
    "get_chargeback",
    "get_spend_trend",
    "get_waste_analysis",
    "get_vm_usage",
    # Agent FinOps (5)
    "get_agent_usage",
    "get_agent_usage_detail",
    "get_agent_budget",
    "set_agent_budget",
    "get_agent_model_rules",
    "update_agent_model_rule",
    # VM — Proxmox (5)
    "proxmox_list_vms",
    "proxmox_start_vm",
    "proxmox_stop_vm",
    "proxmox_create_snapshot",
    "proxmox_migrate_vm",
    # VM — Xen Orchestra (5 + 10 new)
    "xo_list_vms",
    "xo_start_vm",
    "xo_stop_vm",
    "xo_migrate_vm",
    "xo_snapshot_vm",
    "xo_v2v_list_esxi",
    "xo_v2v_list_vmware_vms",
    "xo_v2v_migrate",
    "xo_v2v_status",
    "xo_list_backups",
    "xo_run_backup",
    "xo_restore_backup",
    "xo_list_srs",
    "xo_list_tasks",
    "xo_rolling_pool_update",
    # VM — vSphere (8)
    "vsphere_list_vms",
    "vsphere_start_vm",
    "vsphere_stop_vm",
    "vsphere_restart_vm",
    "vsphere_migrate_vm",
    "vsphere_create_snapshot",
    "vsphere_get_vm",
    "vsphere_get_vm_metrics",
    "vsphere_list_hosts",
    # VM — HPE VME / Morpheus (13)
    "vme_list_instances",
    "vme_get_instance",
    "vme_list_servers",
    "vme_list_clouds",
    "vme_start_instance",
    "vme_stop_instance",
    "vme_restart_instance",
    "vme_create_snapshot",
    "vme_list_snapshots",
    "vme_convert_image",
    "vme_list_virtual_images",
    "vme_detect_vm_waste",
    "vme_get_activity",

    # Read-only endpoints opened on 21/12/2026 (61)
    "list_bare_metal_nodes",
    "list_action_catalog",
    "get_action_history",
    "get_top_workloads",
    "get_namespace_gpu",
    "get_pod_gpu",
    "get_workload_gpu",
    "get_last_discovery",
    "get_live_gpu_utilization",
    "list_gateway_jobs",
    "get_health_predictions",
    "get_platform_health",
    "list_insights",
    "get_cluster_resource_metrics",
    "assess_migration_from_job",
    "list_migration_campaigns",
    "get_migration_campaign",
    "get_migration_next_to_launch",
    "list_pipeline_templates",
    "get_pipeline",
    "list_recommendations",
    "get_recommendation",
    "list_workloads",
    "get_workload_cost_summary",
    "get_workload",
    "cloud_pricing_lookup",
    "list_agent_budgets",
    "export_billing",
    "get_budget_alerts",
    "list_chargeback_reports",
    "list_inference_logs",
    "list_llm_backend_rates",
    "list_vm_chargebacks",
    "get_vm_chargeback",
    "get_live_workload_cost",
    "list_pricing_rates",
    "list_vm_rates",
    "list_alert_rules",
    "list_alert_channels",
    "list_correlated_groups",
    "get_correlated_group",
    "list_approvals",
    "get_approval",
    "get_agent_tool_usage",
    "export_audit",
    "get_audit_public_key",
    "list_ai_act_controls",
    "get_ai_act_score",
    "list_compliance_check_results",
    "list_compliance_frameworks",
    "list_notification_channels",
    "list_notification_deliveries",
    "get_notification_delivery",
    "list_intervention_receipts",
    "get_intervention_receipt",
    "get_energy_and_carbon",
    "export_numecoeval",
    "export_sci",
    "list_grid_factors",
    "list_measurement_sources",
}


def _registered_tool_names() -> set[str]:
    """Extract the set of registered tool names from the FastMCP instance."""
    try:
        return {name for name in server.mcp._tool_manager._tools}
    except AttributeError:
        pass
    try:
        return {t.name for t in server.mcp.list_tools()}
    except Exception:
        pass
    return set(getattr(server.mcp, "_tools", {}).keys())


def test_all_tools_registered():
    """All expected tools must be registered on the MCP server."""
    registered = _registered_tool_names()
    missing = EXPECTED_TOOLS - registered
    assert not missing, f"Tools not registered: {missing}"


def test_no_unexpected_tools():
    """No extra tools should be registered beyond the expected set."""
    registered = _registered_tool_names()
    unexpected = registered - EXPECTED_TOOLS
    assert not unexpected, f"Unexpected tools registered: {unexpected}"


def test_scale_deployment_registered_not_scale_cluster():
    """scale_deployment must be registered (renamed from scale_cluster)."""
    registered = _registered_tool_names()
    assert "scale_deployment" in registered
    assert "scale_cluster" not in registered, (
        "scale_cluster was renamed to scale_deployment — old name must not be registered"
    )


def test_server_instructions_contain_routing_guide():
    """MCP instructions must contain routing hints for all major tool groups."""
    instructions = server.mcp._instructions if hasattr(server.mcp, "_instructions") else ""
    if not instructions:
        instructions = getattr(server.mcp, "instructions", "") or ""
    assert "list_clusters" in instructions
    assert "scale_deployment" in instructions
    assert "run_kubectl" in instructions
    assert "get_open_anomalies" in instructions
    assert "get_compliance_score" in instructions
    assert "generate_compliance_report" in instructions
    assert "verify_audit_chain" in instructions
    assert "get_waste_analysis" in instructions
