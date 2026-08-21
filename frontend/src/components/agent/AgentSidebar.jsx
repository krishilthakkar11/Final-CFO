import { Plus, MessageSquare, Trash2, X, Bot, Sparkles } from 'lucide-react';

export default function AgentSidebar({
  conversations,
  selectedConversation,
  onSelectConversation,
  onNewChat,
  onDeleteConversation,
  mobileOpen,
  onCloseMobile,
}) {
  return (
    <>
      {/* Mobile Backdrop */}
      {mobileOpen && (
        <div
          onClick={onCloseMobile}
          className="md:hidden fixed inset-0 z-40 bg-black/60 backdrop-blur-sm transition-opacity"
        />
      )}

      {/* Sidebar Container */}
      <aside
        className={`fixed md:static inset-y-0 left-0 z-50 w-[270px] h-full shrink-0 bg-[#090d16] border-r border-white/[0.08] flex flex-col transition-transform duration-250 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'
        }`}
      >
        {/* Top Header */}
        <div className="flex items-center justify-between px-4 py-3.5 border-b border-white/[0.08]">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-sky-500 to-indigo-600 flex items-center justify-center shadow-md">
              <Bot size={15} className="text-white" />
            </div>
            <span className="text-[15px] font-bold text-white tracking-tight">
              AI Assistant
            </span>
          </div>

          <button
            onClick={onCloseMobile}
            className="md:hidden p-1 text-slate-400 hover:text-white"
          >
            <X size={16} />
          </button>
        </div>

        {/* New Chat Button */}
        <div className="p-3">
          <button
            onClick={onNewChat}
            className="w-full flex items-center justify-center gap-2 text-xs font-semibold text-white bg-gradient-to-r from-sky-500 via-indigo-600 to-sky-600 hover:opacity-95 rounded-xl py-2.5 px-3 transition-all shadow-[0_2px_12px_rgba(56,189,248,0.25)] cursor-pointer"
          >
            <Plus size={14} />
            <span>New Chat</span>
          </button>
        </div>

        {/* Recents Label */}
        <div className="px-4 pt-2 pb-1.5 flex items-center justify-between text-[10.5px] font-bold uppercase tracking-wider text-slate-500">
          <span>Recent Chats</span>
          <span className="text-[10px] text-slate-600 font-mono">
            {conversations?.length || 0}
          </span>
        </div>

        {/* Conversations List */}
        <div className="flex-1 overflow-y-auto px-2.5 pb-2 space-y-0.5 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
          {(!conversations || conversations.length === 0) ? (
            <div className="px-3 py-6 text-center text-xs text-slate-600 leading-relaxed">
              No conversations yet.<br />Start a new chat to query financial data.
            </div>
          ) : (
            conversations.map((conv) => {
              const isActive = selectedConversation?.id === conv.id;
              return (
                <div
                  key={conv.id}
                  onClick={() => onSelectConversation(conv)}
                  className={`group relative flex items-center gap-2.5 px-3 py-2.5 rounded-xl cursor-pointer transition-all ${
                    isActive
                      ? 'bg-sky-500/10 border border-sky-500/30 text-white shadow-sm'
                      : 'hover:bg-white/[0.04] border border-transparent text-slate-300'
                  }`}
                >
                  <div
                    className={`flex items-center justify-center shrink-0 w-6 h-6 rounded-lg ${
                      isActive ? 'bg-sky-500/20 text-sky-400' : 'bg-white/[0.04] text-slate-500'
                    }`}
                  >
                    <MessageSquare size={13} />
                  </div>

                  <span className="text-xs font-medium truncate flex-1 leading-snug">
                    {conv.title || 'Financial Query'}
                  </span>

                  {/* Delete button on hover */}
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteConversation(conv.id);
                    }}
                    className="opacity-0 group-hover:opacity-100 p-1 text-slate-500 hover:text-red-400 hover:bg-white/[0.08] rounded transition-all"
                    title="Delete chat"
                  >
                    <Trash2 size={13} />
                  </button>
                </div>
              );
            })
          )}
        </div>

        {/* Bottom Status Card */}
        <div className="p-3 border-t border-white/[0.08] bg-white/[0.01]">
          <div className="flex items-center gap-2 px-2 py-1.5 rounded-lg bg-sky-950/30 border border-sky-800/30 text-[11px] text-sky-300">
            <Sparkles size={13} className="text-sky-400 shrink-0" />
            <span className="truncate">Powered by LangGraph & Tally V2</span>
          </div>
        </div>
      </aside>
    </>
  );
}
