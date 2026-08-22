import { useState, useEffect, useRef } from 'react';

/**
 * Custom hook for smooth ChatGPT-style typewriter effect.
 *
 * @param {string} fullText - The target string to type out.
 * @param {boolean} enabled - Whether the typewriter animation is enabled.
 */
export function useTypewriter(fullText = '', enabled = false) {
  const [displayedText, setDisplayedText] = useState(enabled ? '' : fullText);
  const [isTyping, setIsTyping] = useState(Boolean(enabled && fullText));
  const hasAnimatedRef = useRef(false);

  useEffect(() => {
    // If disabled or already animated, render full text immediately
    if (!enabled || !fullText || hasAnimatedRef.current) {
      setDisplayedText(fullText);
      setIsTyping(false);
      return;
    }

    // Split text by word tokens and whitespace tokens
    const tokens = fullText.match(/\S+|\s+/g) || [fullText];
    let currentIndex = 0;
    setDisplayedText('');
    setIsTyping(true);

    // Adaptive speed: faster for long responses, natural cadence for medium
    const totalTokens = tokens.length;
    const chunkSize = totalTokens > 300 ? 3 : totalTokens > 150 ? 2 : 1;
    const speedMs = totalTokens > 300 ? 10 : 14;

    const intervalId = setInterval(() => {
      currentIndex += chunkSize;
      if (currentIndex >= totalTokens) {
        setDisplayedText(fullText);
        setIsTyping(false);
        hasAnimatedRef.current = true;
        clearInterval(intervalId);
      } else {
        setDisplayedText(tokens.slice(0, currentIndex).join(''));
      }
    }, speedMs);

    return () => {
      clearInterval(intervalId);
    };
  }, [fullText, enabled]);

  const completeImmediately = () => {
    setDisplayedText(fullText);
    setIsTyping(false);
    hasAnimatedRef.current = true;
  };

  return { displayedText, isTyping, completeImmediately };
}
