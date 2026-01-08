"use client"

import { useState, useCallback } from 'react';
import { Upload } from 'lucide-react';

interface EmptyEaselProps {
    onImageUpload: (file: File) => void;
    className?: string;
}

export function EmptyEasel({ onImageUpload, className = '' }: EmptyEaselProps) {
    const [isDragging, setIsDragging] = useState(false);
    const [isHovering, setIsHovering] = useState(false);

    const handleDragEnter = useCallback((e: React.DragEvent) => {
        e.preventDefault();
        e.stopPropagation();
        setIsDragging(true);
    }, []);

    const handleDragLeave = useCallback((e: React.DragEvent) => {
        e.preventDefault();
        e.stopPropagation();
        setIsDragging(false);
    }, []);

    const handleDragOver = useCallback((e: React.DragEvent) => {
        e.preventDefault();
        e.stopPropagation();
    }, []);

    const handleDrop = useCallback((e: React.DragEvent) => {
        e.preventDefault();
        e.stopPropagation();
        setIsDragging(false);

        const files = Array.from(e.dataTransfer.files);
        const imageFile = files.find(file => file.type.startsWith('image/'));

        if (imageFile) {
            onImageUpload(imageFile);
        }
    }, [onImageUpload]);

    const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (file) {
            onImageUpload(file);
        }
    }, [onImageUpload]);

    return (
        <div className={`min-h-screen flex items-center justify-center px-8 ${className}`}>
            <div className="w-full max-w-4xl animate-ritual-fade">
                {/* Chapter Title */}
                <div className="text-center mb-editorial-massive">
                    <h1 className="text-5xl md:text-6xl font-serif font-normal text-midnight-indigo tracking-tight mb-4">
                        Your Studio Awaits
                    </h1>
                    <p className="text-lg md:text-xl text-muted-foreground font-light leading-relaxed max-w-2xl mx-auto">
                        Every masterpiece begins with a single image. Let's document your craft together.
                    </p>
                </div>

                {/* The Easel (Upload Frame) */}
                <div
                    className={`
            relative
            aspect-[4/3]
            border-2
            ${isDragging ? 'border-terracotta bg-terracotta/5' : 'border-dashed border-stone-300 bg-white/50'}
            rounded-lg
            transition-all duration-ritual
            ${isHovering ? 'scale-[1.01]' : 'scale-100'}
            cursor-pointer
            group
          `}
                    onDragEnter={handleDragEnter}
                    onDragLeave={handleDragLeave}
                    onDragOver={handleDragOver}
                    onDrop={handleDrop}
                    onMouseEnter={() => setIsHovering(true)}
                    onMouseLeave={() => setIsHovering(false)}
                    onClick={() => document.getElementById('file-input')?.click()}
                >
                    {/* Matting Effect (Inner Frame) */}
                    <div className="absolute inset-6 md:inset-12 border border-stone-200 rounded-sm pointer-events-none" />

                    {/* Ambient Shadow */}
                    <div className="absolute inset-0 shadow-[0_2px_8px_rgba(0,0,0,0.04),0_1px_2px_rgba(0,0,0,0.02)] rounded-lg pointer-events-none" />

                    {/* Content */}
                    <div className="absolute inset-0 flex flex-col items-center justify-center gap-6 p-8">
                        {/* Icon */}
                        <div className={`
              w-20 h-20 rounded-full 
              ${isDragging ? 'bg-terracotta/20' : 'bg-stone-100'}
              flex items-center justify-center
              transition-all duration-ritual
              ${isHovering ? 'scale-110' : 'scale-100'}
            `}>
                            <Upload className={`
                w-10 h-10 
                ${isDragging ? 'text-terracotta' : 'text-stone-400'}
                transition-colors duration-ritual
              `} />
                        </div>

                        {/* Copy */}
                        <div className="text-center space-y-2">
                            <p className="text-xl font-serif text-deep-charcoal">
                                {isDragging ? 'Release to place your work' : 'Place your work here'}
                            </p>
                            <p className="text-sm text-muted-foreground font-light">
                                Drag an image or click to browse
                            </p>
                        </div>

                        {/* Supported Formats */}
                        <p className="text-xs text-muted-foreground/60 uppercase tracking-wider">
                            JPG, PNG, or WEBP
                        </p>
                    </div>

                    {/* Hidden File Input */}
                    <input
                        id="file-input"
                        type="file"
                        accept="image/jpeg,image/png,image/webp"
                        onChange={handleFileSelect}
                        className="hidden"
                    />
                </div>

                {/* Guidance Note */}
                <div className="text-center mt-editorial-generous">
                    <p className="text-sm text-muted-foreground font-light italic">
                        Choose your best image—one that shows the detail and care of your craftsmanship.
                    </p>
                </div>
            </div>
        </div>
    );
}
