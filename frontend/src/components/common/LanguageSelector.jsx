import { useLanguage } from '../../context/LanguageContext';
import { Globe } from 'lucide-react';

export default function LanguageSelector({ compact = false }) {
  const { language, setLanguage, allLanguages } = useLanguage();

  if (compact) {
    return (
      <button
        onClick={() => setLanguage(language === 'ASL' ? 'KSL' : 'ASL')}
        className="btn-icon flex items-center gap-1.5 text-sm"
        title={`Switch to ${language === 'ASL' ? 'KSL' : 'ASL'}`}
      >
        <Globe className="w-4 h-4" />
        <span className="font-medium">{allLanguages[language]?.flag} {language}</span>
      </button>
    );
  }

  return (
    <div className="flex items-center gap-2">
      <Globe className="w-4 h-4 text-gray-500" />
      <div className="flex rounded-lg border border-gray-300 overflow-hidden">
        {Object.entries(allLanguages).map(([code, details]) => (
          <button
            key={code}
            onClick={() => setLanguage(code)}
            className={`px-3 py-1.5 text-sm font-medium transition-all ${
              language === code
                ? 'bg-primary-600 text-white'
                : 'bg-white text-gray-600 hover:bg-gray-50'
            }`}
          >
            {details.flag} {code}
          </button>
        ))}
      </div>
    </div>
  );
}
