import { useState } from "react";
import { Bot, X, Send, Maximize2, Minimize2, Loader2, Play, User, MessageSquare } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../store/auth";
import { useMutation } from "@tanstack/react-query";
import "./copilot.css";

export default function AICopilot() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<{role: 'user' | 'bot', text: string}[]>([
    { role: 'bot', text: 'مرحباً! أنا مساعدك الذكي 🤖. كيف يمكنني مساعدتك في تحليل بياناتك اليوم؟' }
  ]);
  const [input, setInput] = useState("");

  const chatMutation = useMutation({
    mutationFn: (msg: string) => api.post("/copilot/chat", { message: msg, context: {} }).then((r) => r.data),
    onSuccess: (data: { reply: string }) => {
      setMessages((prev) => [...prev, { role: 'bot', text: data.reply }]);
    },
    onError: () => {
      setMessages(prev => [...prev, { role: 'bot', text: 'عذراً، حدث خطأ في الاتصال بالخادم.' }]);
    }
  });

  const handleSend = () => {
    if (!input.trim()) return;
    setMessages(prev => [...prev, { role: 'user', text: input }]);
    chatMutation.mutate(input);
    setInput("");
  };

  return (
    <>
      {/* Floating Button */}
      {!isOpen && (
        <button className="copilot-fab" onClick={() => setIsOpen(true)}>
          <Bot size={24} />
        </button>
      )}

      {/* Chat Window */}
      {isOpen && (
        <div className="copilot-window">
          <div className="copilot-header">
            <div className="copilot-title">
              <Bot size={20} />
              <span>AI Copilot</span>
            </div>
            <button className="btn-close" onClick={() => setIsOpen(false)}>
              <X size={18} />
            </button>
          </div>
          
          <div className="copilot-body">
            {messages.map((msg, idx) => (
              <div key={idx} className={`chat-bubble ${msg.role}`}>
                <div className="chat-avatar">
                  {msg.role === 'bot' ? <Bot size={14} /> : <User size={14} />}
                </div>
                <div className="chat-text">{msg.text}</div>
              </div>
            ))}
            {chatMutation.isPending && (
              <div className="chat-bubble bot">
                <div className="chat-avatar"><Bot size={14} /></div>
                <div className="chat-text typing">... يكتب</div>
              </div>
            )}
          </div>

          <div className="copilot-footer">
            <input 
              type="text" 
              placeholder="اسألني عن أي شيء في بياناتك..." 
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSend()}
            />
            <button className="btn-send" onClick={handleSend} disabled={!input.trim() || chatMutation.isPending}>
              <Send size={18} />
            </button>
          </div>
        </div>
      )}
    </>
  );
}
