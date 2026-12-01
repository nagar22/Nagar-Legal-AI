import { useEffect, useRef, useState } from "react";
import {
  BookOpen,
  Check,
  Copy,
  Moon,
  Plus,
  Scale,
  Send,
  Sun,
} from "lucide-react";

interface Citation {
  source?: string;
  article?: string | null;
  page?: number | null;
}

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  durationMs?: number;
  isError?: boolean;
}

const API_BASE =
  (import.meta.env.VITE_API_URL as string) || "http://127.0.0.1:8000";

const cleanSource = (raw?: string) => {
  if (!raw) return "\u0645\u0631\u062c\u0639 \u0642\u0627\u0646\u0648\u0646\u064a";
  const base = raw.replace(/\.[^.]+$/, "").replace(/[_.]+/g, " ").trim();
  return base.replace(/^law\s*(?:no\.?\s*)?(\d+)\s*(?:of\s*)?(\d{4})$/i, "\u0642\u0627\u0646\u0648\u0646 $1 \u0644\u0633\u0646\u0629 $2");
};

const splitLines = (text: string) =>
  text
    .replace(/\r\n/g, "\n")
    .replace(/\s+(?=\d{1,2}[.\-)]\s+[\u0600-\u06FF])/g, "\n")
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean);

const uniqueCitations = (list: Citation[] = []) => {
  const seen = new Set<string>();
  return list.filter((c) => {
    const k = `${c.source || ""}|${c.article || ""}|${c.page ?? ""}`;
    if (seen.has(k)) return false;
    seen.add(k);
    return true;
  }).slice(0, 4);
};

export default function App() {
  const [theme, setTheme] = useState<"dark" | "light">(() =>
    localStorage.getItem("legal-ui-theme") === "light" ? "light" : "dark"
  );
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [connected, setConnected] = useState<boolean | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const bottomRef = useRef<HTMLDivElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("legal-ui-theme", theme);
  }, [theme]);

  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then((r) => setConnected(r.ok))
      .catch(() => setConnected(false));
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const handleCopy = async (id: string, text: string) => {
    await navigator.clipboard.writeText(text).catch(() => {});
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1800);
  };

  const sendQuestion = async () => {
    const question = input.trim();
    if (!question || loading) return;

    setMessages((p) => [
      ...p,
      { id: `u-${Date.now()}`, role: "user", content: question },
    ]);
    setInput("");
    if (textareaRef.current) textareaRef.current.style.height = "auto";
    setLoading(true);
    const start = performance.now();

    try {
      const body = JSON.stringify({ question, scope: "law", language: "ar" });
      const opts = {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body,
      };
      let res = await fetch(`${API_BASE}/api/ask`, opts);
      if (res.status === 404) res = await fetch(`${API_BASE}/api/ask`, opts);
      if (!res.ok) throw new Error();

      const data = await res.json();
      setMessages((p) => [
        ...p,
        {
          id: `a-${Date.now()}`,
          role: "assistant",
          content: data.answer || "لم يتم استلام إجابة.",
          citations: Array.isArray(data.citations) ? data.citations : [],
          durationMs: Math.round(performance.now() - start),
        },
      ]);
      setConnected(true);
    } catch {
      setMessages((p) => [
        ...p,
        {
          id: `e-${Date.now()}`,
          role: "assistant",
          content:
            "تعذّر الاتصال بالخادم. تأكد من تشغيل الباك إند على المنفذ 8000.",
          isError: true,
        },
      ]);
      setConnected(false);
    } finally {
      setLoading(false);
    }
  };

  const onResize = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    e.target.style.height = "auto";
    e.target.style.height = `${Math.min(e.target.scrollHeight, 150)}px`;
  };

  const isEmpty = messages.length === 0;

  return (
    <div className="app-shell" dir="rtl" data-theme={theme}>
      <header className="topbar">
        <div className="brand">
          <Scale size={18} className="brand-icon" />
          <span className="brand-title">المستشار القانوني</span>
          <span
            className={`status-dot ${
              connected === true
                ? "online"
                : connected === false
                ? "offline"
                : ""
            }`}
          />
        </div>

        <div className="topbar-actions">
          {!isEmpty && (
            <button
              type="button"
              className="icon-btn"
              onClick={() => setMessages([])}
            >
              <Plus size={16} />
              <span>جديد</span>
            </button>
          )}
          <button
            type="button"
            className="icon-btn theme-btn"
            onClick={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
            aria-label="تبديل المظهر"
          >
            {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
          </button>
        </div>
      </header>

      {isEmpty ? (
        <main className="hero-center">
          <div className="hero-copy">
            <h1>ما سؤالك القانوني؟</h1>
            
          </div>
          <div className="glow-pill-wrapper">
            <div className="glow-pill-inner">
              <textarea
                ref={textareaRef}
                rows={1}
                value={input}
                onChange={onResize}
                onKeyDown={(e) =>
                  e.key === "Enter" &&
                  !e.shiftKey &&
                  (e.preventDefault(), sendQuestion())
                }
                placeholder="اكتب سؤالك القانوني هنا..."
                disabled={loading}
              />
              <button
                type="button"
                className="pill-send-btn"
                onClick={sendQuestion}
                disabled={!input.trim() || loading}
              >
                <Send size={17} />
              </button>
            </div>
          </div>
        </main>
      ) : (
        <>
          <main className="chat-scroll">
            <div className="chat-stream">
              {messages.map((msg) =>
                msg.role === "user" ? (
                  <div key={msg.id} className="user-turn">
                    <div className="user-pill">{msg.content}</div>
                  </div>
                ) : (
                  <article
                    key={msg.id}
                    className={`assistant-turn ${
                      msg.isError ? "is-error" : ""
                    }`}
                  >
                    <div className="assistant-prose">
                      {splitLines(msg.content).map((line, i) => (
                        <p key={i}>{line}</p>
                      ))}
                    </div>

                    {uniqueCitations(msg.citations).length > 0 && (
                      <div className="citations-bar">
                        <span className="citations-label">
                          <BookOpen size={13} />
                          <span>المراجع:</span>
                        </span>
                        <div className="citations-list">
                          {uniqueCitations(msg.citations).map((s, i) => (
                            <span key={i} className="citation-tag">
                              {cleanSource(s.source)}
                              {s.article ? ` · ${s.article}` : ""}
                              {s.page != null ? ` · ص ${s.page}` : ""}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}

                    <div className="turn-meta">
                      <button
                        type="button"
                        className="copy-link"
                        onClick={() => handleCopy(msg.id, msg.content)}
                      >
                        {copiedId === msg.id ? (
                          <>
                            <Check size={13} />
                            <span>تم النسخ</span>
                          </>
                        ) : (
                          <>
                            <Copy size={13} />
                            <span>نسخ</span>
                          </>
                        )}
                      </button>
                      {msg.durationMs && (
                        <span>{(msg.durationMs / 1000).toFixed(1)} ث</span>
                      )}
                    </div>
                  </article>
                )
              )}

              {loading && (
                <div className="loading-row">
                  <span className="pulse-dot" />
                  <span className="pulse-dot" />
                  <span className="pulse-dot" />
                  <span>جاري البحث في المواد القانونية...</span>
                </div>
              )}
              <div ref={bottomRef} />
            </div>
          </main>

          <footer className="docked-footer">
            <div className="glow-pill-wrapper">
              <div className="glow-pill-inner">
                <textarea
                  ref={textareaRef}
                  rows={1}
                  value={input}
                  onChange={onResize}
                  onKeyDown={(e) =>
                    e.key === "Enter" &&
                    !e.shiftKey &&
                    (e.preventDefault(), sendQuestion())
                  }
                  placeholder="اسأل سؤالاً آخر..."
                  disabled={loading}
                />
                <button
                  type="button"
                  className="pill-send-btn"
                  onClick={sendQuestion}
                  disabled={!input.trim() || loading}
                >
                  <Send size={17} />
                </button>
              </div>
            </div>
          </footer>
        </>
      )}
    </div>
  );
}