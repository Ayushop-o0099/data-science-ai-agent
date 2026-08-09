import os
import streamlit as st

from agent.memory import ConversationMemory
from services.dataset_service import DatasetService
from services.dataset_cache import DatasetCache

def render_sidebar():

    memory = ConversationMemory()

    with st.sidebar:

        st.header("⚙️ Controls")

        st.divider()

        # ---------------------------------------
        # New Chat
        # ---------------------------------------

        if st.button(
            "➕ New Chat",
            use_container_width=True
        ):

            new_session = memory.create_new_session()

            st.session_state.session_id = new_session
            st.session_state.messages = []
            st.session_state.file_path = None

            st.rerun()

        st.divider()

        # ---------------------------------------
        # Chat History
        # ---------------------------------------

        st.subheader("💬 Chats")

        sessions = memory.list_sessions()

        for chat in sessions:

            col1, col2 = st.columns([6, 1])

            # -----------------------------
            # Open Chat
            # -----------------------------

            with col1:

                if st.button(
                    chat["title"],
                    key=f"chat_{chat['session_id']}",
                    use_container_width=True
                ):

                    st.session_state.session_id = chat["session_id"]

                    st.session_state.messages = memory.get_history(
                        chat["session_id"]
                    )

                    # Restore dataset
                    st.session_state.file_path = memory.get_dataset(
                        chat["session_id"]
                    )

                    st.rerun()

            # -----------------------------
            # Delete Chat
            # -----------------------------

            with col2:

                if st.button(
                    "🗑",
                    key=f"delete_{chat['session_id']}"
                ):

                    memory.delete_session(
                        chat["session_id"]
                    )

                    sessions = memory.list_sessions()

                    if len(sessions) == 0:

                        new_session = memory.create_new_session()

                        st.session_state.session_id = new_session
                        st.session_state.messages = []
                        st.session_state.file_path = None

                    else:

                        session = sessions[0]["session_id"]

                        st.session_state.session_id = session

                        st.session_state.messages = memory.get_history(
                            session
                        )

                        st.session_state.file_path = memory.get_dataset(
                            session
                        )

                    st.rerun()

        st.divider()

        # ---------------------------------------
        # Dataset Upload
        # ---------------------------------------

        st.subheader("📂 Dataset")

        uploaded = st.file_uploader(
            "Upload CSV",
            type=["csv"]
        )

        if uploaded:

            upload_dir = "storage/uploads"

            os.makedirs(
                upload_dir,
                exist_ok=True
            )

            file_path = os.path.join(
                upload_dir,
                uploaded.name
            )

            with open(
                file_path,
                "wb"
            ) as f:

                f.write(
                    uploaded.getbuffer()
                )

            st.session_state.file_path = file_path

            # Save dataset with session
            memory.set_dataset(
                st.session_state.session_id,
                file_path
            )

            dataset_service = DatasetService()
            cache = DatasetCache()
            
            profile = dataset_service.profile_dataset(file_path)
            
            cache.save(
                st.session_state.session_id,
                "profile",
                profile
            )
            
            st.success("Dataset uploaded successfully!")
            st.info(
                f"""
            Rows: {profile['rows']}

            Columns: {profile['columns']}

            Missing Values: {sum(profile['missing_values'].values())}

            Duplicates: {profile['duplicates']}
            """
            )