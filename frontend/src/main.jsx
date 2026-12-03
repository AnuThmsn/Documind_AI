import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Bot,
  ChevronRight,
  FileText,
  MessageSquarePlus,
  MoreHorizontal,
  Paperclip,
  Send,
  Trash2,
  UploadCloud,
  User,
} from "lucide-react";
import "./style.css";

const API = "http://localhost:8000";

function App() {
  const [documents, setDocuments] = useState([]);
  const [history, setHistory] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [uploading, setUploading] = useState(false);
  const [loading, setLoading] = useState(false);
  const [dragging, setDragging] = useState(false);
  const fileInput = useRef(null);
  const bottomRef = useRef(null);

  const refresh = async () => {
    const [documentsResponse, historyResponse] = await Promise.all([
      fetch(`${API}/api/documents`),
      fetch(`${API}/api/history`),
    ]);
    setDocuments(await documentsResponse.json());
    setHistory(await historyResponse.json());
  };

  useEffect(() => {
    refresh();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const uploadFiles = async (files) => {
    const pdfFiles = Array.from(files);
    if (!pdfFiles.length) return;
    if (pdfFiles.length > 3) {
      alert("A maximum of 3 PDF files can be uploaded.");
      return;
    }
    if (pdfFiles.some((file) => file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf"))) {
      alert("Only PDF files are supported.");
      return;
    }
    const form = new FormData();
    pdfFiles.forEach((file) => form.append("files", file));
    setUploading(true);
    try {
      const response = await fetch(`${API}/api/upload`, { method: "POST", body: form });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Upload failed.");
      await refresh();
    } catch (error) {
      alert(error.message);
    } finally {
      setUploading(false);
    }
  };

  const openConversation = async (id) => {
    const response = await fetch(`${API}/api/history/${id}`);
    if (!response.ok) return;
    const data = await response.json();
    setConversationId(id);
    setMessages(data.messages || []);
  };

  const deleteConversation = async (event, id) => {
    event.stopPropagation();
    await fetch(`${API}/api/history/${id}`, { method: "DELETE" });
    if (conversationId === id) {
      setConversationId(null);
      setMessages([]);
    }
    await refresh();
  };

  const newChat = () => {
    setConversationId(null);
    setMessages([]);
  };

  const send = async (event) => {
    event?.preventDefault();
    const text = question.trim();
    if (!text || loading) return;
    setMessages((current) => [...current, { role: "user", content: text, citations: [] }]);
    setQuestion("");
    setLoading(true);
    try {
      const response = await fetch(`${API}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: text, conversation_id: conversationId }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not generate a response.");
      setConversationId(data.conversation_id);
      setMessages((current) => [
        ...current,
        { role: "assistant", content: data.answer, citations: data.citations || [] },
      ]);
      await refresh();
    } catch (error) {
      setMessages((current) => [
        ...current,
        { role: "assistant", content: error.message, citations: [] },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const suggested = [
    "What was the total energy consumption of the building in Q3 2026?",
    "Which system used the most energy, and what was its share?",
    "When was Chiller 2 serviced?",
    "What is the capacity of the building's solar panels?",
  ];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><Bot size={20} /></div>
          <span>DocuMind <strong>AI</strong></span>
        </div>
        <button className="new-chat" onClick={newChat}>
          <MessageSquarePlus size={18} /> New Chat
        </button>

        <section className="sidebar-section">
          <div className="section-heading">
            <span>UPLOAD DOCUMENTS</span>
            <UploadCloud size={16} />
          </div>
          <div
            className={`dropzone ${dragging ? "dragging" : ""}`}
            onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={(event) => { event.preventDefault(); setDragging(false); uploadFiles(event.dataTransfer.files); }}
            onClick={() => fileInput.current?.click()}
          >
            <UploadCloud size={22} />
            <div><strong>Drop PDFs here</strong><span>or click to browse</span></div>
          </div>
          <input
            ref={fileInput}
            type="file"
            accept=".pdf,application/pdf"
            multiple
            hidden
            onChange={(event) => uploadFiles(event.target.files)}
          />
          {uploading && <div className="upload-status">Processing documents...</div>}
          <div className="document-list">
            {documents.map((document) => (
              <div className="document-item" key={document.id}>
                <div className="file-icon"><FileText size={17} /></div>
                <div className="document-meta">
                  <strong>{document.filename}</strong>
                  <span>{document.status === "processed" ? `${document.chunk_count} chunks indexed` : document.status}</span>
                </div>
                <span className="status-dot" title={document.status}></span>
              </div>
            ))}
          </div>
        </section>

        <section className="sidebar-section history-section">
          <div className="section-heading"><span>CHAT HISTORY</span></div>
          <div className="history-list">
            {history.map((item) => (
              <button
                className={`history-item ${conversationId === item.id ? "active" : ""}`}
                key={item.id}
                onClick={() => openConversation(item.id)}
              >
                <span>{item.title}</span>
                <Trash2
                  size={14}
                  onClick={(event) => deleteConversation(event, item.id)}
                />
              </button>
            ))}
          </div>
        </section>
      </aside>

      <main className="chat-main">
        {messages.length === 0 ? (
          <div className="welcome">
            <div className="welcome-icon"><Bot size={27} /></div>
            <h1>How can I help you today?</h1>
            <p>Ask questions about your uploaded documents. Answers are grounded in your PDFs.</p>
            <div className="suggestions">
              {suggested.map((text) => (
                <button key={text} onClick={() => setQuestion(text)}>
                  <span>{text}</span><ChevronRight size={16} />
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="message-list">
            {messages.map((message, index) => (
              <div className={`message-row ${message.role}`} key={index}>
                <div className="avatar">
                  {message.role === "assistant" ? <Bot size={18} /> : <User size={18} />}
                </div>
                <div className="message-content">
                  {message.role === "assistant" && <strong className="assistant-name">DocuMind AI</strong>}
                  <div className="message-bubble">{message.content}</div>
                  {message.citations?.length > 0 && (
                    <div className="sources">
                      {message.citations.map((citation, citationIndex) => (
                        <span className="source" key={citationIndex}>
                          <FileText size={13} />
                          Source: {citation.filename}, Page {citation.page_number}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {loading && (
              <div className="message-row assistant">
                <div className="avatar"><Bot size={18} /></div>
                <div className="typing"><i></i><i></i><i></i></div>
              </div>
            )}
            <div ref={bottomRef}></div>
          </div>
        )}

        <form className="chat-composer" onSubmit={send}>
          <button type="button" className="attach" onClick={() => fileInput.current?.click()}>
            <Paperclip size={19} />
          </button>
          <input
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask a question about your documents..."
          />
          <button type="submit" className="send" disabled={!question.trim() || loading}>
            <Send size={18} />
          </button>
        </form>
        <div className="disclaimer">Answers are generated exclusively from uploaded documents.</div>
      </main>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
