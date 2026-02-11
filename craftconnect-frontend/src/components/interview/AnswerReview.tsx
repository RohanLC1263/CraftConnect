/**
 * AnswerReview Component
 * 
 * Displays transcription and translation for artisan to review before confirming.
 * Redesigned to match the Conversation Page input style.
 */

interface AnswerReviewProps {
    nativeText: string;
    englishText: string;
    confidence: number;
    language: 'hi' | 'kn';
    onConfirm: () => void;
    onRetry: () => void;
}

export default function AnswerReview({
    nativeText,
    englishText,
    confidence,
    language,
    onConfirm,
    onRetry
}: AnswerReviewProps) {

    const getConfidenceColor = (score: number) => {
        if (score >= 0.85) return 'text-green-600 bg-green-50';
        if (score >= 0.70) return 'text-yellow-600 bg-yellow-50';
        return 'text-red-600 bg-red-50';
    };

    return (
        <div className="w-full max-w-3xl mx-auto space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
            <h2 className="text-xl font-semibold text-gray-800 text-center mb-4">
                Review Your Answer
            </h2>

            <div className="space-y-6">
                {/* Native Language Block */}
                <div className="space-y-2">
                    <label className="block text-sm font-medium text-gray-700">
                        Your Reply ({language === 'hi' ? 'Hindi' : 'Kannada'})
                    </label>
                    <div className="relative">
                        <textarea
                            readOnly
                            value={nativeText}
                            className="w-full p-4 rounded-xl border border-gray-200 bg-gray-50 text-gray-800 text-lg resize-none focus:outline-none focus:ring-2 focus:ring-orange-200 transition-all"
                            rows={3}
                            placeholder="Transcription will appear here..."
                        />
                        <div className="absolute top-3 right-3 text-gray-400">
                            📝
                        </div>
                    </div>
                </div>

                {/* English Translation Block */}
                <div className="space-y-2">
                    <label className="block text-sm font-medium text-gray-700 flex justify-between items-center">
                        <span>English Translation</span>
                        <span className={`text-xs font-semibold px-2 py-1 rounded-full ${getConfidenceColor(confidence)}`}>
                            Confidence: {(confidence * 100).toFixed(0)}%
                        </span>
                    </label>
                    <div className="relative">
                        <textarea
                            readOnly
                            value={englishText}
                            className="w-full p-4 rounded-xl border border-gray-300 bg-white text-gray-900 text-lg shadow-sm resize-none focus:outline-none focus:ring-2 focus:ring-orange-500 transition-all font-medium"
                            rows={3}
                            placeholder="Translation will appear here..."
                        />
                        <div className="absolute top-3 right-3 text-orange-400 text-xl animate-pulse">
                            ✨
                        </div>
                    </div>
                    <p className="text-xs text-gray-500 text-right">
                        We've polished this into professional English for you.
                    </p>
                </div>
            </div>

            {/* Action Buttons */}
            <div className="flex gap-4 pt-4">
                <button
                    onClick={onRetry}
                    className="flex-1 py-3 px-4 border border-gray-300 rounded-lg text-gray-700 font-medium hover:bg-gray-50 transition-colors flex items-center justify-center gap-2 group"
                >
                    <span className="group-hover:-rotate-180 transition-transform duration-500">🔄</span>
                    <span>Re-record</span>
                </button>

                <button
                    onClick={onConfirm}
                    className="flex-1 py-3 px-4 bg-orange-600 text-white rounded-lg font-medium hover:bg-orange-700 shadow-md transition-colors flex items-center justify-center gap-2 hover:shadow-lg transform active:scale-95"
                >
                    <span>✅</span>
                    <span>Confirm & Continue</span>
                </button>
            </div>
        </div>
    );
}
