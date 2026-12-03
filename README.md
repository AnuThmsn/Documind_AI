# DocuMind AI

## 1. Project Overview

DocuMind AI is a document-grounded question-answering application for PDF reports. It uploads multiple PDFs, extracts page-aware text, retrieves relevant evidence, and sends that evidence to Gemini for answer generation. Unsupported questions are refused and never filled with external knowledge.

## 2. Features

- Multi-PDF upload with drag-and-drop
- Duplicate filename prevention within the active session
- Page-aware PDF extraction
- Sentence Transformer embeddings and FAISS retrieval
- Gemini API answer generation
- Structured, deduplicated filename/page citations
- Persistent SQLite conversation and message history
- Conversation reopening and deletion
- Responsive React SaaS interface
- Clear missing-key and document-processing errors

## 3. Architecture

The frontend is a Vite React application in `frontend/`. The backend is a modular FastAPI application in `backend/app/`:

- `pdf_processor.py`: PyMuPDF extraction and chunking
- `rag.py`: embeddings, FAISS index, and relevance filtering
- `llm.py`: strict Gemini prompting and not-found behavior
- `database.py`: SQLite persistence
- `models.py`: Pydantic API models
- `main.py`: REST endpoints and application wiring

## 4. Technology Stack

- React 18
- Vite
- Tailwind CSS-compatible CSS design (the UI uses custom CSS)
- Lucide React
- Python 3.10
- FastAPI
- PyMuPDF
- Sentence Transformers
- FAISS
- Google Gemini API (REST)
- SQLite

## 5. RAG Pipeline

1. Each PDF is opened with PyMuPDF and processed page by page.
2. Extractable text is split into paragraphs, then grouped into chunks of approximately 500 words.
3. Adjacent chunks overlap by approximately 100 words.
4. Each chunk retains the original filename and 1-based page number.
5. `all-MiniLM-L6-v2` creates normalized embeddings.
6. FAISS `IndexFlatIP` indexes all uploaded-document vectors.
7. The question embedding searches the index and only chunks at or above `RELEVANCE_THRESHOLD` are returned.
8. Gemini receives only those excerpts and must return the exact not-found sentence for insufficient evidence.
9. Citations are constructed only from retrieved chunk metadata and are deduplicated.

## 6. How I split the PDFs

The implementation uses page-aware paragraph-based splitting. PyMuPDF extracts text separately for every 1-based page number. Blank lines and whitespace are normalized into paragraphs, and each paragraph is chunked independently so text from different PDF pages is never combined.

The chunk size is approximately 500 words and the overlap is approximately 100 words. Word-level chunking is predictable and lightweight for these assignment PDFs. Shorter single-paragraph chunks are permitted rather than padding across page or document boundaries.

The filename and page number are attached to every `Chunk` dataclass when extraction begins. They remain unchanged through embedding, FAISS result lookup, retrieval, citation construction, and SQLite storage.

## 7. How source attribution works

The backend returns `filename` and `page_number` fields for every citation. It creates citations only from chunks returned by FAISS. Identical filename/page pairs are deduplicated. The frontend renders these as separate source labels and never parses citations from model prose.

For the two assignment PDFs:

- Q3 energy consumption: `Kuroshio_Test_Energy_Report_Q3_2026.pdf`, Page 1
- HVAC share: `Kuroshio_Test_Energy_Report_Q3_2026.pdf`, Page 2
- Chiller 2 service: `Kuroshio_Test_Maintenance_Log_2026.pdf`, Page 1
- Solar panel capacity: not present in either PDF
- Q4 energy cost: not present in either PDF

## 8. Hallucination prevention

The strict system prompt allows only supplied excerpts, forbids external knowledge and inferred values, and requires the exact not-found response when evidence is insufficient. Retrieval is threshold-controlled and the UI/API do not show retrieved content unless Gemini is configured.

Citations come from backend retrieval metadata, so fabricated filenames or page numbers cannot pass to the frontend. A not-found answer intentionally has no citations.

## 9. Installation and Setup

```powershell
cd "D:\doc website"
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Copy-Item .env.example .env

cd frontend
npm install
cd ..
```

## 10. Environment Variables

| Variable | Purpose | Default |
|---|---|---|
| `GEMINI_API_KEY` | Gemini authentication; required | none |
| `GEMINI_MODEL` | Gemini model | `gemini-2.5-flash` |
| `RELEVANCE_THRESHOLD` | Minimum cosine similarity | `0.35` |
| `EMBEDDING_MODEL` | Sentence Transformer model | `sentence-transformers/all-MiniLM-L6-v2` |
| `DATABASE_PATH` | SQLite database location | `backend/data/documind.db` |
| `UPLOAD_DIR` | Stored upload location | `backend/data/uploads` |

Never commit `.env`.

## 11. Running the Application

Terminal 1:

```powershell
cd "D:\doc website"
.venv\Scripts\Activate.ps1
python backend\run.py
```

Terminal 2:

```powershell
cd "D:\doc website\frontend"
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`.

## 12. Testing Results

The actual PDFs were copied to `docs/assignment-pdfs/` and uploaded together. Five-page extraction and indexing succeeded. Full Gemini answer verification could not be completed during the original capture because no API key was configured. The backend correctly returns HTTP 503 with a clear configuration error instead of fabricating answers. The evidence-based expected values are recorded in `docs/test-results.md`.

## 13. Screenshots of all five assignment questions

The screenshots were captured against the running application after actual upload. Because no API key was configured during capture, they show the application’s configuration error rather than fabricated answers.

![Question 1](docs/screenshots/question-1.png)
![Question 2](docs/screenshots/question-2.png)
![Question 3](docs/screenshots/question-3.png)
![Question 4](docs/screenshots/question-4.png)
![Question 5](docs/screenshots/question-5.png)

## 14. AI Tools Used

- Antigravity: used in the project build workflow.
- Microsoft Copilot SDK in VS Code: implementation, debugging, and documentation.
- Google Gemini API: runtime answer generation with `gemini-2.5-flash`.
- Sentence Transformers: `all-MiniLM-L6-v2` embeddings.
- No answer or screenshot content was generated from outside the uploaded PDFs.

## 15. Limitations and Future Improvements

- Gemini API key is required for answer generation.
- Scanned PDFs without OCR/extractable text are rejected.
- FAISS index is process-memory based and rebuilt when the backend restarts.
- Upload state is session-memory based; documents are not reindexed from disk after restart.
- Citations are returned for every retrieved chunk, while an LLM answer may not specifically reference every one.
- Add OCR for scanned PDFs, persistent FAISS metadata, upload rehydration, streaming responses, and automated RAG quality tests.
