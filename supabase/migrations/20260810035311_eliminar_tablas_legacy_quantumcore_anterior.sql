-- Elimina exclusivamente las tablas del QuantumCore anterior.
-- No usa CASCADE: cualquier dependencia externa no prevista debe bloquear
-- la migración en lugar de borrar objetos ajenos por accidente.
drop table if exists
  public.agent_bindings,
  public.agents,
  public.approvals,
  public.artifacts,
  public.audit_logs,
  public.context_packs,
  public.conversations,
  public.decisions,
  public.events,
  public.executions,
  public.ideas,
  public.jobs,
  public.mcp_servers,
  public.memories,
  public.messages,
  public.organizations,
  public.projects,
  public.provider_configs,
  public.repo_connections,
  public.skills,
  public.tasks,
  public.tools,
  public.users,
  public.worker_definitions;
