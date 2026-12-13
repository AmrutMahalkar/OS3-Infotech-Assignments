# L1-01: LangChain Groq Chatbot (GroqFlow Chat)

## 1. Project Title and Overview

**GroqFlow Chat (`L1-01-LangChain-Chatbot`)** is a modular, streaming AI chatbot web application built with **LangChain**, **Groq**, and **Streamlit**. It separates configuration, conversational chain orchestration, and logging inside `src/` from the Streamlit UI layer in `app.py`, making the core logic testable and easy to maintain.

*(Adapted from the MIT-licensed `langchain-groq-chatbot` project; original copyright attribution is preserved in [LICENSE](LICENSE).)*

## 2. Key Features

- **Token-by-Token Streaming**: Streams responses word-by-word in the chat UI using `stream_response()` with a live cursor indicator.
- **Multi-Turn Conversation Memory**: Maintains isolated per-tab conversation history using LangChain's `RunnableWithMessageHistory` and a bounded `TrimmedChatMessageHistory` (`MAX_HISTORY_MESSAGES = 20`).
- **Dynamic Groq Model Discovery**: Queries Groq's `/openai/v1/models` endpoint via `fetch_available_models()` when an API key is provided (filtering out non-chat models such as Whisper/guard models), with fallback to active defaults (`openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`).
- **Runtime Sidebar Controls**: Configure the Groq API key, model, temperature (`0.0`–`1.0`), max response tokens (`128`–`4096`), and system prompt directly in the UI.
- **Chat Management & Export**: Reset both UI messages and LangChain session history with **Clear Chat**, or download the conversation as JSON via **Export**.
- **Resilient Retries & Error Handling**: Retries transient Groq failures with exponential backoff (`tenacity`) and surfaces clear, status-specific `ChatbotError` messages instead of raw stack traces.
- **Optional LangSmith Tracing**: Automatically activates when `LANGCHAIN_TRACING_V2=true` is configured in the environment and shows a sidebar status indicator.

## 3. Technologies Used

- **Language**: Python 3.11+ (verified on Python 3.12.16)
- **Web UI**: Streamlit (`1.38.0`)
- **LLM Orchestration**: LangChain (`0.3.7`), `langchain-core` (`0.3.15`), `langchain-groq` (`0.2.1`)
- **Inference SDK & HTTP Client**: `groq` (`0.11.0`), `httpx` (`0.27.2`)
- **Configuration, Retries & Observability**: `python-dotenv` (`1.0.1`), `tenacity` (`>=8.5.0,<9.0.0`), `langsmith` (`0.1.147`)
- **Testing & Linting**: `pytest` (`8.3.3`), `ruff` (`0.7.1`)

## 4. Project Architecture / Folder Structure

```text
L1-01-LangChain-Chatbot/
├── app.py                   # Streamlit UI, sidebar settings, session state, chat loop
├── src/
│   ├── __init__.py
│   ├── config.py            # Environment loading (.env), model defaults, AppSettings validation
│   ├── chatbot.py           # LCEL chain, session memory, model discovery, retries & errors
│   └── logging_utils.py     # Structured stdout logger factory
├── tests/
│   ├── __init__.py
│   ├── test_config.py       # Unit tests for AppSettings validation
│   └── test_chatbot.py      # Unit tests for memory trimming, isolation, model filtering & errors
├── requirements.txt         # Runtime dependencies
├── requirements-dev.txt     # Runtime + dev dependencies (pytest, ruff)
├── .env.example             # Environment variable template with placeholder values
├── .gitignore               # Excludes .env, .venv, caches, and local secrets
├── LICENSE                  # MIT License with original author attribution
└── README.md                # Project documentation
```

## 5. Installation and Setup Instructions

1. **Prerequisites**:
   - Python 3.11 or newer
   - A Groq API key from [console.groq.com](https://console.groq.com)

2. **Navigate to the project directory and create a virtual environment**:
   ```bash
   cd Set-1/L1-01-LangChain-Chatbot
   python3 -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   # Or include test and lint tools:
   pip install -r requirements-dev.txt
   ```

4. **Configure environment variables (optional if entering the key in the sidebar)**:
   ```bash
   cp .env.example .env
   # Edit .env and set GROQ_API_KEY=your_actual_key_here
   ```

## 6. How to Run the Application

1. **Start the Streamlit server**:
   ```bash
   streamlit run app.py
   ```
2. Open the local URL printed in the terminal (by default `http://localhost:8501`).
3. If `GROQ_API_KEY` is not set in `.env`, paste your key into the **Groq API Key** input in the sidebar.
4. **Run tests and lint checks**:
   ```bash
   pytest -v
   ruff check .
   ```

## 7. Sample Chatbot Interaction

```text
User: What is Machine Learning?
Assistant: Machine Learning is a branch of artificial intelligence where algorithms learn
patterns from data to make predictions or decisions without being explicitly programmed
for every rule...

User: Give me one real-world example of what you just explained.
Assistant: A common example is email spam filtering: a model is trained on thousands of
labeled spam and non-spam emails so it can automatically classify incoming messages.
```

In Turn 2, the assistant resolves *"what you just explained"* from the session's conversation history without the user repeating the topic.

## 8. Implementation Details

- **LangChain (`src/chatbot.py`)**: `build_chain()` constructs an LCEL runnable pipeline (`ChatPromptTemplate | ChatGroq | StrOutputParser`) wrapped in `RunnableWithMessageHistory`. `stream_response()` yields chunks for the Streamlit UI, while `get_response()` provides a non-streaming variant with `tenacity` exponential-backoff retries on transient errors (`APIConnectionError`, `APITimeoutError`, `RateLimitError`, `InternalServerError`).
- **Prompt Templates (`src/chatbot.py`)**: `ChatPromptTemplate.from_messages` combines `("system", "{system_prompt}")`, `MessagesPlaceholder(variable_name="history")`, and `("user", "{question}")`.
- **Conversation Memory (`src/chatbot.py`, `app.py`)**: Each browser tab generates a UUID `st.session_state.session_id`. `get_session_history()` maps each ID in `_SESSION_HISTORY_STORE` to a `TrimmedChatMessageHistory` instance (subclass of `InMemoryChatMessageHistory`) that retains only the most recent `MAX_HISTORY_MESSAGES` (`20`) messages. `clear_session_history()` resets memory when **Clear Chat** is clicked.
- **Error Handling (`src/config.py`, `src/chatbot.py`)**: `AppSettings.is_valid()` validates the API key, allowed model name, and temperature (`0.0`–`1.0`) before calling Groq. Any API exceptions are logged server-side and converted by `_friendly_error_message()` into a `ChatbotError` covering `401` (invalid key), `403` (permission denied), `404` (deprecated/unavailable model), `400` (invalid request), `429` (rate limit), timeouts, connection errors, and `5xx` service errors.
