from __future__ import annotations

from myhacks.models.task import TaskRecord
from myhacks.services.planning_service import PlanningService


def test_housing_task_plan_and_execute_dry_run(conn, memory, tasks):
    task = tasks.create(
        TaskRecord(
            title="Find a 6-month rental in Demo City",
            area="home",
            goal="Find real options in Demo City",
        )
    )
    service = PlanningService(conn, memory, tasks)
    plan = service.create_plan(task.id)
    assert "housing_search" in plan.required_skills
    result = service.execute(task.id, dry_run=True)
    assert result["dry_run"] is True
    assert tasks.get(task.id).approval_required is True
