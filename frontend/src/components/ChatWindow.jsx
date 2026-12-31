import { useEffect, useRef } from "react";
import MessageBubble from "./MessageBubble";

function ChatWindow({ messages }) {
  const chatWindowRef = useRef(null);

  useEffect(() => {
    const chatWindow = chatWindowRef.current;

    if (chatWindow) {
      chatWindow.scrollTop = chatWindow.scrollHeight;
    }
  }, [messages]);

  return (
    <div className="chat-window" ref={chatWindowRef}>
      {messages.map((msg, index) => (
        <MessageBubble
          key={msg.id || index}
          message={msg.content}
          role={msg.role}
        />
      ))}
    </div>
  );
}

export default ChatWindow;
