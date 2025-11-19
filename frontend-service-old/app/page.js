"use client";
import { useState } from "react";

export default function Home() {
  const [file, setFile] = useState(null);
  const [summary, setSummary] = useState("");
  const [chatResponse, setChatResponse] = useState("");
  const [question, setQuestion] = useState("");

  const reportURL = "http://localhost:6001";
  const summaryURL = "http://localhost:6002";
  const chatURL = "http://localhost:6003";

  const uploadFile = async () => {
    const form = new FormData();
    form.append("file", file);

    const res = await fetch(`${reportURL}/upload`, {
      method: "POST",
      body: form,
    });
    const data = await res.json();
    alert("Text extracted: " + data.extracted_text);
  };

  const getSummary = async () => {
    const res = await fetch(`${summaryURL}/summarize`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: "Dummy extracted text" }),
    });

    const data = await res.json();
    setSummary(data.summary);
  };

  const askAI = async () => {
    const res = await fetch(`${chatURL}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    const data = await res.json();
    setChatResponse(data.answer);
  };

  return (
    <div className="p-10">
      <h1 className="text-3xl font-bold">Medical Report Summarizer</h1>

      <div className="mt-5">
        <input 
          type="file"
          onChange={(e) => setFile(e.target.files[0])}
          className="border p-2"
        />
        <button onClick={uploadFile} className="bg-blue-600 text-white p-2 ml-2">
          Upload
        </button>
      </div>

      <div className="mt-5">
        <button onClick={getSummary} className="bg-green-600 text-white p-2">
          Get Summary
        </button>
        <p className="mt-3">{summary}</p>
      </div>

      <div className="mt-5">
        <input 
          type="text"
          placeholder="Ask AI about your report"
          className="border p-2"
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button onClick={askAI} className="bg-purple-600 text-white p-2 ml-2">
          Ask AI
        </button>
        <p className="mt-3">{chatResponse}</p>
      </div>
    </div>
  );
}
