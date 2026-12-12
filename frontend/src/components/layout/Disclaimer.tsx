import { ShieldAlert } from 'lucide-react';

export function Disclaimer() {
  return (
    <div className="bg-[#102E35] text-white text-xs py-2 px-4 border-b border-[#1E454E]">
      <div className="max-w-7xl mx-auto flex items-center justify-center gap-2 text-center">
        <ShieldAlert className="w-3.5 h-3.5 text-[#14B8A6] shrink-0" aria-hidden="true" />
        <span>
          HaqBridge helps you prepare and understand your application. It does not determine official
          eligibility or guarantee approval.
        </span>
      </div>
    </div>
  );
}
