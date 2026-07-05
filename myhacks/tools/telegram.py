from __future__ import annotations

from typing import Any

from myhacks.models.action import ActionRequest
from myhacks.tools.base import ApprovalToken, Tool


class TelegramTool(Tool):
    name = "TelegramTool"

    def run(self, action: ActionRequest, approval: ApprovalToken | None = None) -> dict[str, Any]:
        self.check(action, approval)
        return {"mode": "mock-notification", "sent": approval is not None, "payload": action.payload}
