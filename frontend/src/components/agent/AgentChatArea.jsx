import { useState } from 'react';
import AgentNav from './AgentNav';
import AgentMessageList from './AgentMessageList';
import AgentChatInput from './AgentChatInput';

export default function AgentChatArea({
  selectedConversation,
  messages,
  isLoading,
  selectedCompany,
  companies,
  onSelectCompany,
  onSendMessage,
  onStopMessage,
  onToggleSidebar,
  usageRefreshKey,
}) {
  const [activeAgent, setActiveAgent] = useState('auto');
  const [placeholderQuery, setPlaceholderQuery] = useState('');

  const handleSelectSuggestion = (query) => {
    setPlaceholderQuery(query);
  };

  const handleSend = (text, agent, file) => {
    setPlaceholderQuery('');
    onSendMessage(text, agent, file);
  };

  return (
    <div className="flex-1 flex flex-col h-full min-w-0 bg-[#0a0f1d] relative overflow-hidden">
      {/* Background ambient lighting */}
      <div className="absolute top-[-10%] right-[-10%] w-[500px] h-[500px] bg-sky-500/10 rounded-full filter blur-[140px] pointer-events-none" />
      <div className="absolute bottom-[-10%] left-[-10%] w-[450px] h-[450px] bg-indigo-600/10 rounded-full filter blur-[140px] pointer-events-none" />

      {/* Top Navigation */}
      <AgentNav
        selectedConversation={selectedConversation}
        messagesCount={messages?.length || 0}
        selectedCompany={selectedCompany}
        companies={companies}
        onSelectCompany={onSelectCompany}
        onToggleSidebar={onToggleSidebar}
        activeAgent={activeAgent}
        usageRefreshKey={usageRefreshKey}
      />

      {/* Messages Scroll Area */}
      <AgentMessageList
        messages={messages}
        isLoading={isLoading}
        onSelectSuggestion={handleSelectSuggestion}
      />

      {/* Bottom Input Area */}
      <AgentChatInput
        onSendMessage={handleSend}
        onStop={onStopMessage}
        isLoading={isLoading}
        activeAgent={activeAgent}
        setActiveAgent={setActiveAgent}
        placeholderQuery={placeholderQuery}
      />
    </div>
  );
}
