# AI Code Assistant

A multi-agent AI-powered code assistant that uses 4 specialized agents to research, generate, debug, and optimize Python code. Built with FastAPI, Streamlit, and Ollama.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-green)
![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-red)
![Ollama](https://img.shields.io/badge/Ollama-LLaMA%203-orange)

---

## Architecture

```
                        +-----------------------+
                        |   Streamlit Frontend  |
                        |   (localhost:8501)     |
                        +-----------+-----------+
                                    |
                            HTTP / SSE Stream
                                    |
                        +-----------v-----------+
                        |   FastAPI Backend     |
                        |   (localhost:8000)     |
                        +-----------+-----------+
                                    |
               +--------------------+--------------------+
               |                    |                    |
     +---------v---------+ +-------v--------+ +---------v---------+
     | /generate/stream  | | /generate      | | /execute          |
     | (SSE streaming)   | | (batch)        | | (code sandbox)    |
     +--------+----------+ +-------+--------+ +---------+---------+
              |                     |                    |
              v                     v                    v
     +------------------------------------------+  +-----------+
     |         4-Agent Pipeline                  |  | Subprocess|
     |                                           |  | Sandbox   |
     |  Research --> Code --> Debug --> Review    |  +-----------+
     |     |          |        |          |      |
     |     +----------+--------+----------+      |
     |                |                          |
     +----------------v--------------------------+
                      |
              +-------v-------+
              |    Ollama     |
              |  LLaMA 3 8B  |
              | (localhost:   |
              |    11434)     |
              +---------------+
```

## Agent Pipeline

| Agent | Role | Input | Output |
|-------|------|-------|--------|
| **Research Agent** | Analyzes requirements and plans the approach | User query + conversation context | Detailed explanation of the solution |
| **Code Agent** | Generates initial Python implementation | Research output | Working Python code |
| **Debug Agent** | Finds and fixes bugs, handles edge cases | Code output | Bug-fixed code with explanations |
| **Review Agent** | Optimizes for readability and performance | Debug output | Final clean, optimized code |

Each agent passes its output to the next. If any agent fails, the pipeline continues with the last successful output (fallback mechanism).

## Features

- **Real-time streaming** - See each agent's progress live (working/done/failed with timing)
- **Conversation context** - Follow-up questions reference previous exchanges ("add error handling to that")
- **Code execution sandbox** - Run generated code directly in the browser with output display
- **Agent retry & fallback** - Automatic retries on timeout/errors; graceful degradation if an agent fails
- **Multi-chat support** - Create, switch between, and delete multiple conversations
- **Auto-save** - Chat history persisted to disk after every response
- **Themed UI** - Lavender/purple Streamlit interface with custom-styled code blocks

## Project Structure

```
ai-code-assistant/
├── backend/
│   ├── main.py                  # FastAPI server with 3 endpoints
│   ├── agents/
│   │   ├── main_agent.py        # Pipeline orchestrator (batch + streaming)
│   │   ├── research_agent.py    # Requirement analysis agent
│   │   ├── code_agent.py        # Code generation agent
│   │   ├── debug_agent.py       # Bug detection & fixing agent
│   │   └── review_agent.py      # Code optimization agent
│   ├── utils/
│   │   ├── llm.py               # Ollama API wrapper with retry logic
│   │   └── sandbox.py           # Safe code execution (subprocess + timeout)
│   └── test_llm.py              # LLM connectivity test
├── frontend/
│   ├── app.py                   # Streamlit chat UI
│   └── chats/                   # Saved conversation history (JSON)
├── venv/                        # Python virtual environment
└── README.md
```

## Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Backend API | **FastAPI** | REST + Server-Sent Events (SSE) streaming |
| Frontend | **Streamlit** | Interactive chat UI |
| LLM | **Ollama** (LLaMA 3 8B) | Local AI model inference |
| Code Execution | **subprocess** | Sandboxed Python execution with timeout |
| Data Storage | **JSON files** | Persistent chat history |

## Prerequisites

- **Python 3.10+**
- **Ollama** installed and running ([ollama.com](https://ollama.com))
- **LLaMA 3** model pulled:
  ```bash
  ollama pull llama3:instruct
  ```

## Installation

1. **Clone the repository**
   ```bash
   git clone <repo-url>
   cd ai-code-assistant
   ```

2. **Create virtual environment and install dependencies**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install fastapi uvicorn streamlit requests pydantic
   ```

3. **Start Ollama**
   ```bash
   ollama serve
   ```

4. **Start the backend** (Terminal 1)
   ```bash
   cd backend
   uvicorn main:app --reload
   ```

5. **Start the frontend** (Terminal 2)
   ```bash
   cd frontend
   streamlit run app.py
   ```

6. **Open the app** at [http://localhost:8501](http://localhost:8501)

## API Endpoints

### `POST /generate`
Batch endpoint - runs all 4 agents and returns the complete response.

**Request:**
```json
{
  "query": "write a function to check if a number is prime",
  "history": []
}
```

**Response:**
```json
{
  "research": "To check if a number is prime...",
  "code": "def is_prime(n): ...",
  "final_code": "def is_prime(n): ..."
}
```

### `POST /generate/stream`
Streaming endpoint - returns Server-Sent Events as each agent completes.

**Request:** Same as `/generate`

**Response (SSE):**
```
{"agent": "research", "name": "Research Agent", "status": "done", "result": "...", "time": 3.2}
{"agent": "code", "name": "Code Agent", "status": "done", "result": "...", "time": 5.1}
{"agent": "debug", "name": "Debug Agent", "status": "done", "result": "...", "time": 4.8}
{"agent": "final_code", "name": "Review Agent", "status": "done", "result": "...", "time": 3.9}
```

### `POST /execute`
Runs Python code in a sandboxed subprocess.

**Request:**
```json
{
  "code": "print('Hello, World!')"
}
```

**Response:**
```json
{
  "stdout": "Hello, World!\n",
  "stderr": "",
  "returncode": 0
}
```

## How It Works

1. User types a coding task (e.g., "write a function to reverse a linked list")
2. Frontend sends the query + conversation history to `/generate/stream`
3. **Research Agent** analyzes the problem and explains the approach
4. **Code Agent** generates Python code based on the research
5. **Debug Agent** reviews for bugs and edge cases, fixes issues
6. **Review Agent** optimizes the code for readability and performance
7. Results stream back to the frontend in real-time, showing each agent's progress
8. User can **Run Code** to execute the final output in a sandbox
9. User can ask follow-up questions with full conversation context

## Configuration

| Setting | Default | Location |
|---------|---------|----------|
| Ollama model | `llama3:instruct` | `backend/utils/llm.py` |
| LLM timeout | 300s | `backend/utils/llm.py` |
| Max retries | 2 | `backend/utils/llm.py` |
| Code execution timeout | 10s | `backend/utils/sandbox.py` |
| Context history length | Last 6 messages | `frontend/app.py` |
| Backend URL | `http://127.0.0.1:8000` | `frontend/app.py` |

## Performance Notes

- **GPU recommended** - LLaMA 3 8B runs significantly faster with GPU acceleration
- **CPU mode** - Works but each agent takes ~1-2 minutes (~5-8 min total per query)
- **Smaller models** - For faster CPU inference, try `llama3.2:1b` or `phi3:mini` (update model name in `llm.py`)
