from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.api.deps import enforce_rate_limit, get_current_user
from app.db.session import get_db
from app.models.models import AgentTask, AgentTaskStep, TaskStatus, User
from app.schemas.agent import AgentTaskOut, AgentTaskRequest, AgentTaskStepOut
from app.services.agent_service import enqueue_agent_task, get_task_for_user
from app.services.audit_service import log_audit_event
from app.services.budget_service import enforce_agent_budget

router = APIRouter(dependencies=[Depends(enforce_rate_limit)])


@router.post("/tasks", response_model=AgentTaskOut)
def create_task(payload: AgentTaskRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    enforce_agent_budget(db, user.id)

    task = AgentTask(user_id=user.id, project_id=payload.project_id, goal=payload.goal, agent_plan=payload.agent_plan, constraints=payload.constraints, status=TaskStatus.queued.value)
    db.add(task)
    db.commit()
    db.refresh(task)
    enqueue_agent_task(task.id)
    log_audit_event(db, user.id, "agent.task.create", {"task_id": task.id, "project_id": task.project_id})
    db.commit()
    return AgentTaskOut(task_id=task.id, status=task.status, steps=[], final_output=None, error=None, created_at=task.created_at)


@router.get("/tasks/{task_id}", response_model=AgentTaskOut)
def get_task(task_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = get_task_for_user(db, user.id, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    steps = db.scalars(select(AgentTaskStep).where(AgentTaskStep.task_id == task.id)).all()
    final_step = next((step for step in steps if step.agent == "final_output"), None)
    visible_steps = [step for step in steps if step.agent != "final_output"]
    return AgentTaskOut(task_id=task.id, status=task.status, steps=[AgentTaskStepOut(agent=s.agent, status=s.status, output_ref=s.output_ref) for s in visible_steps], final_output=final_step.output_ref if final_step else None, error=task.error, created_at=task.created_at)


@router.post("/tasks/{task_id}/cancel")
def cancel_task(task_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.scalar(select(AgentTask).where(and_(AgentTask.id == task_id, AgentTask.user_id == user.id)))
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status in {TaskStatus.completed.value, TaskStatus.failed.value}:
        return {"ok": True, "status": task.status}
    task.status = TaskStatus.canceled.value
    task.updated_at = datetime.now(UTC)
    log_audit_event(db, user.id, "agent.task.cancel", {"task_id": task.id})
    db.commit()
    return {"ok": True, "status": task.status}