from agent.memory import ConversationMemory


class MemoryService:
    """
    Service layer for conversation memory.
    """

    def __init__(self):

        self.memory = ConversationMemory()

    def create_session(self, session_id: str):

        self.memory.create_session(session_id)

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str
    ):

        self.memory.add_message(
            session_id,
            role,
            content
        )

    def get_history(
        self,
        session_id: str
    ):

        return self.memory.get_history(
            session_id
        )