import React, { useEffect } from "react";
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import { Check, Loader2, X } from "lucide-react";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger" | "warn";
type ButtonSize = "sm" | "md";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  loadingLabel?: string;
  saved?: boolean;
  savedLabel?: string;
}

const variantClasses: Record<ButtonVariant, string> = {
  primary:
    "btn-lift btn-primary-glow bg-[var(--accent-primary)] text-[var(--ink-on-accent)] border border-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] shadow-[var(--shadow-xs)] disabled:opacity-50 disabled:shadow-none",
  secondary:
    "btn-lift bg-[var(--bg-surface)] text-[var(--ink-primary)] border border-[var(--border-strong)] hover:border-[var(--accent-soft-border)] hover:bg-[var(--bg-hover)] shadow-[var(--shadow-xs)] disabled:opacity-50",
  ghost:
    "bg-transparent text-[var(--ink-secondary)] border border-transparent hover:bg-[var(--bg-subtle)] hover:text-[var(--ink-primary)] disabled:opacity-50",
  warn:
    "btn-lift bg-[var(--signal-warn)] text-white border border-[var(--signal-warn)] hover:brightness-110 shadow-[var(--shadow-xs)] disabled:opacity-50",
  danger:
    "btn-lift bg-[var(--signal-danger-soft)] text-[var(--signal-danger)] border border-[var(--signal-danger-border)] hover:brightness-95 disabled:opacity-50",
};

const sizeClasses: Record<ButtonSize, string> = {
  sm: "h-8 px-3 text-xs gap-1.5 rounded-lg",
  md: "h-9 px-4 text-[13px] gap-2 rounded-xl",
};

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      className,
      variant = "secondary",
      size = "md",
      type = "button",
      loading = false,
      loadingLabel,
      saved = false,
      savedLabel = "Salvo",
      disabled,
      children,
      ...props
    },
    ref
  ) => {
    const isSaved = !loading && saved;

    return (
      <button
        ref={ref}
        type={type}
        disabled={disabled || loading}
        className={cn(
          "btn-tactile inline-flex items-center justify-center font-medium whitespace-nowrap cursor-pointer disabled:cursor-not-allowed select-none",
          variantClasses[variant],
          sizeClasses[size],
          isSaved &&
            variant !== "danger" &&
            "!bg-[var(--signal-success)] !border-[var(--signal-success)] !text-white",
          className
        )}
        {...props}
      >
        {loading ? (
          <span className="inline-flex items-center gap-1.5">
            <Loader2 className="h-3.5 w-3.5 animate-spin [animation-duration:650ms]" strokeWidth={2} />
            <span>{loadingLabel ?? children}</span>
          </span>
        ) : isSaved ? (
          <span className="animate-check-pop inline-flex items-center gap-1.5">
            <Check className="h-3.5 w-3.5" strokeWidth={2.4} />
            <span>{savedLabel}</span>
          </span>
        ) : (
          children
        )}
      </button>
    );
  }
);
Button.displayName = "Button";

type BadgeTone = "neutral" | "accent" | "warn" | "danger" | "outline" | "success";

const badgeTones: Record<BadgeTone, string> = {
  neutral:
    "bg-[var(--bg-subtle)] text-[var(--ink-secondary)] border border-[var(--border-hairline)]",
  accent:
    "bg-[var(--accent-soft)] text-[var(--accent-soft-ink)] border border-[var(--accent-soft-border)]",
  success:
    "bg-[var(--signal-success-soft)] text-[var(--signal-success-ink)] border border-[var(--signal-success-border)]",
  warn:
    "bg-[var(--signal-warn-soft)] text-[var(--signal-warn-ink)] border border-[var(--signal-warn-border)]",
  danger:
    "bg-[var(--signal-danger-soft)] text-[var(--signal-danger)] border border-[var(--signal-danger-border)]",
  outline:
    "bg-transparent text-[var(--ink-secondary)] border border-[var(--border-strong)]",
};

export function Badge({
  children,
  tone = "neutral",
  className,
}: {
  children: React.ReactNode;
  tone?: BadgeTone;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-medium leading-tight whitespace-nowrap transition-[background-color,border-color,color] duration-150",
        badgeTones[tone],
        className
      )}
    >
      {children}
    </span>
  );
}

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, ...props }, ref) => (
    <input
      ref={ref}
      className={cn(
        "filter-interactive input-focus h-9 w-full rounded-xl border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-[13px] text-[var(--ink-primary)] placeholder:text-[var(--ink-muted)] focus:outline-none",
        className
      )}
      {...props}
    />
  )
);
Input.displayName = "Input";

export const Select = React.forwardRef<
  HTMLSelectElement,
  React.SelectHTMLAttributes<HTMLSelectElement>
>(({ className, children, ...props }, ref) => (
  <select
    ref={ref}
    className={cn(
      "filter-interactive input-focus h-9 rounded-xl border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-[13px] text-[var(--ink-primary)] focus:outline-none cursor-pointer",
      className
    )}
    {...props}
  >
    {children}
  </select>
));
Select.displayName = "Select";

export const Textarea = React.forwardRef<
  HTMLTextAreaElement,
  React.TextareaHTMLAttributes<HTMLTextAreaElement>
>(({ className, ...props }, ref) => (
  <textarea
    ref={ref}
    className={cn(
      "filter-interactive input-focus w-full rounded-xl border border-[var(--border-strong)] bg-[var(--bg-surface)] p-3 text-[13px] text-[var(--ink-primary)] placeholder:text-[var(--ink-muted)] leading-relaxed focus:outline-none",
      className
    )}
    {...props}
  />
));
Textarea.displayName = "Textarea";

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("skeleton-shimmer rounded-lg", className)} aria-hidden="true" />;
}

export function OperationProgressBar({
  active,
  label,
  className,
}: {
  active: boolean;
  label?: string;
  className?: string;
}) {
  if (!active) return null;
  return (
    <div
      className={cn(
        "animate-page-enter rounded-xl border border-[var(--accent-soft-border)] bg-[var(--accent-soft)] px-3.5 py-2.5 space-y-2",
        className
      )}
      role="status"
      aria-live="polite"
    >
      <div className="flex items-center gap-2 text-xs font-medium text-[var(--accent-soft-ink)]">
        <Loader2 className="h-3.5 w-3.5 animate-spin [animation-duration:650ms] shrink-0" strokeWidth={2} />
        <span>{label || "Processando operação..."}</span>
      </div>
      <div className="progress-track h-1.5 w-full rounded-full">
        <div className="progress-bar-indeterminate" />
      </div>
    </div>
  );
}

export function Modal({
  open,
  onClose,
  title,
  description,
  children,
  maxWidth = "max-w-2xl",
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  description?: string;
  children: React.ReactNode;
  maxWidth?: string;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--backdrop-color)] backdrop-blur-[2px] p-4 animate-backdrop-enter"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div
        className={cn(
          "animate-modal-enter w-full rounded-2xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] shadow-[var(--shadow-modal)] flex flex-col max-h-[90vh] overflow-hidden",
          maxWidth
        )}
      >
        <div className="flex items-start justify-between gap-4 border-b border-[var(--border-hairline)] px-6 py-4">
          <div>
            <h2 className="font-display text-lg font-semibold tracking-[-0.015em] text-[var(--ink-primary)] leading-snug">
              {title}
            </h2>
            {description && (
              <p className="mt-1 text-xs text-[var(--ink-secondary)]">{description}</p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar"
            className="btn-tactile rounded-xl p-1.5 text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)] hover:text-[var(--ink-primary)] cursor-pointer"
          >
            <X className="h-4 w-4" strokeWidth={1.75} />
          </button>
        </div>
        <div className="overflow-y-auto px-6 py-5">{children}</div>
      </div>
    </div>
  );
}

export function Drawer({
  open,
  onClose,
  children,
  ariaLabel,
}: {
  open: boolean;
  onClose: () => void;
  children: React.ReactNode;
  ariaLabel: string;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-40 flex justify-end bg-[var(--backdrop-color)] backdrop-blur-[2px] animate-backdrop-enter"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      role="dialog"
      aria-modal="true"
      aria-label={ariaLabel}
    >
      <div className="animate-drawer-enter flex h-full w-full max-w-[960px] flex-col rounded-l-2xl border-l border-[var(--border-hairline)] bg-[var(--bg-surface)] shadow-[var(--shadow-drawer)] overflow-hidden">
        {children}
      </div>
    </div>
  );
}
