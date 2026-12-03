import os
import shutil
import uuid
from pathlib import Path
from typing import Dict, List

from dotenv import load_dotenv
from fastapi import FastAPI, File, UploadFile, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from .database import Database
from .models import (
    ChatRequest,
    ChatResponse,
    Citation,
    ConversationDetail,
    ConversationSummary,
    DocumentStatus,
    UploadResponse,
)
from .pdf_processor import extract_pdf_chunks
from .rag import RAGIndex
from .llm import generate_answer, NOT_FOUND

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]
DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "backend" / "data" / "documind.db"))
UPLOAD_DIR = os.getenv("UPLOAD_DIR", str(BASE_DIR / "backend" / "data" / "uploads"))
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
RELEVANCE_THRESHOLD = float(os.getenv("RELEVANCE_THRESHOLD", "0.35"))

app = FastAPI(title="DocuMind AI", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

database = Database(DATABASE_PATH)
rag_index = RAGIndex(EMBEDDING_MODEL, RELEVANCE_THRESHOLD)
documents: Dict[str, DocumentStatus] = {}
upload_dir = Path(UPLOAD_DIR)
upload_dir.mkdir(parents=True, exist_ok=True)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/upload", response_model=UploadResponse)
async def upload(files: List[UploadFile] = File(...)):
    if len(files) > 3:
        raise HTTPException(status_code=400, detail="A maximum of 3 PDF files can be uploaded.")
    uploaded: List[DocumentStatus] = []

    for upload in files:
        if not upload.filename:
            raise HTTPException(status_code=400, detail="One uploaded file has no filename.")
        if not upload.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail=f"{upload.filename} is not a PDF.")
        if any(
            document.filename == upload.filename
            for document in documents.values()
        ):
            continue

        document_id = str(uuid.uuid4())
        destination = upload_dir / f"{document_id}_{upload.filename}"
        try:
            with destination.open("wb") as output:
                shutil.copyfileobj(upload.file, output)
            chunks = extract_pdf_chunks(str(destination), upload.filename)
            if not chunks:
                destination.unlink(missing_ok=True)
                raise ValueError(
                    f"{upload.filename} contains no extractable text. Scanned-only PDFs are not supported."
                )
            rag_index.add_chunks(chunks)
            document_status = DocumentStatus(
                id=document_id,
                filename=upload.filename,
                status="processed",
                chunk_count=len(chunks),
            )
            documents[document_id] = document_status
            uploaded.append(document_status)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        except Exception as exc:
            destination.unlink(missing_ok=True)
            raise HTTPException(status_code=500, detail=f"Failed to process {upload.filename}: {exc}")

    return UploadResponse(documents=uploaded, message=f"Processed {len(uploaded)} document(s).")


@app.get("/api/documents", response_model=List[DocumentStatus])
def list_documents():
    return list(documents.values())


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    conversation_id = request.conversation_id
    if conversation_id:
        if not database.get_conversation(conversation_id):
            raise HTTPException(status_code=404, detail="Conversation not found.")
    else:
        title = request.question.strip()[:80]
        conversation_id = database.create_conversation(title)

    database.add_message(conversation_id, "user", request.question, [])
    retrieved = rag_index.retrieve(request.question)
    try:
        answer = generate_answer(request.question, retrieved, GEMINI_MODEL)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Gemini request failed: {exc}")

    # Citations are generated only from retrieved chunks, never from model text.
    unique = {}
    for chunk in retrieved:
        key = (chunk.filename, chunk.page_number)
        if key not in unique:
            unique[key] = Citation(filename=chunk.filename, page_number=chunk.page_number)
    citations = list(unique.values())
    if answer == NOT_FOUND:
        citations = []

    database.add_message(
        conversation_id,
        "assistant",
        answer,
        [citation.model_dump() for citation in citations],
    )
    return ChatResponse(
        conversation_id=conversation_id,
        answer=answer,
        citations=citations,
    )


@app.get("/api/history", response_model=List[ConversationSummary])
def history():
    return [
        ConversationSummary(**conversation)
        for conversation in database.list_conversations()
    ]


@app.get("/api/history/{conversation_id}", response_model=ConversationDetail)
def get_history(conversation_id: str):
    conversation = database.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return ConversationDetail(
        id=conversation["id"],
        title=conversation["title"],
        created_at=conversation["created_at"],
        messages=conversation["messages"],
    )


@app.delete("/api/history/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_history(conversation_id: str):
    if not database.delete_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found.")
