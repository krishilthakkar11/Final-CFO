import { useState } from 'react';
import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import {
  Copy,
  Check,
  ExternalLink,
  Bot,
  User,
  Download,
  FileText,
  Presentation,
  Languages,
  Loader2,
} from 'lucide-react';
import * as api from '../../services/api';
import { useTypewriter } from '../../hooks/useTypewriter';

export default function AgentMessageBubble({ role, content, agentType, metadata, animate = false }) {
  const isUser = role === 'user';
  const [copiedText, setCopiedText] = useState(false);
  const [copiedCode, setCopiedCode] = useState('');
  const [translatedText, setTranslatedText] = useState(metadata?.translations?.gu || '');
  const [currentLang, setCurrentLang] = useState('en');
  const [isTranslating, setIsTranslating] = useState(false);
  const [translationError, setTranslationError] = useState(null);

  // Typewriter effect for fresh assistant responses
  const { displayedText, isTyping } = useTypewriter(content, !isUser && Boolean(animate), 14, 2);

  const handleCopyMessage = async () => {
    const textToCopy = currentLang === 'gu' && translatedText ? translatedText : content;
    await navigator.clipboard.writeText(textToCopy);
    setCopiedText(true);
    setTimeout(() => setCopiedText(false), 2000);
  };

  const handleCopyCode = async (code) => {
    await navigator.clipboard.writeText(code);
    setCopiedCode(code);
    setTimeout(() => setCopiedCode(''), 2000);
  };

  const handleToggleLanguage = async () => {
    if (currentLang === 'gu') {
      setCurrentLang('en');
      return;
    }

    if (translatedText) {
      setCurrentLang('gu');
      return;
    }

    setIsTranslating(true);
    setTranslationError(null);
    try {
      const res = await api.translateMessage(content, 'gu');
      if (res && res.translated_text) {
        setTranslatedText(res.translated_text);
        setCurrentLang('gu');
      }
    } catch (err) {
      console.error('Translation failed:', err);
      setTranslationError('Translation failed. Please try again.');
      setTimeout(() => setTranslationError(null), 3000);
    } finally {
      setIsTranslating(false);
    }
  };

  const displayContent = currentLang === 'gu' && translatedText
    ? translatedText
    : (!isUser && animate ? displayedText : content);

  return (
    <div className={`flex gap-3 my-2 ${isUser ? 'justify-end' : 'justify-start'}`}>
      {/* Assistant Icon */}
      {!isUser && (
        <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-sky-500/20 to-indigo-500/20 border border-sky-500/30 flex items-center justify-center shrink-0 mt-1 shadow-sm">
          <Bot size={16} className="text-sky-400" />
        </div>
      )}

      {/* Message Bubble Container */}
      <div
        className={`relative group max-w-[92vw] md:max-w-[80%] px-4 py-3 rounded-2xl break-words leading-relaxed text-[14px] shadow-md transition-all ${
          isUser
            ? 'bg-gradient-to-br from-sky-600 to-indigo-700 text-white rounded-tr-xs shadow-sky-900/20'
            : 'bg-[#131b2e] border border-white/[0.08] text-slate-200 rounded-tl-xs shadow-black/20'
        }`}
      >
        {/* Top Header Bar with Translate & Copy for AI responses */}
        {!isUser && (
          <div className="flex items-center justify-between gap-2 pb-2.5 mb-2.5 border-b border-white/[0.06]">
            <div className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-400">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
              <span>AI Response</span>
            </div>

            <div className="flex items-center gap-1.5">
              {/* Gujarati / English Toggle Button */}
              <button
                onClick={handleToggleLanguage}
                disabled={isTranslating}
                className={`px-2.5 py-1 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all cursor-pointer shadow-xs ${
                  currentLang === 'gu'
                    ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40 hover:bg-amber-500/30'
                    : 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 hover:bg-emerald-500/25'
                }`}
                title={currentLang === 'gu' ? 'Switch back to English' : 'Translate response to Gujarati (ગુજરાતી)'}
              >
                {isTranslating ? (
                  <>
                    <Loader2 size={12} className="animate-spin text-sky-400" />
                    <span>Translating...</span>
                  </>
                ) : currentLang === 'gu' ? (
                  <>
                    <Languages size={13} className="text-amber-400" />
                    <span>View in English</span>
                  </>
                ) : (
                  <>
                    <Languages size={13} className="text-emerald-400" />
                    <span>Translate to ગુજરાતી</span>
                  </>
                )}
              </button>

              {/* Copy button */}
              <button
                onClick={handleCopyMessage}
                className="p-1.5 rounded-lg bg-white/[0.06] hover:bg-white/[0.12] text-slate-400 hover:text-slate-200 border border-white/[0.1] transition-all text-xs flex items-center justify-center cursor-pointer"
                title="Copy message"
              >
                {copiedText ? <Check size={13} className="text-emerald-400" /> : <Copy size={13} />}
              </button>
            </div>
          </div>
        )}

        {/* Translation Error Badge if any */}
        {translationError && (
          <div className="mb-2 text-[11px] text-rose-400 bg-rose-500/10 border border-rose-500/20 px-2.5 py-1 rounded-lg flex items-center justify-between">
            <span>{translationError}</span>
            <button onClick={() => setTranslationError(null)} className="text-rose-400 hover:text-rose-200 text-xs">✕</button>
          </div>
        )}

        {/* Attached Images Preview in Message */}
        {metadata?.preview_urls?.length > 0 && (
          <div className="flex flex-wrap gap-2 mb-2.5">
            {metadata.preview_urls.map((url, i) => (
              <a key={i} href={url} target="_blank" rel="noreferrer" className="block cursor-zoom-in">
                <img
                  src={url}
                  alt={`attachment-${i}`}
                  className="w-28 h-28 object-cover rounded-xl border border-white/25 shadow-md hover:opacity-95 transition-opacity"
                />
              </a>
            ))}
          </div>
        )}

        {/* Markdown Rendered Content */}
        <div className="relative">
          <Markdown
            remarkPlugins={[remarkGfm]}
            components={{
              h1: ({ children }) => <h1 className="text-lg font-bold text-white mt-3 mb-2">{children}</h1>,
              h2: ({ children }) => <h2 className="text-base font-semibold text-sky-200 mt-3 mb-2 pb-1 border-b border-white/[0.08]">{children}</h2>,
              h3: ({ children }) => <h3 className="text-sm font-semibold text-slate-200 mt-2 mb-1">{children}</h3>,
              p: ({ children }) => <p className="mb-2.5 last:mb-0 leading-relaxed">{children}</p>,
              ul: ({ children }) => <ul className="list-disc pl-5 space-y-1 my-2 text-slate-200">{children}</ul>,
              ol: ({ children }) => <ol className="list-decimal pl-5 space-y-1 my-2 text-slate-200">{children}</ol>,
              li: ({ children }) => <li className="leading-relaxed">{children}</li>,
              blockquote: ({ children }) => (
                <blockquote className="border-l-2 border-sky-400/60 pl-3 my-2 text-slate-300 bg-sky-500/5 py-1 rounded-r">
                  {children}
                </blockquote>
              ),
              table: ({ children }) => (
                <div className="overflow-x-auto my-3 rounded-xl border border-white/[0.1] bg-[#0c1220]/60">
                  <table className="min-w-full text-xs text-left divide-y divide-white/[0.08]">
                    {children}
                  </table>
                </div>
              ),
              thead: ({ children }) => <thead className="bg-white/[0.06] text-slate-300 font-semibold">{children}</thead>,
              th: ({ children }) => <th className="px-3.5 py-2.5 font-semibold text-slate-200 whitespace-nowrap">{children}</th>,
              td: ({ children }) => <td className="px-3.5 py-2 text-slate-300 border-t border-white/[0.05] whitespace-nowrap">{children}</td>,
              tr: ({ children }) => <tr className="hover:bg-white/[0.03] transition-colors">{children}</tr>,
              a: ({ href, children }) => {
                const isPdf = href && (href.endsWith('/pdf') || href.includes('/pdf'));
                const isPptx = href && (href.endsWith('/pptx') || href.includes('/pptx'));
                const baseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
                const resolvedHref = href?.startsWith('/api/v1')
                  ? `${baseUrl}${href.replace('/api/v1', '')}`
                  : href;

                if (isPdf) {
                  return (
                    <a
                      href={resolvedHref}
                      target="_blank"
                      rel="noreferrer"
                      download
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 my-1.5 rounded-lg bg-sky-500/20 hover:bg-sky-500/30 text-sky-300 border border-sky-500/40 text-xs font-semibold tracking-wide transition-all shadow-sm cursor-pointer"
                    >
                      <FileText size={13} className="text-sky-400" />
                      <span>{children}</span>
                      <Download size={13} />
                    </a>
                  );
                }
                if (isPptx) {
                  return (
                    <a
                      href={resolvedHref}
                      target="_blank"
                      rel="noreferrer"
                      download
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 my-1.5 rounded-lg bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 border border-amber-500/40 text-xs font-semibold tracking-wide transition-all shadow-sm cursor-pointer"
                    >
                      <Presentation size={13} className="text-amber-400" />
                      <span>{children}</span>
                      <Download size={13} />
                    </a>
                  );
                }
                return (
                  <a
                    href={resolvedHref}
                    target="_blank"
                    rel="noreferrer"
                    className="text-sky-400 hover:text-sky-300 underline underline-offset-2 inline-flex items-center gap-0.5 font-medium"
                  >
                    <span>{children}</span>
                    <ExternalLink size={11} className="inline ml-0.5 opacity-70" />
                  </a>
                );
              },
              code: ({ node, inline, className, children, ...props }) => {
                const match = /language-(\w+)/.exec(className || '');
                const codeString = String(children).replace(/\n$/, '');

                if (inline) {
                  return (
                    <code className="px-1.5 py-0.5 rounded bg-white/[0.08] text-sky-300 font-mono text-[13px] border border-white/[0.06]" {...props}>
                      {children}
                    </code>
                  );
                }

                const lang = match ? match[1] : '';

                return (
                  <div className="relative my-3 rounded-xl overflow-hidden border border-white/[0.08] bg-[#0d1424] group/code">
                    <div className="flex items-center justify-between px-3 py-1.5 bg-white/[0.04] border-b border-white/[0.06] text-[11px] text-slate-400 font-mono">
                      <span>{lang || 'code'}</span>
                      <button
                        type="button"
                        onClick={() => handleCopyCode(codeString)}
                        className="flex items-center gap-1 hover:text-slate-200 transition-colors cursor-pointer"
                        title="Copy code"
                      >
                        {copiedCode === codeString ? (
                          <>
                            <Check size={11} className="text-emerald-400" />
                            <span className="text-emerald-400">Copied</span>
                          </>
                        ) : (
                          <>
                            <Copy size={11} />
                            <span>Copy</span>
                          </>
                        )}
                      </button>
                    </div>
                    <SyntaxHighlighter
                      style={oneDark}
                      language={lang || 'text'}
                      PreTag="div"
                      customStyle={{
                        margin: 0,
                        padding: '12px 16px',
                        background: 'transparent',
                        fontSize: '13px',
                        lineHeight: '1.5',
                      }}
                      {...props}
                    >
                      {codeString}
                    </SyntaxHighlighter>
                  </div>
                );
              },
            }}
          >
            {displayContent}
          </Markdown>
          {isTyping && (
            <span
              className="inline-block w-2 h-4 bg-sky-400 align-middle ml-1 rounded-[1px] animate-pulse shadow-[0_0_8px_rgba(56,189,248,0.9)]"
              title="Generating..."
            />
          )}
        </div>

        {/* Metadata tag / Tools executed tag */}
        {!isUser && metadata?.tools_called?.length > 0 && (
          <div className="mt-2.5 pt-2 border-t border-white/[0.06] flex items-center gap-1.5 text-[10.5px] text-slate-400">
            <span className="text-slate-400">Data tools:</span>
            <div className="flex flex-wrap gap-1">
              {metadata.tools_called.map((tool, idx) => (
                <span
                  key={idx}
                  className="px-1.5 py-0.2 rounded bg-white/[0.06] text-sky-300 border border-white/[0.08] font-mono text-[10px]"
                >
                  {tool}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* User Icon */}
      {isUser && (
        <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-indigo-500 to-sky-600 flex items-center justify-center shrink-0 mt-1 shadow-sm text-white font-bold text-xs">
          <User size={15} />
        </div>
      )}
    </div>
  );
}
