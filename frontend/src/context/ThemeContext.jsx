import { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { readFunctionalPreference, writeFunctionalPreference } from '../utils/consentStorage';

const ThemeContext = createContext(null);

const THEME_KEY = 'apex_theme';

export function ThemeProvider({ children }) {
  const [theme, setThemeState] = useState(() => {
    return readFunctionalPreference(THEME_KEY) || 'light';
  });

  const setTheme = useCallback((newTheme) => {
    setThemeState(newTheme);
    writeFunctionalPreference(THEME_KEY, newTheme);
  }, []);

  const toggleTheme = useCallback(() => {
    setTheme(theme === 'light' ? 'dark' : 'light');
  }, [theme, setTheme]);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  useEffect(() => {
    const persistCurrentPreference = (event) => {
      if (event.detail?.categories?.functional) {
        writeFunctionalPreference(THEME_KEY, theme);
      }
    };
    window.addEventListener('apex:consent-changed', persistCurrentPreference);
    return () => window.removeEventListener('apex:consent-changed', persistCurrentPreference);
  }, [theme]);

  return (
    <ThemeContext.Provider value={{ theme, setTheme, toggleTheme, isDark: theme === 'dark' }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useThemeContext() {
  const ctx = useContext(ThemeContext);
  if (!ctx) throw new Error('useThemeContext must be used within ThemeProvider');
  return ctx;
}

export default ThemeContext;
