import { useState, useEffect } from "react";

// In .env (and in Vercel/Netlify Environment Variables):
// VITE_API_URL=https://your-render-backend.onrender.com
const API = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/+$/, "");

export default function ImageChat() {
  const [provider, setProvider] = useState("openai");
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [question, setQuestion] = useState("Describe this image.");
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!file) {
      setPreviewUrl("");
      return;
    }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const handleSubmit = async () => {
    if (!file) {
      setError("Please select an image first.");
      return;
    }
    setLoading(true);
    setError("");
    setAnswer("");

    try {
      const fd = new FormData();
      fd.append("image", file);
      fd.append("question", question.trim() || "Describe this image.");
      fd.append("provider", provider);

      const res = await fetch(`${API}/api/chat-image`, {
        method: "POST",
        body: fd,
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `Request failed (${res.status})`);
      }

      const data = await res.json();
      setAnswer(data.answer);
    } catch (e) {
      setError(e.message || "Failed to fetch");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 500, margin: "20px auto", display: "grid", gap: 12 }}>
      <h3>Ask about an image</h3>

      <select value={provider} onChange={(e) => setProvider(e.target.value)}>
        <option value="openai">OpenAI</option>
        <option value="gemini">Gemini</option>
      </select>

      <input
        type="file"
        accept="image/png,image/jpeg,image/webp"
        onChange={(e) => setFile(e.target.files?.[0] || null)}
      />

      {previewUrl && (
        <img
          src={previewUrl}
          alt="preview"
          style={{ maxWidth: "100%", maxHeight: 250, objectFit: "contain" }}
        />
      )}

      <input
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="Ask something about the image..."
      />

      <button onClick={handleSubmit} disabled={loading}>
        {loading ? "Thinking..." : "Ask"}
      </button>

      {error && <p style={{ color: "crimson" }}>{error}</p>}
      {answer && <p style={{ whiteSpace: "pre-wrap" }}>{answer}</p>}
    </div>
  );
}
