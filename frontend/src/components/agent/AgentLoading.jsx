import { useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';

const THINKING_LABELS = [
  'Thinking...',
  'Analyzing Query...',
  'Querying Financial Data...',
  'Calculating Metrics...',
  'Generating Response...',
];

export default function AgentLoading() {
  const [labelIndex, setLabelIndex] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setLabelIndex((prev) => (prev + 1) % THINKING_LABELS.length);
    }, 1800);
    return () => clearInterval(interval);
  }, []);

  const label = THINKING_LABELS[labelIndex];

  return (
    <div className="flex items-center gap-3 py-2 px-1">
      {/* Pulsing rings animation */}
      <div className="relative w-8 h-8 flex items-center justify-center shrink-0">
        {[0, 0.45, 0.9].map((delay, i) => (
          <motion.div
            key={i}
            className="absolute inset-0 rounded-full border border-sky-400/40"
            initial={{ scale: 0.3, opacity: 0.7 }}
            animate={{ scale: 1.8, opacity: 0 }}
            transition={{
              duration: 1.8,
              repeat: Infinity,
              delay,
              ease: 'easeOut',
            }}
          />
        ))}

        <motion.span
          className="w-2.5 h-2.5 rounded-full bg-gradient-to-br from-sky-400 to-indigo-500 shadow-[0_0_12px_rgba(56,189,248,0.6)]"
          animate={{ scale: [1, 1.25, 1] }}
          transition={{ duration: 1.6, repeat: Infinity, ease: 'easeInOut' }}
        />
      </div>

      {/* Cycling label with text animation */}
      <div className="flex overflow-hidden">
        <AnimatePresence mode="wait">
          <motion.div
            key={label}
            className="flex gap-[1px]"
            initial={{ opacity: 0, y: 5 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -5 }}
            transition={{ duration: 0.25, ease: 'easeOut' }}
          >
            {label.split('').map((ch, i) => (
              <motion.span
                key={i}
                className="text-[13px] font-medium tracking-wide text-sky-300/80"
                animate={{ opacity: [0.4, 1, 0.4] }}
                transition={{
                  duration: 1.4,
                  repeat: Infinity,
                  ease: 'easeInOut',
                  delay: i * 0.05,
                }}
              >
                {ch}
              </motion.span>
            ))}
          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  );
}
