from services.llm import LLMService


class DatasetAnalyzer:

    def __init__(self):
        self.llm = LLMService()

    def analyze(self, profile, user_query):

        prompt = f"""
You are an expert Senior Data Scientist.

The user uploaded a dataset.

Dataset Profile:
{profile}

User Request:
{user_query}

Answer ONLY the user's request.

Rules:

- If user asks for missing values, answer only about missing values.
- If user asks for preprocessing, suggest preprocessing steps.
- If user asks for ML algorithms, recommend suitable algorithms with reasons.
- If user asks for statistics, explain important statistics.
- If user asks for correlations, explain possible relationships.
- If user asks for feature engineering, provide feature engineering ideas.
- If user asks to analyze the dataset, generate a complete professional report.

Keep the answer professional, structured and concise.
"""

        return self.llm.generate(prompt)