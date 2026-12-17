# Created by Sinatra Gunda 
# Created at 17/11/2026 07:59
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import os
import selectors

from dependency_injector import containers ,providers
from dependency_injector.containers import WiringConfiguration


CLOUD_STORAGE_SERVICE_PROVIDER = os.environ['CLOUD_STORAGE_SERVICE']
PAYMENTS_PROVIDER = os.environ['PAYMENTS_PROVIDER']

class Container(containers.DeclarativeContainer):
    wiring_config = WiringConfiguration(
        packages=['ifrs_metrics_engine.apps', 'billing'],
        modules=['boot_infrastructure.middleware.clerk_authentication_middleware'],
    )
    email_service = providers.Factory("ifrs_metrics_engine.utils.email.email_service.EmailService")
    workspace_member_service = providers.Factory("ifrs_metrics_engine.apps.workspace.workspace_member_service.WorkspaceMemberService")
    cloud_fare_storage_service = providers.Factory("ifrs_metrics_engine.utils.datasets.cloud_fare_r2_storage_service.CloudFareR2StorageService")
    contabo_storage_service = providers.Factory("ifrs_metrics_engine.utils.datasets.contabo_s3_storage_service.ContaboS3StorageService")

    cloud_storage_service = providers.Selector(
        lambda : CLOUD_STORAGE_SERVICE_PROVIDER,
        CLOUD_FARE = cloud_fare_storage_service,
        CONTABO = contabo_storage_service)

    pocketsflow_payments_service = providers.Factory("billing.payments.pockets_flow_payments_service.PocketsFlowPaymentsService")
    payments_service = providers.Selector(
        lambda : PAYMENTS_PROVIDER,
        POCKETS_FLOW = pocketsflow_payments_service)


    dataset_service = providers.Factory("ifrs_metrics_engine.apps.dataset.dataset_service.DatasetService" ,cloud_storage_service=cloud_storage_service)

    webhooks_post_events_service = providers.Factory("api.webhooks.post_events_service.WebhooksPostEventsService",
                                                     workspace_member_service=workspace_member_service)

    billing_service = providers.Factory("billing.billing_service.BillingService")
    audit_service = providers.Factory("ifrs_metrics_engine.apps.audit.audit_service.AuditService")
    analysis_service = providers.Factory("ifrs_metrics_engine.apps.analysis.analysis_service.AnalysisService")

    account_service = providers.Factory("ifrs_metrics_engine.apps.users.account_service.AccountService"
                                        ,billing_service=billing_service)

    workspace_repository = providers.Factory(
        "ifrs_metrics_engine.apps.workspace.workspace_service.WorkspaceService",
        billing_service=billing_service)

    project_service = providers.Factory(
        "ifrs_metrics_engine.apps.project.project_service.ProjectService",
        workspace_service=workspace_repository,
        billing_service=billing_service,
    )

    user_service = providers.Factory(
        "ifrs_metrics_engine.apps.users.user_service.UserService",
        webhooks_post_events_service=webhooks_post_events_service,
        billing_service=billing_service,
    )

    pockets_flow_payments_service = providers.Factory("ifrs_metrics_engine.utils.payments.pockets_flow_payments_service.PocketsFlowPaymentsService" ,user_service=user_service)

    invitation_service = providers.Factory(
        "ifrs_metrics_engine.apps.invitation.invitation_service.InvitationService",
        email_service=email_service,
        project_service=project_service,
    )

def wire_container():
    Container()
