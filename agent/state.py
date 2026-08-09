from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class AgentState:


    session_id: str


    user_input: str = ""


    chat_history: List[Dict[str, Any]] = field(
        default_factory=list
    )


    current_action: str = ""


    execution_plan: List[Dict[str, Any]] = field(
        default_factory=list
    )


    tool_outputs: Dict[str, Any] = field(
        default_factory=dict
    )


    metadata: Dict[str, Any] = field(
        default_factory=dict
    )


    final_response: str = ""