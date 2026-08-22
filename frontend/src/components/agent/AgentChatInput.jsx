import { useState, useRef, useEffect } from 'react';
import { Zap, MessageSquare, BarChart3, FileText, Globe, FileDown, Paperclip, Send, Square, Mic, MicOff, X, Image as ImageIcon } from 'lucide-react';

const AGENTS = [
  { id: 'auto', label: 'Auto', icon: Zap },
  { id: 'financial', label: 'Financial', icon: BarChart3 },
  { id: 'report', label: 'Report', icon: FileText },
  { id: 'chat', label: 'Chat', icon: MessageSquare },
  { id: 'search', label: 'Search', icon: Globe },
  { id: 'pdf', label: 'PDF', icon: FileDown },
];


export default function AgentChatInput({ onSendMessage, onStop, isLoading, activeAgent, setActiveAgent, placeholderQuery }) {
  const [value, setValue] = useState('');
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [listening, setListening] = useState(false);
  const recognitionRef = useRef(null);
  const fileRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    if (placeholderQuery) {
      setValue(placeholderQuery);
      textareaRef.current?.focus();
    }
  }, [placeholderQuery]);

  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) return;

    const recognition = new SpeechRecognition();
    recognition.lang = 'en-US';
    recognition.interimResults = true;
    recognition.continuous = false;

    recognition.onresult = (event) => {
      let transcript = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        transcript += event.results[i][0].transcript;
      }
      setValue((prev) => (prev ? prev + ' ' + transcript : transcript));
    };

    recognition.onend = () => setListening(false);
    recognition.onerror = () => setListening(false);
    recognitionRef.current = recognition;
  }, []);

  const toggleMic = () => {
    if (!recognitionRef.current) {
      alert('Speech recognition is not supported in this browser.');
      return;
    }
    if (listening) {
      recognitionRef.current.stop();
      setListening(false);
    } else {
      recognitionRef.current.start();
      setListening(true);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleFileChange = (e) => {
    const files = Array.from(e.target.files || []);
    if (files.length > 0) {
      // Append files, max 5 files total
      setSelectedFiles((prev) => {
        const combined = [...prev, ...files];
        return combined.slice(0, 5);
      });
    }
    if (fileRef.current) fileRef.current.value = '';
  };

  const removeFile = (index) => {
    setSelectedFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const handleSubmit = () => {
    const text = value.trim();
    if ((!text && selectedFiles.length === 0) || isLoading) return;
    
    // If text is empty but files are attached, provide natural prompt
    const promptText = text || (selectedFiles.length > 0 ? "Attached files for document and analysis" : "");
    onSendMessage(promptText, activeAgent, selectedFiles);
    setValue('');
    setSelectedFiles([]);
  };

  const getPlaceholder = () => {
    if (activeAgent === 'pdf') {
      return "Paste or write any notes, data, or topic to compile into a PDF document... (Press Enter to send)";
    }
    if (activeAgent === 'report') {
      return "Request a financial report (e.g. Monthly Health, Expense Analysis, Board Summary)...";
    }
    if (activeAgent === 'search') {
      return "Search live internet, GST regulations, market news, or any external topic...";
    }
    if (activeAgent === 'financial') {
      return "Ask any question about P&L, balance sheet, cash flow, or ledger balances...";
    }
    return "Ask a financial question, paste text for PDF, or analyze numbers... (Press Enter to send)";
  };

  const handleInputChange = (e) => {
    setValue(e.target.value);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 110)}px`;
    }
  };

  return (
    <div className="w-full px-3 md:px-6 pt-1.5 pb-1.5 border-t border-white/[0.08] bg-[#0c1322]/95 backdrop-blur-md shrink-0">
      <div className="flex flex-col gap-1 bg-white/[0.03] border border-white/[0.08] hover:border-white/[0.14] rounded-xl px-3.5 pt-1.5 pb-1.5 transition-all shadow-md focus-within:border-sky-500/40 focus-within:shadow-[0_0_15px_rgba(56,189,248,0.08)]">
        {/* Agent Selector Micro Chips */}
        <div className="flex items-center gap-1 overflow-x-auto pb-0.5 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
          {AGENTS.map((agent) => {
            const isActive = activeAgent === agent.id;
            const Icon = agent.icon;
            return (
              <button
                key={agent.id}
                type="button"
                onClick={() => setActiveAgent(agent.id)}
                className={`flex-shrink-0 cursor-pointer inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-medium border transition-all ${
                  isActive
                    ? 'bg-gradient-to-r from-sky-500 to-indigo-600 text-white border-transparent shadow-[0_1px_8px_rgba(56,189,248,0.3)]'
                    : 'bg-white/[0.02] text-slate-400 border-white/[0.05] hover:bg-white/[0.06] hover:text-slate-200'
                }`}
              >
                <Icon size={11} className={isActive ? 'text-white' : 'text-slate-400'} />
                <span>{agent.label}</span>
              </button>
            );
          })}
        </div>

        {/* Selected Files Preview Bar */}
        {selectedFiles.length > 0 && (
          <div className="flex flex-wrap gap-1.5 py-0.5">
            {selectedFiles.map((file, idx) => {
              const isImg = file.type.startsWith('image/');
              const previewUrl = isImg ? URL.createObjectURL(file) : null;
              return (
                <div
                  key={idx}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-sky-500/30 bg-sky-500/10 px-2 py-1 text-[11px] text-slate-200 shadow-xs"
                >
                  {isImg && previewUrl ? (
                    <img
                      src={previewUrl}
                      alt="preview"
                      className="w-5 h-5 rounded object-cover border border-white/20"
                    />
                  ) : (
                    <FileText size={13} className="text-sky-400 shrink-0" />
                  )}
                  <div className="flex flex-col">
                    <span className="font-medium truncate max-w-[120px] text-white text-[11px]">{file.name}</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => removeFile(idx)}
                    className="p-0.5 text-slate-400 hover:text-red-400 transition-colors ml-0.5 cursor-pointer"
                    title="Remove file"
                  >
                    <X size={11} />
                  </button>
                </div>
              );
            })}
          </div>
        )}

        {/* Text Input Area (Compact with Auto-grow) */}
        <textarea
          ref={textareaRef}
          placeholder={getPlaceholder()}
          onChange={handleInputChange}
          onKeyDown={handleKeyDown}
          value={value}
          disabled={isLoading}
          rows={1}
          className="w-full bg-transparent outline-none resize-none text-[13.5px] text-slate-100 placeholder:text-slate-500 leading-normal [scrollbar-width:none] [&::-webkit-scrollbar]:hidden disabled:opacity-50 min-h-[26px] max-h-[110px] py-0.5"
        />

        {/* Bottom Actions: Attach, Mic, Send / Stop */}
        <div className="flex items-center justify-between pt-0.5">
          <div className="flex items-center gap-1">
            <input
              type="file"
              multiple
              accept=".pdf,image/*"
              hidden
              ref={fileRef}
              onChange={handleFileChange}
            />

            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              className="flex items-center justify-center w-7 h-7 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-white/[0.08] transition-colors cursor-pointer"
              title="Attach image(s) or financial PDF"
            >
              <Paperclip size={14} />
            </button>

            <button
              type="button"
              onClick={toggleMic}
              className={`flex items-center justify-center w-7 h-7 rounded-lg transition-colors cursor-pointer ${
                listening ? 'bg-red-500/20 text-red-400 border border-red-500/40 animate-pulse' : 'text-slate-400 hover:text-slate-200 hover:bg-white/[0.08]'
              }`}
              title={listening ? 'Listening... click to stop' : 'Voice input'}
            >
              {listening ? <Mic size={14} /> : <MicOff size={14} />}
            </button>
          </div>

          {isLoading ? (
            <button
              type="button"
              onClick={onStop}
              className="flex items-center justify-center w-7.5 h-7.5 rounded-lg bg-red-500/15 hover:bg-red-500/25 border border-red-500/40 text-red-400 hover:text-red-300 shadow-[0_0_12px_rgba(239,68,68,0.3)] transition-all cursor-pointer group active:scale-95"
              title="Stop generation"
            >
              <Square size={11} className="fill-current transition-transform group-hover:scale-110" />
            </button>
          ) : (
            <button
              type="button"
              disabled={(!value.trim() && selectedFiles.length === 0)}
              onClick={handleSubmit}
              className={`flex items-center justify-center w-7.5 h-7.5 rounded-lg transition-all ${
                (value.trim() || selectedFiles.length > 0)
                  ? 'bg-gradient-to-br from-sky-500 to-indigo-600 hover:from-sky-400 hover:to-indigo-500 text-white shadow-[0_0_12px_rgba(56,189,248,0.35)] cursor-pointer active:scale-95'
                  : 'bg-white/[0.04] text-slate-600 border border-white/[0.06] cursor-not-allowed'
              }`}
              title="Send message"
            >
              <Send size={13} />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
