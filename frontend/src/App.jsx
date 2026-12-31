import { useState, useEffect } from "react";

import JDMatcher from "./components/JDMatcher";
import ChatWindow from "./components/ChatWindow";
import ChatInput from "./components/ChatInput";

import "./App.css";
import { API_URL } from "./config";

const INITIAL_MESSAGES = [
  {
    role: "assistant",
    content:
      "Hi! I'm Aryan's AI Portfolio. Ask me anything about his skills, projects or experience.",
  },
];

function App() {
  const [messages, setMessages] = useState(() => {
    try {
      const savedMessages = localStorage.getItem("portfolio_messages");

      if (savedMessages) {
        const parsed = JSON.parse(savedMessages);

        if (Array.isArray(parsed) && parsed.length > 0) {
          return parsed;
        }
      }
    } catch (error) {
      console.error("Failed to restore messages:", error);
    }

    return INITIAL_MESSAGES;
  });

  const [conversationId, setConversationId] = useState(() => {
    return localStorage.getItem("portfolio_conversation_id");
  });

  const [conversations, setConversations] = useState([]);
  const [activeTab, setActiveTab] = useState("chat");

  const [loading, setLoading] = useState(false);

  // Save messages in browser
  useEffect(() => {
    localStorage.setItem("portfolio_messages", JSON.stringify(messages));
  }, [messages]);

  // Save active conversation ID
  useEffect(() => {
    if (conversationId) {
      localStorage.setItem("portfolio_conversation_id", conversationId);
    } else {
      localStorage.removeItem("portfolio_conversation_id");
    }
  }, [conversationId]);

  // Fetch all previous conversations
  async function refreshConversations() {
    try {
      const response = await fetch(`${API_URL}/conversations`);

      if (!response.ok) {
        throw new Error("Failed to fetch conversations");
      }

      const data = await response.json();

      setConversations(data.conversations);
    } catch (error) {
      console.error("Conversation list error:", error);
    }
  }

  // Load previous conversations when app opens
  useEffect(() => {
    refreshConversations();
  }, []);

  // Send question to backend
  async function handleSend(question) {
    if (loading) return;

    const assistantId = crypto.randomUUID();

    setMessages((previousMessages) => [
      ...previousMessages,
      {
        role: "user",
        content: question,
      },
      {
        id: assistantId,
        role: "assistant",
        content: "",
      },
    ]);

    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",

        headers: {
          "Content-Type": "application/json",
        },

        body: JSON.stringify({
          question,
          conversation_id: conversationId,
        }),
      });

      if (!response.ok) {
        throw new Error("Backend request failed");
      }

      const newConversationId = response.headers.get("X-Conversation-ID");

      if (newConversationId) {
        setConversationId(newConversationId);
      }

      if (!response.body) {
        throw new Error("Streaming is not supported");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();

        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        const events = buffer.split("\n\n");

        buffer = events.pop() || "";

        for (const event of events) {
          const dataLine = event
            .split("\n")
            .find((line) => line.startsWith("data: "));

          if (!dataLine) continue;

          const data = JSON.parse(dataLine.slice(6));

          if (data.content) {
            setMessages((previousMessages) =>
              previousMessages.map((message) =>
                message.id === assistantId
                  ? {
                      ...message,
                      content: message.content + data.content,
                    }
                  : message,
              ),
            );
          }

          if (data.error) {
            throw new Error(data.error);
          }
        }
      }

      await refreshConversations();
    } catch (error) {
      console.error("Chat error:", error);

      setMessages((previousMessages) =>
        previousMessages.map((message) =>
          message.id === assistantId
            ? {
                ...message,
                content: "Sorry, something went wrong. Please try again.",
              }
            : message,
        ),
      );
    } finally {
      setLoading(false);
    }
  }

  // Open an existing conversation
  async function openConversation(id) {
    if (loading) return;

    try {
      const response = await fetch(`${API_URL}/conversations/${id}/messages`);

      if (!response.ok) {
        throw new Error("Failed to load conversation");
      }

      const data = await response.json();

      setMessages(data.messages);
      setConversationId(data.conversation_id);
    } catch (error) {
      console.error("Load conversation error:", error);
      alert("Unable to load this conversation.");
    }
  }

  // Start a new conversation
  function handleNewChat() {
    if (loading) return;

    setMessages(INITIAL_MESSAGES);
    setConversationId(null);
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>Aryan's AI Portfolio</h1>
        <p>AI-powered portfolio assistant</p>
      </header>

      {/* Navigation Tabs */}
      <nav className="app-navigation">
        <button
          className={activeTab === "chat" ? "active-tab" : ""}
          onClick={() => setActiveTab("chat")}
        >
          AI Chat
        </button>

        <button
          className={activeTab === "jd" ? "active-tab" : ""}
          onClick={() => setActiveTab("jd")}
        >
          JD Matcher
        </button>
      </nav>

      {/* Conditional Rendering */}
      {activeTab === "chat" ? (
        <div className="app-main">
          <aside className="sidebar">
            <button
              className="new-chat-button"
              onClick={handleNewChat}
              disabled={loading}
            >
              + New Chat
            </button>

            <h3>Previous Conversations</h3>

            <div className="conversation-list">
              {conversations.map((conversation) => (
                <button
                  key={conversation.id}
                  className={`conversation-item ${
                    conversationId === conversation.id
                      ? "active-conversation"
                      : ""
                  }`}
                  onClick={() => openConversation(conversation.id)}
                  disabled={loading}
                  title={conversation.title}
                >
                  {conversation.title}
                </button>
              ))}

              {conversations.length === 0 && (
                <p className="empty-conversations">No previous conversations</p>
              )}
            </div>
          </aside>

          <main className="chat-container">
            <ChatWindow messages={messages} />

            <ChatInput onSend={handleSend} disabled={loading} />
          </main>
        </div>
      ) : (
        <JDMatcher />
      )}
    </div>
  );
}

export default App;
