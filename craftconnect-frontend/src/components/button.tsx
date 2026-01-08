"use client"

import { type ButtonHTMLAttributes, forwardRef, type ReactNode } from "react"
import { cn } from "@/lib/utils"

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "outline" | "disabled"
  children: ReactNode
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ variant = "primary", disabled, onClick, children, className, ...props }, ref) => {
    const baseStyles =
      "inline-flex items-center justify-center rounded-xl font-semibold transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-offset-2 disabled:opacity-40 disabled:cursor-not-allowed disabled:transform-none"

    const variants = {
      primary:
        "bg-gradient-to-r from-[#D2691E] to-[#FF6347] text-white hover:from-[#B8551A] hover:to-[#E5533D] focus:ring-[#D2691E] active:scale-[0.98] hover:scale-[1.02] shadow-md",
      secondary:
        "bg-gradient-to-r from-[#008B8B] to-[#20B2AA] text-white hover:from-[#006B6B] hover:to-[#1A9B99] focus:ring-[#008B8B] active:scale-[0.98] hover:scale-[1.02] shadow-md",
      outline:
        "border-2 border-[#D2691E] text-[#D2691E] bg-transparent hover:bg-[#D2691E] hover:text-white focus:ring-[#D2691E] active:scale-[0.98] hover:scale-[1.02]",
      disabled: "bg-gray-300 text-gray-500 cursor-not-allowed opacity-40",
    }

    const sizeStyles = "px-6 py-3 text-sm"

    return (
      <button
        ref={ref}
        disabled={disabled || variant === "disabled"}
        onClick={onClick}
        className={cn(baseStyles, variants[disabled ? "disabled" : variant], sizeStyles, className)}
        {...props}
      >
        {children}
      </button>
    )
  },
)

Button.displayName = "Button"
