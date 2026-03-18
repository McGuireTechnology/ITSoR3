from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from itsor.api.deps import CurrentUser as User, get_current_user

router = APIRouter(tags=["tasks"])

_TASK_STORE: dict[str, str] = {}


class TaskStatusResponse(BaseModel):
	id: str
	status: str


@router.post("/tasks", response_model=TaskStatusResponse, status_code=status.HTTP_202_ACCEPTED)
def create_task(_: User = Depends(get_current_user)) -> TaskStatusResponse:
	task_id = f"task_{uuid4().hex[:10]}"
	_TASK_STORE[task_id] = "running"
	return TaskStatusResponse(id=task_id, status="running")


@router.get("/tasks/{task_id}", response_model=TaskStatusResponse)
def get_task(task_id: str, _: User = Depends(get_current_user)) -> TaskStatusResponse:
	task_status = _TASK_STORE.get(task_id)
	if not task_status:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
	return TaskStatusResponse(id=task_id, status=task_status)


def task_count() -> int:
	return len(_TASK_STORE)


__all__ = ["router", "task_count"]
