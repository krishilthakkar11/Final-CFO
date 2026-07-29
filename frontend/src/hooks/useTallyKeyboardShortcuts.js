import { useEffect } from 'react';

/**
 * Custom hook providing Tally-style keyboard shortcuts across the application.
 *
 * - ESC key: Operates as the Tally "Go Back" button.
 *   1. If an input/select/textarea is currently focused, blurs it first.
 *   2. If an `onEscape` callback is provided, calls it (e.g. to close a modal or navigate back).
 */
export function useTallyKeyboardShortcuts({ onEscape, activeModal } = {}) {
  useEffect(() => {
    function handleKeyDown(event) {
      if (event.key === 'Escape' || event.code === 'Escape') {
        const activeElement = document.activeElement;
        const isInput = activeElement && (
          activeElement.tagName === 'INPUT' ||
          activeElement.tagName === 'TEXTAREA' ||
          activeElement.tagName === 'SELECT'
        );

        if (isInput) {
          activeElement.blur();
          event.preventDefault();
          return;
        }

        if (typeof onEscape === 'function') {
          event.preventDefault();
          onEscape();
        }
      }
    }

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onEscape, activeModal]);
}
