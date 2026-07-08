import React, { useEffect, useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { v4 as uuidv4 } from "uuid";
import { sendChatMessage, addUserMessage, setSessionId } from "../store/chatSlice";

export default function ChatAssistant() {
  const dispatch = useDispatch();
  const { sessionId, messages, status } = useSelector((state) => state.chat);
  const [draft, setDraft] = useState("");
  const scrollRef = useRef(null);

  useEffect(() => {
    if (!sessionId) {
      dispatch(setSessionId(uuidv4()));
    }
  }, [sessionId, dispatch]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const handleSend = () => {
    const text = draft.trim();
    if (!text || !sessionId) return;
    dispatch(addUserMessage(text));
    dispatch(sendChatMessage({ sessionId, message: text }));
    setDraft("");
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <>
      <div className="chat-messages" ref={scrollRef}>
        {messages.length === 0 && (
          <div className="chat-empty-hint">
            Log interaction details here (e.g., "Met Dr. Smith, discussed Product X
            efficacy, positive sentiment, shared brochure") or ask for help.
          </div>
        )}
        {messages.map((m, idx) => (
          <div key={idx} className={`chat-bubble ${m.role}`}>
            {m.content}
            {m.toolCalls && m.toolCalls.length > 0 && (
              <span className="tool-tag">tools used: {m.toolCalls.join(", ")}</span>
            )}
          </div>
        ))}
        {status === "loading" && (
          <div className="chat-bubble assistant">Thinking…</div>
        )}
      </div>
      <div className="chat-input-row">
        <input
          type="text"
          placeholder="Describe interaction..."
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={handleKeyDown}
        />
        <button className="btn btn-primary" onClick={handleSend} disabled={status === "loading"}>
          Log
        </button>
      </div>
    </>
  );
}
