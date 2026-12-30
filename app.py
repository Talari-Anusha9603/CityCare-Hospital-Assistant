import streamlit as st

from chatbot import HospitalChatbot


# ---------------------------------------
# 1. Streamlit configuration
# ---------------------------------------

st.set_page_config(
    page_title="CityCare Hospital Chatbot",
    page_icon="🏥",
    layout="centered"
)


# ---------------------------------------
# 2. Initialize session state
# ---------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# ---------------------------------------
# 3. Load chatbot
# ---------------------------------------

@st.cache_resource
def load_chatbot():
    return HospitalChatbot()


# ---------------------------------------
# 4. Page heading
# ---------------------------------------

st.title("🏥 CityCare Hospital")

st.caption("Hospital Information Assistant")

# st.info(
#     "Ask about hospital doctors, departments, "
#     "laboratory tests and OPD timings."
# )
# st.warning(
#     "CityCare is a fictional demonstration hospital. "
#     "Its contact details and booking services are not real."
# )

# ---------------------------------------
# 5. Initialize chatbot
# ---------------------------------------

try:

    bot = load_chatbot()

    st.sidebar.info("MCP server: connection checked when you send a message")

except Exception as error:

    st.error(f"Unable to initialize chatbot: {error}")

    st.stop()


# ---------------------------------------
# 6. Sidebar
# ---------------------------------------

st.sidebar.title("About")

st.sidebar.write(
    "CityCare Hospital Information Assistant"
)

st.sidebar.caption(
    "This chatbot provides general hospital information only. "
    "It cannot diagnose conditions, prescribe medicines "
    "or interpret personal laboratory reports."
)

st.sidebar.divider()

st.sidebar.subheader("Example questions")


examples = [
    "Who is the cardiologist?",
    "Which departments are available?",
    "What are the OPD timings?",
    "Search for CBC laboratory test",
    "Who is the general physician?",
    "Tell me about Dr. Manjunath Hebbalkar",
    "Which doctors are available in Neurology?"
]


for question in examples:

    if st.sidebar.button(
        question,
        use_container_width=True
    ):

        st.session_state.pending_question = question


if st.sidebar.button(
    "Clear conversation",
    use_container_width=True
):

    st.session_state.messages = []

    st.session_state.pending_question = None

    st.rerun()


# ---------------------------------------
# 7. Display conversation
# ---------------------------------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# ---------------------------------------
# 8. User input
# ---------------------------------------

question = st.chat_input(
    "Ask your hospital-related question..."
)


if st.session_state.pending_question:

    question = st.session_state.pending_question

    st.session_state.pending_question = None


# ---------------------------------------
# 9. Generate chatbot response
# ---------------------------------------

if question:

    # Prepare previous conversation history.
    history = [
        {
            "role": message["role"],
            "content": message["content"]
        }
        for message in st.session_state.messages[-8:]
    ]

    # Display user question.
    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    # Generate response.
    with st.chat_message("assistant"):

        with st.spinner("Searching hospital information..."):

            answer = bot.ask(
                question,
                history=history
            )

        st.markdown(answer)

    # Save response.
    st.session_state.messages.append({
        "role": "assistant",
        "content": answer
    })