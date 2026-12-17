from django.http import JsonResponse
from django.urls import include ,path
from rest_framework import status
from rest_framework.decorators import api_view

from api.webhooks.clerk_webhooks import webhooks_handler
from api.webhooks.pockets_flow_webhook import handle_pockets_flow_webhook
from billing.views import confirm_payment, billing_history, billing_detail, active_subscription_status, \
    get_payment_details
from boot_infrastructure.auth.views import logout
from ifrs_metrics_engine.apps.dataset_workflow import dataset_workflow
from ifrs_metrics_engine.apps.dataset.views import upload_project_file, update_project_file, view_document
from ifrs_metrics_engine.apps.dataset_workflow.views import dataset_workflow_template
from ifrs_metrics_engine.apps.invitation.views import invitations, confirm_invitation
from ifrs_metrics_engine.apps.project.views import projects_template, projects_view, get_workspace_projects, \
    ifrs_standard_formatting_template, view_project
from ifrs_metrics_engine.apps.audit.views import user_session_audits
from ifrs_metrics_engine.apps.users.views import user_root_view, client_subscription_status, user_account_details
from ifrs_metrics_engine.apps.workspace.views import workspaces_route, get_workspace_members


@api_view(['GET'])
def api_root(request):
    message = {
        'version': '1.0',
        'copyright':'IFRS Metrics Engine'
    }
    return JsonResponse(message ,safe=False ,status=status.HTTP_200_OK)

urlpatterns = [
    path("" ,api_root ,name = "root"),
    path("account/",user_account_details ,name = "User Account Details From a Subscription Point of View"),
    path("users/" ,user_root_view ,name ="CRUD Users"),
    path("users/subscription/status" ,client_subscription_status ,name ="Client Subscription Status"),
    path("users/session-audits" ,user_session_audits ,name ="User Session Audits"),
    path("workspace/" ,workspaces_route ,name ="CRUD Workspaces"),
    path("workspace/<str:workspace_id>/members" ,get_workspace_members ,name ="Get Workspace Members"),
    path("workspace/<str:workspace_id>/projects" ,get_workspace_projects ,name ="Get Workspace Projects"),
    path("invitation/" ,invitations ,name ="CRUD Invitations"),
    path("confirm_invitation" ,confirm_invitation ,name ="Confirm Invitations"),
    path("datasets/upload" , upload_project_file ,name = "Upload project files"),
    path("datasets/" , update_project_file ,name = "Update project files"),
    path("datasets/view_document/<str:document_id>" , view_document ,name = "View Document File"),
    path("dataset_workflow/" , dataset_workflow ,name = "Dataset Run Processes"),
    path("dataset_workflow/template" , dataset_workflow_template ,name = "Dataset Workflow Template"),
    path("auth/logout" , logout ,name = "Logout Handler function"),
    path("webhooks" ,webhooks_handler ,name = "Webhooks Handler Mainly From Clerk"),
    path("billing/confirm-payment/<str:reference_id>" ,confirm_payment ,name = "Confirm Payments and Subscriptions"),
    path("billing/history" ,billing_history ,name = "Client Billing History"),
    path("billing/history/<str:invoice_id>" ,billing_detail ,name = "Client Billing Detail"),
    path("billing/subscription/status" ,active_subscription_status ,name = "Active Subscription Status"),
    path("billing/webhooks" ,handle_pockets_flow_webhook ,name = "Handle Pockets Flow Webhooks"),
    path("billing/payments/<str:payment_intent_id>" ,get_payment_details ,name = "Get Payment Details"),
    path("projects" ,projects_view ,name = "Projects Root View"),
    path("projects/template" ,projects_template  ,name="Get Projects Template"),
    path("projects/<int:project_id>" ,view_project ,name="View Project"),
    path("projects/<str:ifrs_standard>/formatting-template" ,ifrs_standard_formatting_template  ,name="IFRS Standard Formatting Template"),
]
