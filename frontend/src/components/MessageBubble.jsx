function MessageBubble({ message, role }) {
  const isUser = role === "user";

  return (
    <div className={`message-row ${isUser ? "user-row" : "ai-row"}`}>
      <div className="message-bubble">
        <span className="message-role">{isUser ? "You" : "Aryan AI"}</span>

        <p>{message}</p>
      </div>
    </div>
  );
}

export default MessageBubble;
