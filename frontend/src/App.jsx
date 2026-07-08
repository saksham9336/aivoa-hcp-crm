import React from "react";
import LogInteractionForm from "./components/LogInteractionForm";
import ChatAssistant from "./components/ChatAssistant";

function App() {
  return (
    <div className="app-shell">
      <div className="app-title">Log HCP Interaction</div>
      <div className="layout">
        <div className="panel">
          <div className="panel-title">Interaction Details</div>
          <LogInteractionForm />
        </div>
        <div className="panel chat-panel">
          <div className="panel-title">AI Assistant — Log interaction via chat</div>
          <ChatAssistant />
        </div>
      </div>
    </div>
  );
}

export default App;
