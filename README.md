# Nagar Legal AI ⚖️

![Nagar Legal AI Banner](assets/banner.png)

**An AI-powered legal assistant for Egyptian law, built using Retrieval-Augmented Generation (RAG).**

Nagar Legal AI is a legal question-answering system designed to help users retrieve and understand information from Egyptian legal documents. The project focuses on **Egyptian Labor Law No. 14 of 2025** and combines Large Language Models (LLMs), hybrid search, and custom retrieval techniques to generate context-grounded answers with source references.

The system is built with a custom RAG pipeline using **FastAPI**, **ChromaDB**, and an **OpenAI-compatible API**.

---

## 🚀 Key Features

- **Retrieval-Augmented Generation (RAG):** Generates answers using retrieved legal document passages.
- **Hybrid Search:** Combines dense vector retrieval with custom BM25 lexical search.
- **Weighted Reciprocal Rank Fusion (RRF):** Combines vector and BM25 rankings.
- **Arabic Text Processing:** Includes Arabic normalization, tokenization, stopword removal, and rule-based stemming.
- **Query Decomposition:** Breaks complex questions into smaller search queries.
- **Article-Aware Chunking:** Splits legal documents while preserving article information.
- **Metadata Management:** Stores document sources, article numbers, page numbers, and chunk information.
- **Citation Support:** Provides source references for retrieved legal passages.
- **Citation Reference Validation:** Checks whether generated citation references correspond to retrieved passages.
- **Bilingual Support:** Supports Arabic and English questions and answers.
- **Configurable LLM Integration:** Supports compatible chat and embedding APIs.
- **Modern Web Interface:** React-based frontend with Arabic RTL support.

---

## 🖥️ Interface Preview

### 1️⃣ Legal Q&A & Statutory Article Citations
![Legal QA Interface](assets/demo-qa.jpg)

### 2️⃣ Multi-Condition & Proportional Leave Calculation
![Complex Logic and Calculation](assets/demo-logic.jpg)

---

## 🧠 System Architecture

```text
                  User Question
                        │
                        ▼
                Query Processing
                        │
                        ▼
               Query Decomposition
                        │
                        ▼
                 Hybrid Retrieval
                        │
              ┌─────────┴─────────┐
              ▼                   ▼
        Vector Search         BM25 Search
              │                   │
              └─────────┬─────────┘
                        ▼
               Weighted RRF Fusion
                        │
                        ▼
              Article Diversity Filter
                        │
                        ▼
                Retrieved Chunks
                        │
                        ▼
                 Context Building
                        │
                        ▼
                  LLM Generation
                        │
                        ▼
              Citation Reference Check
                        │
                        ▼
                 Grounded Answer
                        │
                        ▼
                  Web Interface
```

---

## ⚙️ RAG Pipeline

The system follows a custom Retrieval-Augmented Generation pipeline:

1. **Document Loading:** Legal documents are loaded from the `data/documents/` directory. Supported formats: `PDF`, `TXT`, `Markdown`, `DOCX`, `HTML`.
2. **Document Chunking:** Documents are divided into smaller text chunks using:
   - Token-based chunking
   - Article-aware splitting
   - Sentence-based splitting
   - Configurable chunk overlap
   - Article and page metadata preservation
3. **Metadata Generation:** Each chunk is stored with metadata including source document, chunk index, token count, scope, article number (when available), and page number (when available).
4. **Embedding Generation:** Text chunks are converted into vector embeddings using a configurable embedding model and stored in ChromaDB.
5. **Hybrid Retrieval:**
   - **Dense Vector Search:** Uses embeddings and cosine similarity to retrieve semantically relevant passages.
   - **BM25 Lexical Search:** Uses a custom BM25 implementation to retrieve passages based on keyword relevance.
   - **Weighted RRF Fusion & Diversity Filtering:** Combines rankings from both retrieval methods using Weighted Reciprocal Rank Fusion and applies an article diversity filter to reduce excessive retrieval from the same legal article.
6. **Query Decomposition:** Complex questions can be decomposed into smaller standalone queries. Each query is processed independently, and retrieved results are merged using round-robin selection with duplicate filtering.
7. **Context Building:** Retrieved passages are organized into a context block containing available source information, article numbers, and page numbers.
8. **Answer Generation:** The LLM receives the user question and retrieved legal context with instructions to:
   - Rely strictly on the provided context.
   - Avoid inventing legal information.
   - Identify relevant legal conditions and exceptions.
   - Handle missing information carefully.
   - Distinguish between user-provided facts and legal rules.
   - Include references to supporting passages.
9. **Citation Validation:** Checks whether citation reference IDs in the generated answer belong to the retrieved passages (validates reference IDs rather than the semantic correctness of every legal claim).

---

## 📁 Project Structure

```text
Nagar-Legal-AI/
│
├── app/
│   ├── config/
│   │   └── settings.py
│   │
│   ├── core/
│   │   ├── chunker.py
│   │   ├── document_loader.py
│   │   ├── llm_client.py
│   │   ├── retrieval.py
│   │   ├── synthesis.py
│   │   └── vector_store.py
│   │
│   ├── dto/
│   │   └── ask.py
│   │
│   ├── indexing/
│   │   └── build_index.py
│   │
│   ├── prompts/
│   │   └── system_prompts.py
│   │
│   ├── routes/
│   │   └── routes.py
│   │
│   └── main.py
│
├── assets/
│   ├── banner.png
│   ├── demo-logic.jpg
│   └── demo-qa.jpg
│
├── data/
│   ├── documents/
│   └── chroma_db/               # Generated locally after indexing
│
├── nagar-legal-ai-frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── styles.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.ts
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 🛠️ Tech Stack

- **Backend:** Python, FastAPI, Uvicorn, OpenAI Python SDK
- **AI & Retrieval:** LLMs, RAG, ChromaDB, Dense Vector Search, Custom BM25, Weighted Reciprocal Rank Fusion (RRF), Query Decomposition, Article-Aware Chunking, `BGE-M3` (example embedding model), `Qwen 2.5 14B` (example chat model)
- **Document Processing:** PyPDF, python-docx, BeautifulSoup, tiktoken
- **Frontend:** React, TypeScript, Vite, CSS

---

## 💻 Installation & Setup

### 1. Clone the Repository
```bash
git clone [https://github.com/nagar22/Nagar-Legal-AI.git](https://github.com/nagar22/Nagar-Legal-AI.git)
cd Nagar-Legal-AI
```

### 2. Create a Python Virtual Environment
```bash
python -m venv .venv

# Linux / macOS / WSL
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### 3. Install Backend Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Create your `.env` file:
```bash
cp .env.example .env
```

Configure your model provider:
```env
OPENAI_API_KEY=your_api_key
OPENAI_BASE_URL=your_openai_compatible_base_url
OPENAI_MODEL=your_chat_model
EMBEDDING_MODEL=your_embedding_model
```
*(The project uses the OpenAI Python SDK and supports configurable OpenAI-compatible API endpoints such as Ollama. Make sure your selected provider supports both chat completion and embedding requests.)*

### 5. Add Legal Documents
Place your supported legal documents inside `data/documents/`.

### 6. Build the Vector Index
```bash
python -m app.indexing.build_index
```
This process:
1. Loads legal documents.
2. Splits documents into chunks.
3. Generates metadata and unique chunk IDs.
4. Generates embeddings in batches.
5. Removes previously indexed chunks for each document.
6. Stores the new chunks in ChromaDB.

### 7. Start the Backend
```bash
uvicorn app.main:app --reload
```
The backend will run at `http://127.0.0.1:8000` (Swagger API docs at `/docs`).

### 8. Start the Frontend
Open another terminal:
```bash
cd nagar-legal-ai-frontend
npm install
npm run dev
```
Open the local frontend URL provided by Vite.

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Checks backend status and indexed chunks |
| `POST` | `/api/ask` | Sends a question to the legal assistant |

The `/api/ask` endpoint returns:
- Generated answer
- Retrieved sources
- Citation references
- Citation reference validation status
- Token usage
- Response latency
- Completion information
- Session ID

---

## 💡 Example Use Cases

Nagar Legal AI can be used to explore questions such as:
- What are the conditions for annual leave under Egyptian Labor Law?
- Which legal article discusses a specific employee right?
- What conditions must be met for a particular legal entitlement?
- Which legal provisions are relevant to a specific employment situation?

*(Answers depend on the content and quality of the indexed documents.)*

---

## ⚠️ Current Limitations

- Answer quality depends on document quality and retrieval relevance.
- LLM-generated answers may still contain errors.
- Citation validation checks reference IDs, not whether every claim is semantically supported.
- Arabic stemming is rule-based and may not handle every Arabic morphological variation correctly.
- Query decomposition depends on the configured LLM.
- The system does not replace qualified legal professionals or official legal sources.

---

## 🗺️ Future Improvements

- Cross-Encoder Reranking
- Improved Arabic morphological processing
- Semantic citation verification
- Automated RAG evaluation
- Retrieval performance optimization
- Conversation memory
- Docker deployment
- Automated legal document updates
- Expanded legal document coverage

---

## 👨‍💻 Author

**Nagar**  
Computer Engineering Student | AI Engineering Enthusiast  
GitHub: [@nagar22](https://github.com/nagar22)

---

## ⚖️ Disclaimer

Nagar Legal AI is an educational and technical project designed to explore AI-powered legal document retrieval and question answering. It is not a substitute for professional legal advice. Users should verify important legal information against official legal sources and consult qualified legal professionals when necessary.