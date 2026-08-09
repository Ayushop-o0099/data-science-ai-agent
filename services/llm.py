from langchain_groq import ChatGroq
from services.config import config


class LLMService:
    def __init__(self):
        self.llm = ChatGroq(
            model=config.GROQ_MODEL,
            temperature=0.2,
            api_key=config.GROQ_API_KEY,
        )

    def generate(self, prompt: str) -> str:
        response = self.llm.invoke(prompt)

        if hasattr(response, "content"):
            return response.content

        return str(response)
