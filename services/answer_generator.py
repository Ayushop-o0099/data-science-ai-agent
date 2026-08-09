from services.llm import LLMService


class AnswerGenerator:

    def __init__(self):

        self.llm = LLMService()


    def generate(
        self,
        title,
        data
    ):

        prompt = f"""
You are a senior data scientist.

Convert the following technical report into a
simple ChatGPT-style explanation.

Report Type:
{title}

Data:

{data}


Rules:

- Explain important findings.
- Give recommendations.
- Mention possible ML impact.
- Do not invent information.
- Keep it concise.
"""


        return self.llm.generate(prompt)