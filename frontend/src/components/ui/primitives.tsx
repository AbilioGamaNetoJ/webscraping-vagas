import React, { useEffect } from "react";
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import { X } from "lucide-react";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger" | "warn";
type ButtonSize = "sm" | "md";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
}

const variantClasses: Record<ButtonVariant, string> = {
  primary:
    "bg-[var(--accent-primary)] text-white border border-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] disabled:opacity-50",
  secondary:
    "bg-[var(--bg-surface)] text-[var(--ink-primary)] border border-[var(--border-strong)] hover:bg-[var(--bg-subtle)] disabled:opacity-50",
  ghost:
    "bg-transparent text-[var(--ink-secondary)] border border-transparent hover:bg-[var(--bg-subtle)] hover:text-[var(--ink-primary)] disabled:opacity-50",
  warn:
    "bg-[var(--signal-warn)] text-white border border-[var(--signal-warn)] hover:opacity-90 disabled:opacity-50",
  danger:
    "bg-[var(--signal-danger-soft)] text-[var(--signal-danger)] border border-[#e5b8b8] hover:bg-[#f6d9d9] disabled:opacity-50",
};

const sizeClasses: Record<ButtonSize, string> = {
  sm: "h-8 px-2.5 text-xs gap-1.5",
  md: "h-9 px-3.5 text-[13px] gap-2",
};

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "secondary", size = "md", type = "button", ...props }, ref) => (
    <button
      ref={ref}
      type={type}
      className={cn(
        "btn-tactile inline-flex items-center justify-center rounded-[2px] font-medium whitespace-nowrap cursor-pointer disabled:cursor-not-allowed select-none",
        variantClasses[variant],
        sizeClasses[size],
        className
      )}
      {...props}
    />
  )
);
Button.displayName = "Button";

type BadgeTone = "neutral" | "accent" | "warn" | "danger" | "outline";

const badgeTones: Record<BadgeTone, string> = {
  neutral: "bg-[var(--bg-subtle)] text-[var(--ink-secondary)] border border-[var(--border-hairline)]",
  accent: "bg-[var(--accent-soft)] text-[var(--accent-soft-ink)] border border-[#b9dbc8]",
  warn: "bg-[var(--signal-warn-soft)] text-[var(--signal-warn-ink)] border border-[#ebd0c2]",
  danger: "bg-[var(--signal-danger-soft)] text-[var(--signal-danger)] border border-[#e8c3c3]",
  outline: "bg-transparent text-[var(--ink-secondary)] border border-[var(--border-strong)]",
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
        "inline-flex items-center gap-1 rounded-[2px] px-1.5 py-0.5 text-[11px] font-medium leading-tight whitespace-nowrap",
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
        "h-9 w-full rounded-[2px] border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2.5 text-[13px] text-[var(--ink-primary)] placeholder:text-[var(--ink-muted)] transition-[border-color] duration-150 focus:border-[var(--accent-primary)] focus:outline-none",
        className
      )}
      {...props}
    />
  )
);
Input.displayName = "Input";

export const Select = React.forwardRef<HTMLSelectElement, React.SelectHTMLAttributes<HTMLSelectElement>>(
  ({ className, children, ...props }, ref) => (
    <select
      ref={ref}
      className={cn(
        "h-9 rounded-[2px] border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2.5 text-[13px] text-[var(--ink-primary)] transition-[border-color] duration-150 focus:border-[var(--accent-primary)] focus:outline-none cursor-pointer",
        className
      )}
      {...props}
    >
      {children}
    </select>
  )
);
Select.displayName = "Select";

export const Textarea = React.forwardRef<
  HTMLTextAreaElement,
  React.TextareaHTMLAttributes<HTMLTextAreaElement>
>(({ className, ...props }, ref) => (
  <textarea
    ref={ref}
    className={cn(
      "w-full rounded-[2px] border border-[var(--border-strong)] bg-[var(--bg-surface)] p-2.5 text-[13px] text-[var(--ink-primary)] placeholder:text-[var(--ink-muted)] leading-relaxed transition-[border-color] duration-150 focus:border-[var(--accent-primary)] focus:outline-none",
      className
    )}
    {...props}
  />
));
Textarea.displayName = "Textarea";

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
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#141614]/45 p-4 animate-backdrop-enter"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div
        className={cn(
          "animate-modal-enter w-full rounded-[2px] border border-[var(--border-strong)] bg-[var(--bg-surface)] shadow-[0_18px_48px_rgba(16,35,27,0.18)] flex flex-col max-h-[90vh]",
          maxWidth
        )}
      >
        <div className="flex items-start justify-between gap-4 border-b border-[var(--border-hairline)] px-5 py-4">
          <div>
            <h2 className="font-display text-xl font-semibold text-[var(--ink-primary)] leading-tight">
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
            className="btn-tactile rounded-[2px] p-1 text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)] hover:text-[var(--ink-primary)] cursor-pointer"
          >
            <X className="h-4 w-4" strokeWidth={1.75} />
          </button>
        </div>
        <div className="overflow-y-auto px-5 py-4">{children}</div>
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
      className="fixed inset-0 z-40 flex justify-end bg-[#141614]/35 animate-backdrop-enter"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      role="dialog"
      aria-modal="true"
      aria-label={ariaLabel}
    >
      <div className="animate-drawer-enter flex h-full w-full max-w-[960px] flex-col border-l border-[var(--border-strong)] bg-[var(--bg-surface)] shadow-[-12px_0_40px_rgba(16,35,27,0.14)]">
        {children}
      </div>
    </div>
  );
}
