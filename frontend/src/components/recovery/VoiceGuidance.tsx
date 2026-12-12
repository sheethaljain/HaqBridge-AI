import { useEffect, useState } from 'react';
import { Pause, Play, Square, Volume2 } from 'lucide-react';
import type { SupportedLanguage } from '../../types';
import { Badge, Button } from '../common/UI';

const LANG_PREFIX: Record<SupportedLanguage, string> = {
  en: 'en',
  hi: 'hi',
  kn: 'kn',
};

export function VoiceGuidance({
  textToRead,
  language,
}: {
  textToRead: string;
  language: SupportedLanguage;
}) {
  const [supported, setSupported] = useState(false);
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [speaking, setSpeaking] = useState(false);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
      setSupported(false);
      return;
    }
    setSupported(true);
    const loadVoices = () => {
      setVoices(window.speechSynthesis.getVoices());
    };
    loadVoices();
    window.speechSynthesis.addEventListener?.('voiceschanged', loadVoices);
    return () => {
      window.speechSynthesis.cancel();
      window.speechSynthesis.removeEventListener?.('voiceschanged', loadVoices);
    };
  }, []);

  const matchingVoice = voices.find((v) =>
    v.lang.toLowerCase().startsWith(LANG_PREFIX[language]),
  );

  const handlePlay = () => {
    if (!supported || !textToRead.trim()) return;
    if (paused) {
      window.speechSynthesis.resume();
      setPaused(false);
      setSpeaking(true);
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(textToRead);
    if (matchingVoice) {
      utterance.voice = matchingVoice;
      utterance.lang = matchingVoice.lang;
    }
    utterance.onend = () => {
      setSpeaking(false);
      setPaused(false);
    };
    utterance.onerror = () => {
      setSpeaking(false);
      setPaused(false);
    };
    setSpeaking(true);
    setPaused(false);
    window.speechSynthesis.speak(utterance);
  };

  const handlePause = () => {
    if (!supported) return;
    window.speechSynthesis.pause();
    setPaused(true);
    setSpeaking(false);
  };

  const handleStop = () => {
    if (!supported) return;
    window.speechSynthesis.cancel();
    setSpeaking(false);
    setPaused(false);
  };

  if (!supported) {
    return (
      <Badge tone="neutral">
        Browser speech synthesis unavailable (text remains readable below)
      </Badge>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-2 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2">
      <Volume2 className="w-4 h-4 text-[#0F766E]" aria-hidden="true" />
      <span className="text-xs font-medium text-[#102E35]">Voice Guidance:</span>
      {!matchingVoice && language !== 'en' ? (
        <span className="text-xs text-[#B45309]">
          No {language === 'hi' ? 'Hindi' : 'Kannada'} voice installed in this browser; readable text is available below.
        </span>
      ) : (
        <>
          <Button size="sm" variant="outline" onClick={handlePlay} disabled={speaking}>
            <Play className="w-3.5 h-3.5" aria-hidden="true" />
            {paused ? 'Resume' : 'Read Aloud'}
          </Button>
          <Button size="sm" variant="outline" onClick={handlePause} disabled={!speaking}>
            <Pause className="w-3.5 h-3.5" aria-hidden="true" />
            Pause
          </Button>
          <Button size="sm" variant="outline" onClick={handleStop} disabled={!speaking && !paused}>
            <Square className="w-3.5 h-3.5" aria-hidden="true" />
            Stop
          </Button>
          {matchingVoice && (
            <span className="text-[11px] text-[#64748B]">Voice: {matchingVoice.name}</span>
          )}
        </>
      )}
    </div>
  );
}
