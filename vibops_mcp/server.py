"""
VibOps MCP server — entry point.

Run via:
  vibops-mcp              (after pip install vibops-mcp)
  python -m vibops_mcp    (from source)

Required environment variables:
  VIBOPS_URL    — base URL of your VibOps instance
  VIBOPS_TOKEN  — API token (VibOps → Settings → API Tokens)

MCP client configuration (see README.md for where each client reads it):
  {
    "mcpServers": {
      "vibops": {
        "command": "vibops-mcp",
        "env": {
          "VIBOPS_URL": "https://vibops.example.com",
          "VIBOPS_TOKEN": "your-token-here"
        }
      }
    }
  }
"""
from mcp.server.fastmcp import FastMCP

from vibops_mcp import __version__
from vibops_mcp.tools import observation, actions, config, governance, finops, greenops

mcp = FastMCP(
    name="vibops",
    instructions=(
        "You are connected to a VibOps instance that manages GPU Kubernetes infrastructure.\n\n"
        "Routing guide:\n"
        "- Start with list_clusters to discover available clusters before taking any action.\n"
        "- list_clusters returns gateway_id per cluster — pass it to action tools when multiple gateways share a cluster name.\n"
        "- For general fleet health, call list_clusters then list_alerts then get_open_anomalies.\n"
        "- To investigate a specific cluster, call get_cluster_deployments.\n"
        "- GPU utilisation: get_gpu_metrics. Cost: get_cost_estimate. Workload types: get_workload_breakdown.\n"
        "- Job health (success rate, latency): get_job_metrics. For individual jobs: get_job or list_jobs.\n"
        "- To scale pods in a deployment, use scale_deployment. Do not use helm or run_kubectl for scaling.\n"
        "- To deploy a model, use deploy_model. For arbitrary Helm charts, use helm_upgrade.\n"
        "- Use run_kubectl only for operations not covered by dedicated tools (get, describe, logs).\n"
        "- Before triggering a pipeline, use list_pipelines to find its UUID.\n"
        "- GPU anomalies (idle, spike, node loss): get_open_anomalies, then resolve_anomaly once fixed.\n"
        "- Compliance controls (AI Act, GDPR, PDPL, HIPAA…): list_compliance_controls(framework=) + get_compliance_score(framework=). Update with update_compliance_control.\n"
        "- Compliance reports (SOC 2, RGPD, HIPAA): generate_compliance_report, then poll get_compliance_report.\n"
        "- Audit integrity: list_audit_logs to query events, verify_audit_chain to confirm no tampering.\n"
        "- Policy changes: get_policy first, modify, then update_policy. Changes are immediate.\n"
        "- Agent machine keys: list_agent_identities, create_agent_identity (key shown once), rotate_agent_identity, revoke_agent_identity.\n"
        "- Agent dependencies: get_agent_dependency_graph for org-wide view, get_agent_dependencies for one agent.\n"
        "- Job quality: list_eval_rubrics, evaluate_job, get_job_evaluations.\n"
        "- GPU cost & waste: get_budget, get_spend_trend, get_chargeback, get_waste_analysis.\n"
        "- LDAP / Active Directory: get_ldap_config to inspect, update_ldap_config to configure or enable/disable.\n"
        "- SIEM push: get_siem_config to inspect, update_siem_config to set Splunk/Datadog destination, push_to_siem to export audit events.\n"
        "- HPE VME (Morpheus): vme_list_instances, vme_get_instance, vme_list_servers, vme_list_clouds for inventory. vme_start/stop/restart_instance for lifecycle. vme_create_snapshot, vme_list_snapshots for protection. vme_convert_image for VMware→VME migration (vmdk→qcow2). vme_detect_vm_waste for FinOps.\n"
        "- Container registry: registry_list_repos, registry_list_tags, registry_check_image for inspection; registry_delete_tag (confirmed=True) to remove stale tags.\n"
        "- Agent inference FinOps: get_agent_usage for per-agent LLM cost attribution, get_agent_usage_detail for drill-down on a specific agent.\n"
        "- All write operations (deploy, scale, helm, kubectl, policy, identities) are recorded in the VibOps audit log.\n"
        "- VibOps jobs are infrastructure operations, not Kubernetes Jobs. Use list_jobs to review recent operations."
    ),
)

# ── La version annoncee aux clients ─────────────────────────────────────────
#
# `FastMCP` n'a pas de parametre `version` (mesure sur mcp 1.30.0 : sa signature
# accepte `name`, `instructions`, `website_url`, `icons` et vingt autres, pas
# celui-la). Le serveur bas niveau l'accepte, et il vaut `None` par defaut —
# c'est ce `None` qui fait retomber la bibliotheque sur **sa propre** version.
#
# Consequence mesuree le 13/10/2026, en parlant MCP au binaire installe depuis
# PyPI : `initialize` rendait `serverInfo {name: "vibops", version: "1.30.0"}`.
# Un client y lisait la version du SDK MCP et apprenait donc **rien** sur ce
# produit, qui etait en 0.55.3.
#
# L'affectation passe par un attribut prive, et c'est assume parce que
# l'observable est tenu par un test : `tests/test_the_announced_version_is_ours.py`
# interroge `create_initialization_options()`, c'est-a-dire le chemin que la
# bibliotheque emprunte reellement pour construire sa reponse. Si elle renomme
# son interne, ce test tombe au lieu de laisser le serveur annoncer en silence
# la version de quelqu'un d'autre.
mcp._mcp_server.version = __version__


# ── Observation tools (42) ────────────────────────────────────────────────────

mcp.tool()(observation.list_clusters)
mcp.tool()(observation.get_cluster_deployments)
mcp.tool()(observation.list_jobs)
mcp.tool()(observation.get_job)
mcp.tool()(observation.get_gpu_metrics)
mcp.tool()(observation.get_workload_breakdown)
mcp.tool()(observation.get_mttr)
mcp.tool()(observation.get_cost_estimate)
mcp.tool()(observation.get_job_metrics)
mcp.tool()(observation.get_vm_usage)
mcp.tool()(observation.list_gateways)
mcp.tool()(observation.list_alerts)
mcp.tool()(observation.list_secrets)
mcp.tool()(observation.list_providers)
mcp.tool()(observation.list_pipelines)
mcp.tool()(observation.get_cluster_rate)
mcp.tool()(observation.list_kubectl_contexts)
mcp.tool()(observation.list_bare_metal_nodes)
mcp.tool()(observation.list_action_catalog)
mcp.tool()(observation.get_action_history)
mcp.tool()(observation.get_top_workloads)
mcp.tool()(observation.get_namespace_gpu)
mcp.tool()(observation.get_pod_gpu)
mcp.tool()(observation.get_workload_gpu)
mcp.tool()(observation.get_last_discovery)
mcp.tool()(observation.get_live_gpu_utilization)
mcp.tool()(observation.list_gateway_jobs)
mcp.tool()(observation.get_health_predictions)
mcp.tool()(observation.get_platform_health)
mcp.tool()(observation.list_insights)
mcp.tool()(observation.get_cluster_resource_metrics)
mcp.tool()(observation.assess_migration_from_job)
mcp.tool()(observation.list_migration_campaigns)
mcp.tool()(observation.get_migration_campaign)
mcp.tool()(observation.get_migration_next_to_launch)
mcp.tool()(observation.list_pipeline_templates)
mcp.tool()(observation.get_pipeline)
mcp.tool()(observation.list_recommendations)
mcp.tool()(observation.get_recommendation)
mcp.tool()(observation.list_workloads)
mcp.tool()(observation.get_workload_cost_summary)
mcp.tool()(observation.get_workload)

# ── Action tools (60) ─────────────────────────────────────────────────────────

mcp.tool()(actions.scale_deployment)
mcp.tool()(actions.deploy_model)
mcp.tool()(actions.helm_upgrade)
mcp.tool()(actions.helm_uninstall)
mcp.tool()(actions.run_kubectl)
mcp.tool()(actions.git_clone)
mcp.tool()(actions.create_secret)
mcp.tool()(actions.trigger_pipeline)

# Slurm HPC
mcp.tool()(actions.slurm_get_cluster_info)
mcp.tool()(actions.slurm_list_jobs)
mcp.tool()(actions.slurm_get_job_status)
mcp.tool()(actions.slurm_get_job_output)
mcp.tool()(actions.slurm_submit_job)
mcp.tool()(actions.slurm_cancel_job)

# Container registry
mcp.tool()(actions.registry_list_repos)
mcp.tool()(actions.registry_list_tags)
mcp.tool()(actions.registry_check_image)
mcp.tool()(actions.registry_delete_tag)

# VM / Hypervisor (Proxmox + Xen Orchestra)
mcp.tool()(actions.proxmox_list_vms)
mcp.tool()(actions.proxmox_start_vm)
mcp.tool()(actions.proxmox_stop_vm)
mcp.tool()(actions.proxmox_migrate_vm)
mcp.tool()(actions.proxmox_create_snapshot)
mcp.tool()(actions.xo_list_vms)
mcp.tool()(actions.xo_start_vm)
mcp.tool()(actions.xo_stop_vm)
mcp.tool()(actions.xo_migrate_vm)
mcp.tool()(actions.xo_snapshot_vm)

# XO V2V Migration + Backup + Storage
mcp.tool()(actions.xo_v2v_list_esxi)
mcp.tool()(actions.xo_v2v_list_vmware_vms)
mcp.tool()(actions.xo_v2v_migrate)
mcp.tool()(actions.xo_v2v_status)
mcp.tool()(actions.xo_list_backups)
mcp.tool()(actions.xo_run_backup)
mcp.tool()(actions.xo_restore_backup)
mcp.tool()(actions.xo_list_srs)
mcp.tool()(actions.xo_list_tasks)
mcp.tool()(actions.xo_rolling_pool_update)

# VMware vSphere
mcp.tool()(actions.vsphere_list_vms)
mcp.tool()(actions.vsphere_get_vm)
mcp.tool()(actions.vsphere_start_vm)
mcp.tool()(actions.vsphere_stop_vm)
mcp.tool()(actions.vsphere_restart_vm)
mcp.tool()(actions.vsphere_migrate_vm)
mcp.tool()(actions.vsphere_create_snapshot)
mcp.tool()(actions.vsphere_list_hosts)
mcp.tool()(actions.vsphere_get_vm_metrics)

# HPE VME (Morpheus) — 13 tools
mcp.tool()(actions.vme_list_instances)
mcp.tool()(actions.vme_get_instance)
mcp.tool()(actions.vme_list_servers)
mcp.tool()(actions.vme_list_clouds)
mcp.tool()(actions.vme_start_instance)
mcp.tool()(actions.vme_stop_instance)
mcp.tool()(actions.vme_restart_instance)
mcp.tool()(actions.vme_create_snapshot)
mcp.tool()(actions.vme_list_snapshots)
mcp.tool()(actions.vme_convert_image)
mcp.tool()(actions.vme_list_virtual_images)
mcp.tool()(actions.vme_detect_vm_waste)
mcp.tool()(actions.vme_get_activity)


# ── Configuration tools (3) ───────────────────────────────────────────────────

mcp.tool()(config.set_cluster_rate)
mcp.tool()(config.register_gateway)
mcp.tool()(config.delete_gateway)


# ── Governance tools (47) ─────────────────────────────────────────────────────

# Anomalies
mcp.tool()(governance.list_anomalies)
mcp.tool()(governance.get_open_anomalies)
mcp.tool()(governance.resolve_anomaly)

# Compliance controls (multi-framework)
mcp.tool()(governance.list_compliance_controls)
mcp.tool()(governance.get_compliance_score)
mcp.tool()(governance.update_compliance_control)

# Compliance reports
mcp.tool()(governance.list_compliance_reports)
mcp.tool()(governance.generate_compliance_report)
mcp.tool()(governance.get_compliance_report)

# Audit log
mcp.tool()(governance.list_audit_logs)
mcp.tool()(governance.verify_audit_chain)

# Policy
mcp.tool()(governance.get_policy)
mcp.tool()(governance.update_policy)

# Agent identity lifecycle
mcp.tool()(governance.list_agent_identities)
mcp.tool()(governance.create_agent_identity)
mcp.tool()(governance.rotate_agent_identity)
mcp.tool()(governance.revoke_agent_identity)

# Agent dependency graph
mcp.tool()(governance.get_agent_dependency_graph)
mcp.tool()(governance.get_agent_dependencies)

# LLM-as-judge evaluation
mcp.tool()(governance.list_eval_rubrics)
mcp.tool()(governance.evaluate_job)
mcp.tool()(governance.get_job_evaluations)

# LDAP / Active Directory
mcp.tool()(governance.get_ldap_config)
mcp.tool()(governance.update_ldap_config)

# SIEM push export
mcp.tool()(governance.get_siem_config)
mcp.tool()(governance.update_siem_config)
mcp.tool()(governance.push_to_siem)


# Agent model rules
mcp.tool()(governance.get_agent_model_rules)
mcp.tool()(governance.update_agent_model_rule)
mcp.tool()(governance.list_alert_rules)
mcp.tool()(governance.list_alert_channels)
mcp.tool()(governance.list_correlated_groups)
mcp.tool()(governance.get_correlated_group)
mcp.tool()(governance.list_approvals)
mcp.tool()(governance.get_approval)
mcp.tool()(governance.get_agent_tool_usage)
mcp.tool()(governance.export_audit)
mcp.tool()(governance.get_audit_public_key)
mcp.tool()(governance.list_ai_act_controls)
mcp.tool()(governance.get_ai_act_score)
mcp.tool()(governance.list_compliance_check_results)
mcp.tool()(governance.list_compliance_frameworks)
mcp.tool()(governance.list_notification_channels)
mcp.tool()(governance.list_notification_deliveries)
mcp.tool()(governance.get_notification_delivery)
mcp.tool()(governance.list_intervention_receipts)
mcp.tool()(governance.get_intervention_receipt)

# ── FinOps tools (20) ─────────────────────────────────────────────────────────

mcp.tool()(finops.get_budget)
mcp.tool()(finops.get_chargeback)
mcp.tool()(finops.get_spend_trend)
mcp.tool()(finops.get_waste_analysis)
mcp.tool()(finops.get_agent_usage)
mcp.tool()(finops.get_agent_usage_detail)
mcp.tool()(finops.get_agent_budget)
mcp.tool()(finops.set_agent_budget)
mcp.tool()(finops.cloud_pricing_lookup)
mcp.tool()(finops.list_agent_budgets)
mcp.tool()(finops.export_billing)
mcp.tool()(finops.get_budget_alerts)
mcp.tool()(finops.list_chargeback_reports)
mcp.tool()(finops.list_inference_logs)
mcp.tool()(finops.list_llm_backend_rates)
mcp.tool()(finops.list_vm_chargebacks)
mcp.tool()(finops.get_vm_chargeback)
mcp.tool()(finops.get_live_workload_cost)
mcp.tool()(finops.list_pricing_rates)
mcp.tool()(finops.list_vm_rates)

# ── GreenOps tools (5) ────────────────────────────────────────────────────

mcp.tool()(greenops.get_energy_and_carbon)
mcp.tool()(greenops.export_numecoeval)
mcp.tool()(greenops.export_sci)
mcp.tool()(greenops.list_grid_factors)
mcp.tool()(greenops.list_measurement_sources)

# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
