/**
 * ProcessingOverlay Component
 * 
 * Full-screen overlay that blocks UI during answer processing.
 * Shows spinner and processing steps.
 */

import { Languages, Mic, Save } from 'lucide-react';
import { useTranslation } from 'react-i18next';

interface ProcessingOverlayProps {
    isVisible: boolean;
    message?: string;
}

export default function ProcessingOverlay({
    isVisible,
    message
}: ProcessingOverlayProps) {
    const { t } = useTranslation();

    if (!isVisible) return null;

    return (
        <div className="fixed inset-0 bg-black bg-opacity-50 z-50 flex items-center justify-center backdrop-blur-sm">
            <div className="bg-white rounded-2xl shadow-2xl p-8 max-w-md w-full mx-4">
                <div className="flex justify-center mb-6">
                    <div className="relative">
                        <div className="w-20 h-20 border-4 border-orange-200 rounded-full"></div>
                        <div className="absolute top-0 left-0 w-20 h-20 border-4 border-orange-500 rounded-full border-t-transparent animate-spin"></div>
                    </div>
                </div>

                <h3 className="text-2xl font-bold text-gray-900 text-center mb-2">
                    {message || t('interview.processing')}
                </h3>
                <p className="text-gray-600 text-center mb-6">
                    {t('interview.processing_wait')}
                </p>

                <div className="space-y-3">
                    <div className="flex items-center space-x-3 text-gray-700">
                        <div className="w-8 h-8 rounded-full bg-orange-100 flex items-center justify-center">
                            <Mic className="w-4 h-4 text-orange-600" />
                        </div>
                        <span className="font-medium">{t('interview.processing_transcribing')}</span>
                    </div>

                    <div className="flex items-center space-x-3 text-gray-700">
                        <div className="w-8 h-8 rounded-full bg-orange-100 flex items-center justify-center">
                            <Languages className="w-4 h-4 text-orange-600" />
                        </div>
                        <span className="font-medium">{t('interview.processing_translating')}</span>
                    </div>

                    <div className="flex items-center space-x-3 text-gray-700">
                        <div className="w-8 h-8 rounded-full bg-orange-100 flex items-center justify-center">
                            <Save className="w-4 h-4 text-orange-600" />
                        </div>
                        <span className="font-medium">{t('interview.processing_saving')}</span>
                    </div>
                </div>

                <div className="mt-6">
                    <div className="h-1 bg-gray-200 rounded-full overflow-hidden">
                        <div className="h-full bg-gradient-to-r from-orange-500 to-amber-500 animate-pulse"></div>
                    </div>
                </div>
            </div>
        </div>
    );
}
