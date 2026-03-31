import { createContext, useContext, useState, useCallback, useEffect } from 'react';
import { languageAPI } from '../api/language';
import { useAuth } from './AuthContext';

const LanguageContext = createContext(null);

const LANGUAGE_DETAILS = {
  ASL: { name: 'American Sign Language', flag: '🇺🇸', short: 'ASL' },
  KSL: { name: 'Kenyan Sign Language', flag: '🇰🇪', short: 'KSL' },
};

export function LanguageProvider({ children }) {
  const { user, isAuthenticated, updateUser } = useAuth();
  const [language, setLanguageState] = useState(
    user?.language_preference || 'ASL'
  );

  // Sync with user preference
  useEffect(() => {
    if (user?.language_preference) {
      setLanguageState(user.language_preference);
    }
  }, [user?.language_preference]);

  const setLanguage = useCallback(
    async (lang) => {
      setLanguageState(lang);
      if (isAuthenticated) {
        try {
          await languageAPI.setLanguage(lang);
          updateUser({ language_preference: lang });
        } catch {
          // still update locally
        }
      }
    },
    [isAuthenticated, updateUser]
  );

  const value = {
    language,
    setLanguage,
    languageDetails: LANGUAGE_DETAILS[language] || LANGUAGE_DETAILS.ASL,
    allLanguages: LANGUAGE_DETAILS,
  };

  return (
    <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>
  );
}

export const useLanguage = () => {
  const context = useContext(LanguageContext);
  if (!context)
    throw new Error('useLanguage must be used within LanguageProvider');
  return context;
};
