"""Modular Flask blueprints for the NexaAI backend."""
from blueprints.agents_workflows_bp import agents_workflows_bp
from blueprints.analytics_audit_bp import analytics_audit_bp
from blueprints.auth_bp import auth_bp
from blueprints.billing_quotas_bp import billing_quotas_bp
from blueprints.chats_inference_bp import chats_inference_bp
from blueprints.documents_rag_bp import documents_rag_bp
from blueprints.prompts_evals_bp import prompts_evals_bp
from blueprints.system_admin_bp import system_admin_bp
from blueprints.tasks_notifications_bp import tasks_notifications_bp
from blueprints.users_teams_bp import users_teams_bp
from blueprints.webhooks_jobs_plugins_bp import webhooks_jobs_plugins_bp

ALL_BLUEPRINTS = (
    auth_bp,
    users_teams_bp,
    documents_rag_bp,
    agents_workflows_bp,
    prompts_evals_bp,
    chats_inference_bp,
    tasks_notifications_bp,
    billing_quotas_bp,
    analytics_audit_bp,
    webhooks_jobs_plugins_bp,
    system_admin_bp,
)

