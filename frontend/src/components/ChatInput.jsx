import { useState } from "react";

function ChatInput({ onSend, disabled }) {
  const [question, setQuestion] = useState("");

  function handleSubmit(event) {
    event.preventDefault();

    const trimmedQuestion = question.trim();

    if (!trimmedQuestion) return;

    onSend(trimmedQuestion);
    setQuestion("");
  }

  return (
    <form className="chat-input-container" onSubmit={handleSubmit}>
      <input
        type="text"
        value={question}
        onChange={(event) => setQuestion(event.target.value)}
        placeholder="Ask me anything about Aryan..."
      />

      <button type="submit" disabled={disabled}>
        {disabled ? "Thinking..." : "Send"}
      </button>
    </form>
  );
}

export default ChatInput;
