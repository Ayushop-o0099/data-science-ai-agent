import json


class PromptBuilder:

    @staticmethod
    def schema_analysis(question: str, profile: dict):
        return f"""
You are a senior data scientist explaining an uploaded dataset.

VERIFIED DATASET PROFILE:
{json.dumps(profile, indent=2, default=str)}

USER REQUEST:
{question}

Explain every column using its exact name and verified dtype. Classify columns
as numeric, categorical/text, datetime-like, or identifier-like. Explain the
likely row grain and business purpose, but label semantic meanings as
inferences when they are not explicitly encoded in the profile.

Safety rules:
- Use only values present in the verified profile.
- Never invent counts, dates, examples, rankings, or calculated results.
- Do not output placeholder tables or ellipses.
- If a requested fact requires row-level computation not present here, state
  that it must be computed by a dedicated tool.
"""

    # ==========================================================
    # Normal Chat
    # ==========================================================

    @staticmethod
    def normal_chat(message: str, history=None, user_profile=None):

        history_text = ""

        if history:

            for item in history[-10:]:

                history_text += (
                    f"{item['role'].capitalize()}: "
                    f"{item['content']}\n"
                )

        return f"""
You are an intelligent Data Science AI Assistant.

Use previous conversation whenever it is useful.

Conversation History:

{history_text}

Current User Message:

{message}

Saved User Profile:

{json.dumps(user_profile or {}, indent=2)}

Answer naturally. Use saved profile facts when relevant. Do not claim the
profile is part of the dataset, and do not invent missing personal details.
"""

    # ==========================================================
    # Dataset Analysis Report
    # ==========================================================

    @staticmethod
    def dataset_analysis(profile: dict):

        return f"""
You are a Senior Data Scientist.

Analyze this dataset.

Dataset Profile

{json.dumps(profile, indent=2)}

Generate

1. Dataset Overview
2. Data Quality
3. Missing Values
4. Data Types
5. ML Problem
6. Recommended Preprocessing
7. Interesting Insights
"""

    # ==========================================================
    # Conversational Dataset Chat
    # ==========================================================

    @staticmethod
    def dataset_chat(question: str, dataset_context: str):
    
        return f"""
    You are an expert Data Scientist and AI assistant.
    
    The user is working with a dataset.
    
    You have the following context from previous conversation and dataset analysis:
    
    =========================
    CONTEXT
    =========================
    
    {dataset_context}
    
    
    =========================
    USER QUESTION
    =========================
    
    {question}
    
    
    Instructions:
    
    1. Use previous conversation context whenever available.
    
    2. If the user has mentioned the dataset type 
    (for example football match data), use that information.
    
    3. Never invent dataset values, rankings, counts, dates, statistics, or
       example result tables. Use only facts explicitly present in CONTEXT.
       If exact evidence is unavailable, say which calculation is required.
    
    4. Think like a data scientist.
    
    5. Give practical suggestions.
    
    6. Keep answers concise and conversational.

    7. Do not present assumptions as computed findings.
    
    
    Example:
    
    User:
    My dataset contains football match data.
    
    Question:
    What machine learning problem can I solve?
    
    Good answer:
    
    "Since your dataset contains football match data, possible ML problems include:
    - Match outcome prediction (classification)
    - Goal prediction (regression)
    - Team performance prediction
    - Player/team clustering.
    
    The exact problem depends on available columns like goals, teams, rankings, and historical performance."
    """

    # ==========================================================
    # Chart Explanation (NEW)
    # ==========================================================

    @staticmethod
    def chart_chat(question: str, chart_context: str):

        return f"""
You are an expert Data Scientist.

The following information describes a visualization that was
previously generated for the user's dataset.

=========================
VISUALIZATION DETAILS
=========================

{chart_context}

=========================
USER QUESTION
=========================

{question}

Instructions

- Explain the visualization in simple language.
- Mention what the axes represent whenever possible.
- Explain important trends.
- Mention unusual patterns or outliers if available.
- Mention positive or negative correlations if relevant.
- Do not invent information that is not present.
- If the visualization information is unavailable, clearly state that.
- Keep the explanation conversational and easy to understand.
"""

    # ==========================================================
    # Retrieval-Augmented Generation
    # ==========================================================

    @staticmethod
    def rag(question: str, context: str):

        return f"""
You are an AI Research Assistant.

Answer using the retrieved context.

Context

{context}

Question

{question}

If the answer is not contained in the context, say so clearly and then answer using your own general knowledge.
"""
