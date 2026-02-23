from datetime import UTC, datetime

from redis import Redis
from rq import Queue
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import db_session
from app.models.models import AgentTask, AgentTaskStep, TaskStatus
from app.providers.factory import get_llm_provider


def enqueue_agent_task(task_id: str) -> None:
    try:
        redis = Redis.from_url(settings.redis_url)
        queue = Queue("agent-tasks", connection=redis)
        queue.enqueue("app.tasks.worker.process_agent_task", task_id)
    except Exception:
        process_agent_task(task_id)


def process_agent_task(task_id: str) -> None:
    db = db_session()
    provider = get_llm_provider()
    try:
        task = db.scalar(select(AgentTask).where(AgentTask.id == task_id))
        if not task or task.status == TaskStatus.canceled.value:
            return
        task.status = TaskStatus.running.value
        task.updated_at = datetime.now(UTC)
        db.commit()

        running_output = task.goal
        for agent in task.agent_plan:
            step = AgentTaskStep(task_id=task.id, agent=agent, status="running", output_ref=None)
            db.add(step)
            db.flush()

            prompt = (
                f"You are the {agent} agent.\n"
                f"Task goal: {task.goal}\n"
                f"Constraints: {task.constraints}\n"
                f"Current draft: {running_output}\n"
                "Produce next concise output."
            )
            result = provider.generate([{"role": "user", "content": prompt}])
            running_output = result.content
            step.status = "completed"
            step.output_ref = running_output[:1000]
            db.commit()

        task.status = TaskStatus.completed.value
        task.error = None
        task.updated_at = datetime.now(UTC)
        db.add(AgentTaskStep(task_id=task.id, agent="final_output", status="completed", output_ref=running_output[:5000]))
        db.commit()
    except Exception as exc:
        task = db.scalar(select(AgentTask).where(AgentTask.id == task_id))
        if task:
            task.status = TaskStatus.failed.value
            task.error = str(exc)
            task.updated_at = datetime.now(UTC)
            db.commit()
    finally:
        db.close()


def get_task_for_user(db: Session, user_id: str, task_id: str) -> AgentTask | None:
    return db.scalar(select(AgentTask).where(and_(AgentTask.id == task_id, AgentTask.user_id == user_id)))
