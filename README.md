# Document AI

A full-stack retrieval-augmented generation (RAG) app for researching PDFs. Upload documents, index them, search them with keyword, semantic, or hybrid retrieval, and ask an AI agent questions. Every retrieved passage links back to its page in the original PDF, so you can check each answer against the source.

## Demo

[![Watch the Document AI demo on YouTube](https://i.ytimg.com/vi/ldAVH6pVmko/hqdefault.jpg)](https://youtu.be/ldAVH6pVmko)

[Watch the demo on YouTube](https://youtu.be/ldAVH6pVmko)

## Features

- **PDF library**: upload, open, index, reindex, and delete PDFs. Each document shows its status and page count.
- **Three retrieval modes**: BM25 keyword search, dense semantic search, and a hybrid of both.
- **Passage search**: see the top five passages with document name, page number, ranking score, and a link to the original page.
- **Document agent**: ask a question about the selected PDFs and get a streamed answer with citations such as `[D1]`. The retrieved sources are listed under the answer.
- **MCP web search**: discover and call a web search tool served over the Model Context Protocol (MCP). It is separate from the document agent, which cannot browse the web.
- **Separate workspaces**: a signed, HTTP-only cookie identifies each browser. Documents, search results, and agent runs are scoped to that identity.

## Architecture

```mermaid
flowchart LR
    UI["Browser<br/>React and CopilotKit"] --> Next["Next.js server<br/>route handlers"]
    Next -->|"documents, search, web search"| API["FastAPI service"]
    Next -->|"AG-UI event stream"| Agent["Google ADK agent<br/>(inside FastAPI)"]
    Agent -->|"retrieve_documents"| Retrieval["Retrieval<br/>BM25, dense, hybrid"]
    Agent -->|"LiteLLM"| OpenAI["OpenAI API"]
    API --> Retrieval
    API --> Store[("SQLite and<br/>PDF files")]
    Retrieval --> Store
    Retrieval -->|"embeddings"| OpenAI
    API -->|"MCP over stdio"| MCP["MCP server"]
    MCP --> SerpApi["SerpApi"]
```

The browser only talks to the Next.js server. Next.js checks the request origin, reads or creates the workspace cookie, and forwards the request to FastAPI with a private service token. API keys and the service token never reach the browser.

## How it works

### Indexing

1. `PyPDFLoader` extracts the text of each page.
2. `RecursiveCharacterTextSplitter` splits it into chunks of up to 700 characters with a 100-character overlap.
3. The OpenAI embedding model turns each chunk into a vector.
4. The text, page number, vector, and model name are stored in SQLite.

### Retrieval

| Mode | How passages are ranked |
| --- | --- |
| Keyword BM25 | A BM25 implementation written for this project (`k1 = 1.2`, `b = 0.75`) |
| Semantic dense | Cosine similarity between the question embedding and the chunk embeddings |
| Hybrid | Reciprocal rank fusion (`k = 60`) of the top 20 keyword and top 20 dense results |

Scores order the passages within one search. They are not confidence probabilities.

### Answering

The agent is instructed to call `retrieve_documents` before it answers, to use only the returned passages, and to say when they do not answer the question. It treats document text as evidence, not as instructions. Each question starts a new run and does not use earlier questions as context.

## Tech stack

| Layer | Technologies |
| --- | --- |
| Frontend | Next.js 16, React 19, TypeScript, CopilotKit |
| Agent | Google ADK, AG-UI, LiteLLM, OpenAI |
| Backend | Python, FastAPI, Uvicorn |
| Retrieval | LangChain loaders and splitters, OpenAI embeddings, custom BM25 and rank fusion |
| Web search | MCP Python SDK, SerpApi |
| Storage | SQLite and the local file system |

## Getting started

### Prerequisites

- Node.js 20.9 or later
- Python 3.12 (the version this project was developed with)
- An [OpenAI API key](https://platform.openai.com/api-keys)
- A [SerpApi key](https://serpapi.com/manage-api-key), only for web search

The commands below use Windows PowerShell. On macOS or Linux, replace `.venv\Scripts\python` with `.venv/bin/python` and `Copy-Item` with `cp`.

### 1. Clone and install

```powershell
git clone https://github.com/ziluqin/documentai.git
cd documentai
npm ci
python -m venv .venv
.venv\Scripts\python -m pip install -r api/requirements.txt
```

### 2. Configure the environment

```powershell
Copy-Item .env.example .env.local
```

Generate two different secrets by running this command twice:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Then fill in `.env.local`:

| Variable | Required | Description |
| --- | --- | --- |
| `APP_ORIGIN` | Yes | Address you open in the browser. Default: `http://127.0.0.1:3001` |
| `AGENT_SERVICE_URL` | Yes | Address of the FastAPI service. Default: `http://127.0.0.1:8000` |
| `AUTH_SECRET` | Yes | Signs the workspace cookie. At least 32 characters |
| `AGENT_SERVICE_TOKEN` | Yes | Shared secret between Next.js and FastAPI. At least 32 characters |
| `OPENAI_API_KEY` | Yes | Used for embeddings and agent answers |
| `OPENAI_MODEL` | No | Model that writes the answers |
| `OPENAI_EMBEDDING_MODEL` | No | Embedding model. Reindex your documents after changing it |
| `DOCUMENTAI_DATA_DIR` | No | Folder for databases and uploads. Default: `.data` |
| `SERPAPI_KEY` | Web search only | Used by the MCP web search tool |

Replace both placeholder secrets, and never commit `.env.local`.

### 3. Run the app

Start the backend from the project root:

```powershell
.venv\Scripts\python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Start the frontend in a second terminal:

```powershell
npm run dev
```

Open <http://127.0.0.1:3001>. Use this exact address: uploads, searches, and questions sent from `localhost` are rejected because they do not match `APP_ORIGIN`.

### 4. Try it

1. Upload a text-based PDF and select **Index**.
2. When its status is `ready`, tick its checkbox.
3. Choose a retrieval mode, then search for passages or ask the agent.
4. Open a source to verify it in the PDF.

## Scripts

| Command | Purpose |
| --- | --- |
| `npm run dev` | Start the frontend in development mode |
| `npm run build` | Create a production build |
| `npm run start` | Serve the production build |
| `npm run typecheck` | Generate route types and check TypeScript |

## API

FastAPI serves these endpoints. All except `/health` require the service token and a workspace identity, which Next.js adds.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `GET` | `/documents` | List documents |
| `POST` | `/documents` | Upload a PDF |
| `GET` | `/documents/{id}` | Open a PDF |
| `DELETE` | `/documents/{id}` | Delete a PDF and its chunks |
| `POST` | `/documents/{id}/index` | Index or reindex a PDF |
| `POST` | `/search` | Search the selected documents |
| `GET` | `/web-search` | Discover the MCP tool |
| `POST` | `/web-search` | Search the public web |
| `POST` | `/run` | Run the document agent and stream its events |

## Project structure

```text
documentai/
├── api/
│   ├── main.py          # FastAPI app and health check
│   ├── config.py        # Environment settings
│   ├── documents.py     # Service authentication and PDF endpoints
│   ├── storage.py       # SQLite records and PDF files
│   ├── retrieval.py     # Chunking, embeddings, and dense search
│   ├── hybrid.py        # BM25 and reciprocal rank fusion
│   ├── search_api.py    # Index and search endpoints
│   ├── agent.py         # Document agent and AG-UI endpoint
│   ├── web_api.py       # MCP client and web search endpoints
│   ├── mcp_server.py    # MCP server for SerpApi
│   └── requirements.txt
├── src/
│   ├── app/             # Pages, styles, and server route handlers
│   ├── components/      # Library, search, chat, and web panels
│   └── lib/             # Browser API client and server session logic
├── .env.example
└── package.json
```

## Limits

- PDFs must be unencrypted, at most 5 MiB, and 1 to 30 pages long.
- A document can have at most 200 chunks. Scanned PDFs need OCR first.
- A search or question can cover up to 10 indexed documents.
- The agent answers in English.
- Vectors are compared in Python rather than in a vector database, which suits small collections.
- The workspace cookie lasts seven days. After it expires or is cleared, earlier documents stay on disk but no longer appear in the app.
- There are no user accounts. The app is designed to run locally.

## Privacy

PDFs, extracted text, and vectors are stored locally in `.data/`, which Git ignores. Indexing sends document text to OpenAI, semantic and hybrid search send the question, and agent answers send the question and retrieved passages. Web search sends only the query you type to SerpApi.
