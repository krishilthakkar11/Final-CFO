import { useState, useEffect, useCallback, useRef } from 'react';
import { useDashboard } from '../hooks/useDashboardData';
import * as api from '../services/api';
import AgentSidebar from '../components/agent/AgentSidebar';
import AgentChatArea from '../components/agent/AgentChatArea';

export default function AgentPage() {
  const { companies, selectedCompany, setSelectedCompany } = useDashboard();
  const companyId = selectedCompany?.company_id || selectedCompany?.id || null;

  const [conversations, setConversations] = useState([]);
  const [selectedConversation, setSelectedConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  // Increment this after every AI response to trigger AgentNav credit widget refresh
  const [usageRefreshKey, setUsageRefreshKey] = useState(0);
  const abortControllerRef = useRef(null);
  const isSendingRef = useRef(false);

  // Load conversations for the selected company or General mode
  const loadConversations = useCallback(async () => {
    try {
      const data = await api.getAgentConversations(companyId);
      if (Array.isArray(data)) {
        setConversations(data);
      } else {
        setConversations([]);
      }
    } catch (err) {
      console.error('Failed to load agent conversations:', err);
      setConversations([]);
    }
  }, [companyId]);

  useEffect(() => {
    loadConversations();
  }, [loadConversations]);

  // When company selection changes, reset active conversation and reload
  const handleCompanyChange = (company) => {
    setSelectedCompany(company);
    setSelectedConversation(null);
    setMessages([]);
  };

  // Load messages when selected conversation changes
  useEffect(() => {
    async function loadMessages() {
      if (!selectedConversation?.id) {
        setMessages([]);
        return;
      }
      try {
        const msgs = await api.getAgentMessages(selectedConversation.id);
        if (Array.isArray(msgs)) {
          setMessages(msgs);
        } else {
          setMessages([]);
        }
      } catch (err) {
        console.error('Failed to load messages for conversation:', err);
        setMessages([]);
      }
    }

    if (!isSendingRef.current) {
      loadMessages();
    }
  }, [selectedConversation?.id]);

  // Handle Select Conversation
  const handleSelectConversation = (conv) => {
    setSelectedConversation(conv);
    setMobileSidebarOpen(false);
  };

  // Handle New Chat
  const handleNewChat = () => {
    setSelectedConversation(null);
    setMessages([]);
    setMobileSidebarOpen(false);
  };

  // Handle Delete Conversation
  const handleDeleteConversation = async (convId) => {
    try {
      await api.deleteAgentConversation(convId);
      setConversations((prev) => prev.filter((c) => c.id !== convId));
      if (selectedConversation?.id === convId) {
        setSelectedConversation(null);
        setMessages([]);
      }
    } catch (err) {
      console.error('Failed to delete conversation:', err);
    }
  };

  // Handle Stop Generation
  const handleStopMessage = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
  };

  // Handle Send Message
  const handleSendMessage = async (prompt, agentType, files) => {
    const fileArray = Array.isArray(files) ? files : (files ? [files] : []);
    if (!prompt.trim() && fileArray.length === 0) return;

    const previewUrls = fileArray
      .map((f) => (f.type?.startsWith('image/') ? URL.createObjectURL(f) : null))
      .filter(Boolean);

    // Optimistically append user message to UI with image previews
    const optimisticUserMsg = {
      id: 'temp-' + Date.now(),
      role: 'user',
      content: prompt,
      agent_type: agentType,
      metadata: {
        file_names: fileArray.map((f) => f.name),
        preview_urls: previewUrls,
      },
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUserMsg]);
    setIsLoading(true);
    isSendingRef.current = true;

    const controller = new AbortController();
    abortControllerRef.current = controller;

    let fileRefs = [];
    if (fileArray.length > 0) {
      try {
        const uploadPromises = fileArray.map((f) =>
          api.uploadAgentFile(companyId, f, selectedConversation?.id || null)
        );
        const uploadResults = await Promise.all(uploadPromises);
        fileRefs = uploadResults.map((r) => r?.file_path).filter(Boolean);
      } catch (uploadErr) {
        console.error('Failed to upload attachments:', uploadErr);
      }
    }

    try {
      const res = await api.agentChat(
        companyId,
        prompt,
        agentType,
        selectedConversation?.id || null,
        fileRefs.length > 0 ? fileRefs : null,
        controller.signal
      );

      const assistantMsg = {
        id: 'msg-' + Date.now(),
        role: 'assistant',
        content: res.response || 'No response received.',
        agent_type: res.agent_used || agentType,
        metadata: res.metadata,
        created_at: new Date().toISOString(),
        animate: true,
      };

      setMessages((prev) => [...prev, assistantMsg]);

      // Refresh the credit widget in AgentNav
      setUsageRefreshKey((k) => k + 1);

      // If this was a new conversation, update state and reload conversations list
      if (!selectedConversation && res.conversation_id) {
        const newConv = {
          id: res.conversation_id,
          title: prompt.slice(0, 45),
          company_id: companyId,
        };
        setSelectedConversation(newConv);
        loadConversations();
      }
    } catch (err) {
      if (err.name === 'AbortError' || controller.signal.aborted) {
        const stopMsg = {
          id: 'msg-' + Date.now(),
          role: 'assistant',
          content: '⏹️ *Generation stopped by user.*',
          agent_type: agentType,
          created_at: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, stopMsg]);
      } else {
        console.error('Error in agent chat:', err);
        const errorMsg = {
          id: 'err-' + Date.now(),
          role: 'assistant',
          content: `❌ Error: ${err.message || 'Failed to connect to AI Agent service. Please try again.'}`,
          agent_type: agentType,
          created_at: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, errorMsg]);
      }
    } finally {
      setIsLoading(false);
      abortControllerRef.current = null;
      isSendingRef.current = false;
    }
  };

  return (
    <div className="flex h-screen w-full overflow-hidden bg-[#090d16] text-white">
      {/* Conversation Sidebar (270px) */}
      <AgentSidebar
        conversations={conversations}
        selectedConversation={selectedConversation}
        onSelectConversation={handleSelectConversation}
        onNewChat={handleNewChat}
        onDeleteConversation={handleDeleteConversation}
        mobileOpen={mobileSidebarOpen}
        onCloseMobile={() => setMobileSidebarOpen(false)}
      />

      {/* Main Chat Area */}
      <AgentChatArea
        selectedConversation={selectedConversation}
        messages={messages}
        isLoading={isLoading}
        selectedCompany={selectedCompany}
        companies={companies}
        onSelectCompany={handleCompanyChange}
        onSendMessage={handleSendMessage}
        onStopMessage={handleStopMessage}
        onToggleSidebar={() => setMobileSidebarOpen((prev) => !prev)}
        usageRefreshKey={usageRefreshKey}
      />
    </div>
  );
}
