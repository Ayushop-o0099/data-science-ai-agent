import os
import base64

from dotenv import load_dotenv
from groq import Groq
from services.config import config

load_dotenv()


class VisionService:

    def __init__(self):

        self.client = Groq(
            api_key=os.getenv("GROQ_API_KEY")
        )

        self.model = config.GROQ_VISION_MODEL

    # --------------------------------------------------
    # Public API
    # --------------------------------------------------

    def analyze(
        self,
        image_path: str,
        question: str,
        context: str = ""
    ) -> str:

        return self.analyze_chart(
            image_path=image_path,
            question=question,
            context=context
        )
    # --------------------------------------------------
    # Helpers
    # --------------------------------------------------

    def _encode_image(self, image_path: str):

        with open(image_path, "rb") as f:

            return base64.b64encode(
                f.read()
            ).decode("utf-8")

    # --------------------------------------------------
    # Chart Analysis
    # --------------------------------------------------

    def analyze_chart(
        self,
        image_path: str,
        question: str,
        context: str = ""
    ) -> str:

        if not os.path.exists(image_path):

            return (
                "No chart was found. "
                "Please generate a visualization first."
            )

        image = self._encode_image(
            image_path
        )

        prompt = f"""
You are a Senior Data Scientist and Machine Learning Expert.

You have TWO sources of information.

==================================================
DATASET CONTEXT
==================================================

{context}

==================================================
USER QUESTION
==================================================

{question}

==================================================
YOUR TASK
==================================================

Analyze BOTH

1. the dataset context

2. the chart image

Use the dataset context whenever it provides
column names,
statistics,
missing values,
AutoML recommendations,
or chart metadata.

Use the chart image to verify patterns,
distribution,
outliers,
trends,
skewness,
class imbalance,
and visualization quality.

Do NOT ignore either source.

If the dataset context contains information,
prefer it over guessing.

Explain naturally like ChatGPT.

If appropriate include

• Chart type
• Variables
• Axes
• Distribution
• Peaks
• Skewness
• Outliers
• Trends
• Class imbalance
• Business insights
• Machine learning insights
• Data quality
• Recommended preprocessing

Never say you cannot see the chart.

Never mention you are an AI.

If something is not visible in either the chart or context,
say that it cannot be determined.
"""

        response = self.client.chat.completions.create(

            model=self.model,

            temperature=0.2,

            messages=[

                {
                    "role": "user",

                    "content": [

                        {
                            "type": "text",
                            "text": prompt
                        },

                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image}"
                            }
                        }

                    ]

                }

            ]

        )

        return response.choices[0].message.content
