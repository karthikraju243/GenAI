from redis import Redis
from rq import Connection, Worker

from app.core.config import settings
from app.services.agent_service import process_agent_task


def run_worker() -> None:
    redis = Redis.from_url(settings.redis_url)
    with Connection(redis):
        worker = Worker(queues=["agent-tasks"])
        worker.work()


__all__ = ["process_agent_task", "run_worker"]
