"use client"

import { useEffect, useState } from 'react';

interface ConversationalInputProps {
    value?: string;
    placeholder: string;
    onChange?: (value: string) => void;
    onBlur?: (value: string) => void;
    className?: string;
    required?: boolean;
}

/**
 * Inline input that feels handwritten, not transactional
 * Embedded within prose with subtle underline
 */
export function ConversationalInput({
    value = '',
    placeholder,
    onChange,
    onBlur,
    className = '',
    required = false,
}: ConversationalInputProps) {
    const [isFocused, setIsFocused] = useState(false);
    const [localValue, setLocalValue] = useState(value);

    useEffect(() => {
        setLocalValue(value);
    }, [value]);

    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const newValue = e.target.value;
        setLocalValue(newValue);
        onChange?.(newValue);
    };

    const handleBlur = () => {
        setIsFocused(false);
        onBlur?.(localValue);
    };

    return (
        <span className="inline-block relative">
            <input
                type="text"
                value={localValue}
                onChange={handleChange}
                onFocus={() => setIsFocused(true)}
                onBlur={handleBlur}
                placeholder={placeholder}
                className={`
          inline-block
          min-w-[200px]
          px-2
          py-1
          bg-transparent
          border-0
          border-b-2
          ${isFocused ? 'border-terracotta' : 'border-stone-300'}
          ${localValue ? 'border-dashed' : 'border-dotted'}
          text-deep-charcoal
          font-serif
          text-lg
          placeholder:text-muted-foreground/40
          placeholder:italic
          focus:outline-none
          transition-all
          duration-ritual
          ${className}
        `}
                required={required}
            />
            {required && !localValue && (
                <span className="absolute -right-6 top-1/2 -translate-y-1/2 text-terracotta/40 text-sm">
                    *
                </span>
            )}
        </span>
    );
}
