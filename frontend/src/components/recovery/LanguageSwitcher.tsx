import { Languages } from 'lucide-react';
import type { SupportedLanguage } from '../../types';
import { Button } from '../common/UI';

const LANGUAGES: Array<{ code: SupportedLanguage; label: string }> = [
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'हिन्दी (Hindi)' },
  { code: 'kn', label: 'ಕನ್ನಡ (Kannada)' },
];

export function LanguageSwitcher({
  currentLanguage,
  loading,
  onSelectLanguage,
}: {
  currentLanguage: SupportedLanguage;
  loading: boolean;
  onSelectLanguage: (lang: SupportedLanguage) => Promise<void>;
}) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#102E35]">
        <Languages className="w-4 h-4 text-[#0F766E]" aria-hidden="true" />
        Explanation Language:
      </span>
      <div className="inline-flex rounded-lg border border-[#E2E8F0] bg-white p-0.5">
        {LANGUAGES.map((lang) => (
          <Button
            key={lang.code}
            size="sm"
            variant={currentLanguage === lang.code ? 'primary' : 'ghost'}
            disabled={loading}
            onClick={() => onSelectLanguage(lang.code)}
          >
            {lang.label}
          </Button>
        ))}
      </div>
    </div>
  );
}
