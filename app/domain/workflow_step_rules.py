from app.models.workflow_step import WorkflowStepStatus

ALLOWED_TRANSITIONS = {
    WorkflowStepStatus.PENDING: {WorkflowStepStatus.RUNNING},
    WorkflowStepStatus.RUNNING: {
        WorkflowStepStatus.COMPLETED,
        WorkflowStepStatus.FAILED,
    },
    WorkflowStepStatus.COMPLETED: set(),
    WorkflowStepStatus.FAILED: set(),
}