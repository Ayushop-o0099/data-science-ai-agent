import json


class HybridContextBuilder:

    @staticmethod
    def build(
        cache_data: dict = None,
        chat_history: list = None
    ) -> str:


        sections = []


        # =================================================
        # Dataset Cache Context
        # =================================================

        if cache_data:

            order = [

                ("profile", "DATASET PROFILE"),

                ("statistics", "STATISTICS"),

                ("missing_values", "MISSING VALUES"),

                ("correlation", "CORRELATION"),

                ("quality", "DATA QUALITY"),

                ("automl", "AUTOML RECOMMENDATION"),

                ("chart_metadata", "CHART METADATA"),

            ]


            for key, title in order:

                value = cache_data.get(key)


                if value is None:
                    continue


                sections.append(
                    f"""
        ==============================
        {title}
        ==============================
        
        {json.dumps(
            value,
            indent=2,
            default=str
        )}
        """
                        )


        # =================================================
        # Conversation Memory Context
        # =================================================

        if chat_history:

            conversation = ""


            for message in chat_history[-10:]:

                conversation += (
                    f"{message['role'].upper()}: "
                    f"{message['content']}\n"
                )


            sections.append(
                f"""
            ==============================
            PREVIOUS CONVERSATION
            ==============================

            {conversation}
            """
                        )


        # =================================================
        # Empty Context
        # =================================================

        if not sections:

            return "No dataset context available."


        return "\n".join(sections)