import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { AlertTriangle, Loader2, RefreshCw } from 'lucide-react';

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'danger' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
}

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled,
  className = '',
  children,
  ...rest
}: ButtonProps) {
  const base =
    'inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0F766E] disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer';
  const variants = {
    primary: 'bg-[#0F766E] text-white hover:bg-[#0D655E] shadow-xs',
    secondary: 'bg-[#102E35] text-white hover:bg-[#163E47] shadow-xs',
    outline: 'bg-white text-[#0F172A] border border-[#E2E8F0] hover:bg-[#F8FAFC]',
    danger: 'bg-[#DC2626] text-white hover:bg-[#B91C1C]',
    ghost: 'bg-transparent text-[#475569] hover:bg-[#F1F5F9]',
  };
  const sizes = {
    sm: 'px-3 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-5 py-2.5 text-base',
  };
  return (
    <button
      disabled={disabled || loading}
      className={`${base} ${variants[variant]} ${sizes[size]} ${className}`}
      {...rest}
    >
      {loading && <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />}
      {children}
    </button>
  );
}

export function Card({
  children,
  className = '',
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div className={`bg-white rounded-xl border border-[#E2E8F0] shadow-xs ${className}`}>
      {children}
    </div>
  );
}

export function Badge({
  tone = 'neutral',
  children,
  className = '',
}: {
  tone?: 'neutral' | 'teal' | 'success' | 'warning' | 'error' | 'info';
  children: ReactNode;
  className?: string;
}) {
  const styles = {
    neutral: 'bg-[#F1F5F9] text-[#334155] border-[#E2E8F0]',
    teal: 'bg-[#F0FDFA] text-[#0F766E] border-[#99F6E4]',
    success: 'bg-[#F0FDF4] text-[#15803D] border-[#BBF7D0]',
    warning: 'bg-[#FFFBEB] text-[#B45309] border-[#FDE68A]',
    error: 'bg-[#FEF2F2] text-[#B91C1C] border-[#FECACA]',
    info: 'bg-[#EFF6FF] text-[#1D4ED8] border-[#BFDBFE]',
  };
  return (
    <span
      className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium border ${styles[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

export function LoadingState({
  stageMessage,
  detail,
}: {
  stageMessage: string;
  detail?: string;
}) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="flex items-start gap-3 rounded-xl border border-[#99F6E4] bg-[#F0FDFA] p-4 text-[#102E35]"
    >
      <Loader2 className="w-5 h-5 text-[#0F766E] animate-spin shrink-0 mt-0.5" aria-hidden="true" />
      <div>
        <p className="text-sm font-semibold">{stageMessage}</p>
        {detail && <p className="text-xs text-[#475569] mt-0.5">{detail}</p>}
      </div>
    </div>
  );
}

export function ErrorState({
  title = 'Action could not be completed',
  message,
  errorCode,
  retryable = false,
  onRetry,
}: {
  title?: string;
  message: string;
  errorCode?: string;
  retryable?: boolean;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] p-4 text-[#7F1D1D]"
    >
      <div className="flex items-start gap-3">
        <AlertTriangle className="w-5 h-5 text-[#DC2626] shrink-0 mt-0.5" aria-hidden="true" />
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-sm font-semibold">{title}</h3>
            {errorCode && (
              <span className="text-[11px] font-mono bg-white/80 px-2 py-0.5 rounded border border-[#FECACA]">
                {errorCode}
              </span>
            )}
          </div>
          <p className="text-sm mt-1 text-[#991B1B]">{message}</p>
          {retryable && onRetry && (
            <div className="mt-3">
              <Button variant="outline" size="sm" onClick={onRetry}>
                <RefreshCw className="w-3.5 h-3.5" aria-hidden="true" />
                Retry
              </Button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="rounded-xl border border-dashed border-[#CBD5E1] bg-white p-8 text-center">
      {icon && <div className="flex justify-center mb-3 text-[#64748B]">{icon}</div>}
      <h3 className="text-base font-semibold text-[#0F172A]">{title}</h3>
      <p className="text-sm text-[#64748B] mt-1 max-w-md mx-auto">{description}</p>
      {action && <div className="mt-4 flex justify-center">{action}</div>}
    </div>
  );
}
