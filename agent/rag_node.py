from rag.retriever import RAGRetriever


class RAGNode:


    def __init__(self):

        self.retriever = RAGRetriever()



    def execute(self,state):

        query = state.user_input


        docs = self.retriever.search(
            query
        )


        context = "\n".join(
            [
                doc.page_content
                for doc in docs
            ]
        )


        state.tool_outputs[
            "context"
        ] = context


        return state