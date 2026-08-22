import { useEffect, useRef } from 'react';
import AgentMessageBubble from './AgentMessageBubble';
import AgentLoading from './AgentLoading';
import { Sparkles, BarChart3, FileText, PieChart, ShieldAlert } from 'lucide-react';

const CFO_SUGGESTIONS = [
  {
    icon: <BarChart3 size={14} className="text-sky-400" />,
    label: 'June P&L Summary',
    query: 'Show me the Profit & Loss summary for June',
  },
  {
    icon: <PieChart size={14} className="text-indigo-400" />,
    label: 'Top 5 Overdue Debtors',
    query: 'Who are our top 5 sundry debtors and what are their balances?',
  },
  {
    icon: <FileText size={14} className="text-emerald-400" />,
    label: 'Generate Health Report',
    query: 'Generate a Monthly Financial Health Report for last month',
  },
  {
    icon: <ShieldAlert size={14} className="text-amber-400" />,
    label: 'Key Financial Ratios',
    query: 'What are our current ratio, quick ratio, and receivable days?',
  },
];

export default function AgentMessageList({ messages, isLoading, onSelectSuggestion }) {
  const bottomRef = useRef(null);
  const latestMessageRef = useRef(null);
  const prevMessagesCountRef = useRef(0);

  useEffect(() => {
    if (!messages || messages.length === 0) {
      prevMessagesCountRef.current = 0;
      return;
    }

    const isNewMessageAdded = messages.length > prevMessagesCountRef.current;
    const lastMsg = messages[messages.length - 1];

    requestAnimationFrame(() => {
      if (isLoading) {
        // When waiting for response, keep loading indicator visible
        bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
      } else if (lastMsg?.role === 'assistant' && lastMsg?.animate) {
        // Only for live newly generated responses: align viewport to top of response
        latestMessageRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      } else {
        // For loaded historical conversations or user messages: scroll naturally to bottom
        bottomRef.current?.scrollIntoView({ behavior: 'auto', block: 'end' });
      }
    });

    prevMessagesCountRef.current = messages.length;
  }, [messages, isLoading]);

  const isEmpty = !messages || messages.length === 0;

  return (
    <div className="flex-1 overflow-y-auto px-4 md:px-8 pt-4 pb-2 space-y-3.5 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
      {isEmpty ? (
        <div className="h-full min-h-[50vh] flex flex-col items-center justify-center text-center px-4 max-w-xl mx-auto">
          {/* Central Welcome Badge */}
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-sky-500/20 to-indigo-500/20 border border-sky-400/30 flex items-center justify-center mb-4 shadow-[0_0_20px_rgba(56,189,248,0.15)]">
            <Sparkles size={22} className="text-sky-400" />
          </div>

          <h1 className="text-xl md:text-2xl font-bold text-white tracking-tight mb-2">
            CFO Lens AI Assistant
          </h1>
          <p className="text-sm text-slate-400 leading-relaxed max-w-md mb-8">
            Ask any question about your company's P&L, balance sheet, cash flows, ledger balances, or request automated financial reports.
          </p>

          {/* Suggestion Chips */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 w-full">
            {CFO_SUGGESTIONS.map((item, idx) => (
              <button
                key={idx}
                onClick={() => onSelectSuggestion(item.query)}
                className="flex items-center gap-2.5 px-3.5 py-3 rounded-xl bg-white/[0.03] hover:bg-white/[0.07] border border-white/[0.08] hover:border-sky-500/40 text-left transition-all group"
              >
                <div className="p-1.5 rounded-lg bg-white/[0.04] group-hover:bg-white/[0.08] transition-colors">
                  {item.icon}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-xs font-semibold text-slate-200 group-hover:text-sky-300 transition-colors">
                    {item.label}
                  </div>
                  <div className="text-[11px] text-slate-500 truncate">
                    {item.query}
                  </div>
                </div>
              </button>
            ))}
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          {messages.map((msg, index) => {
            const isLast = index === messages.length - 1;
            return (
              <div
                key={msg.id || index}
                ref={isLast ? latestMessageRef : null}
                className="scroll-mt-4"
              >
                <AgentMessageBubble
                  role={msg.role}
                  content={msg.content}
                  agentType={msg.agent_type}
                  metadata={msg.metadata}
                  animate={msg.animate}
                />
              </div>
            );
          })}

          {isLoading && (
            <div className="scroll-mt-4">
              <AgentLoading />
            </div>
          )}
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
