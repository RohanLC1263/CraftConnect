"use client"

import { useState, useCallback, useEffect } from 'react';
import { Upload } from 'lucide-react';
import { useTranslation } from 'react-i18next';

interface EmptyEaselProps {
    onImageUpload: (file: File) => void;
    initialImage?: string;
    isAnalyzing?: boolean;
    className?: string;
}

const RITUAL_STEPS = [
    "studio.ritual.s1",
    "studio.ritual.s2",
    "studio.ritual.s3",
    "studio.ritual.s4",
    "studio.ritual.s5"
];

export function EmptyEasel({ onImageUpload, initialImage, isAnalyzing = false, className = '' }: EmptyEaselProps) {
    const [isDragging, setIsDragging] = useState(false);
    const [isHovering] = useState(false);
    const [ritualStep, setRitualStep] = useState(0);

    // Cycle through ritual steps when analyzing
    useEffect(() => {
        if (!isAnalyzing) {
            setRitualStep(0);
            return;
        }

        const interval = setInterval(() => {
            setRitualStep((prev) => (prev + 1) % RITUAL_STEPS.length);
        }, 3000); // Change step every 3 seconds

        return () => clearInterval(interval);
    }, [isAnalyzing]);

    const { t } = useTranslation();

    // Derived text for display
    const currentRitualText = isAnalyzing
        ? t(RITUAL_STEPS[ritualStep] || 'studio.ritual.underway')
        : t('studio.ritual.underway');

    const handleDragEnter = useCallback((e: React.DragEvent) => {
        if (initialImage) return;
        e.preventDefault();
        e.stopPropagation();
        setIsDragging(true);
    }, [initialImage]);

    const handleDragLeave = useCallback((e: React.DragEvent) => {
        if (initialImage) return;
        e.preventDefault();
        e.stopPropagation();
        setIsDragging(false);
    }, [initialImage]);

    const handleDragOver = useCallback((e: React.DragEvent) => {
        if (initialImage) return;
        e.preventDefault();
        e.stopPropagation();
    }, [initialImage]);

    const handleDrop = useCallback((e: React.DragEvent) => {
        if (initialImage) return;
        e.preventDefault();
        e.stopPropagation();
        setIsDragging(false);

        const files = Array.from(e.dataTransfer.files);
        const imageFile = files.find(file => file.type.startsWith('image/'));

        if (imageFile) {
            onImageUpload(imageFile);
        }
    }, [onImageUpload, initialImage]);

    const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (file) {
            onImageUpload(file);
        }
    }, [onImageUpload]);

    return (
        <div className={`flex flex-col items-center px-6 ${className}`}>
            <div className="w-full max-w-5xl animate-ritual-fade">
                {/* Chapter Title - Massive but tight to top */}
                <div className="text-center mb-6">
                    <h1 className="text-6xl md:text-7xl font-serif font-normal text-midnight-indigo tracking-tight mb-4">
                        {initialImage ? t('studio.landing.masterpiece') : t('studio.landing.title')}
                    </h1>
                    <p className="text-xl md:text-2xl text-muted-foreground font-light leading-relaxed max-w-3xl mx-auto">
                        {initialImage
                            ? currentRitualText
                            : t('studio.landing.subtitle')}
                    </p>
                </div>

                {/* The Easel (Upload Frame or Image Display) */}
                <div
                    className={`
            relative
            aspect-[16/9] md:aspect-[2/1]
            border-2
            ${isDragging ? 'border-terracotta bg-terracotta/5' : 'border-stone-200 bg-white/50'}
            ${!initialImage ? 'border-dashed cursor-pointer hover:scale-[1.01]' : 'border-solid p-4'}
            rounded-xl
            transition-all duration-ritual
            group
            shadow-sm
          `}
                    onDragEnter={handleDragEnter}
                    onDragLeave={handleDragLeave}
                    onDragOver={handleDragOver}
                    onDrop={handleDrop}
                    onClick={() => !initialImage && document.getElementById('file-input')?.click()}
                >
                    {/* Ambient Shadow */}
                    <div className="absolute inset-0 shadow-[0_2px_8px_rgba(0,0,0,0.04),0_1px_2px_rgba(0,0,0,0.02)] rounded-lg pointer-events-none" />

                    {initialImage ? (
                        // View Mode
                        <div className="absolute inset-4 rounded overflow-hidden bg-stone-100">
                            <img
                                src={initialImage}
                                alt="Project Source"
                                className={`w-full h-full object-contain transition-opacity duration-1000 ${isAnalyzing ? 'opacity-90 grayscale-[20%]' : 'opacity-100'}`}
                            />
                            {/* Ritual Overlay (Pulse) */}
                            {isAnalyzing && (
                                <div className="absolute inset-0 bg-terracotta/5 animate-pulse pointer-events-none" />
                            )}
                        </div>
                    ) : (
                        // Upload Mode
                        <>
                            {/* Matting Effect (Inner Frame) */}
                            <div className="absolute inset-6 md:inset-10 border border-stone-200 rounded-sm pointer-events-none" />

                            {/* Content */}
                            <div className="absolute inset-0 flex flex-col items-center justify-center gap-6 p-10">
                                {/* Icon */}
                                <div className={`
                    w-20 h-20 rounded-full 
                    ${isDragging ? 'bg-terracotta/20' : 'bg-stone-100'}
                    flex items-center justify-center
                    transition-all duration-ritual
                    ${isHovering ? 'scale-110' : 'scale-100'}
                    `}>
                                    <Upload className={`
                        w-8 h-8 
                        ${isDragging ? 'text-terracotta' : 'text-stone-400'}
                        transition-colors duration-ritual
                    `} />
                                </div>

                                {/* Copy */}
                                <div className="text-center space-y-1">
                                    <p className="text-lg font-serif text-deep-charcoal">
                                        {isDragging ? t('studio.upload.release') : t('studio.upload.place')}
                                    </p>
                                    <p className="text-sm text-muted-foreground font-light">
                                        {t('studio.upload.browse')}
                                    </p>
                                </div>

                                {/* Supported Formats */}
                                <p className="text-[10px] text-muted-foreground/60 uppercase tracking-wider">
                                    {t('studio.upload.formats')}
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
                        </>
                    )}
                </div>

                {/* Guidance Note */}
                <div className="text-center mt-6">
                    <p className="text-xs text-muted-foreground font-light italic">
                        {initialImage
                            ? (isAnalyzing ? t('studio.ritual.moments') : t('studio.ritual.complete'))
                            : t('studio.upload.guidance')}
                    </p>
                </div>
            </div>
        </div>
    );
}
