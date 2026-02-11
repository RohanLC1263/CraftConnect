/**
 * QuestionDisplay Component
 * 
 * Displays the interview question in native language with audio playback controls.
 */

interface QuestionDisplayProps {
    questionText: string;
    questionTextEnglish: string;
    isPlaying: boolean;
    onReplay: () => void;
}

export default function QuestionDisplay({
    questionText,
    questionTextEnglish,
    isPlaying,
    onReplay
}: QuestionDisplayProps) {

    return (
        <div className="mb-6">
            {/* Question text in native language */}
            <div className="bg-gradient-to-r from-orange-50 to-amber-50 rounded-xl p-6 mb-4">
                <p className="text-2xl leading-relaxed text-gray-900 font-medium mb-3">
                    {questionText}
                </p>
                <p className="text-lg text-gray-600 italic">
                    {questionTextEnglish}
                </p>
            </div>

            {/* Audio controls */}
            <div className="flex justify-center">
                {isPlaying ? (
                    <div className="flex items-center space-x-3 text-orange-600">
                        <div className="flex space-x-1">
                            <div className="w-1 h-8 bg-orange-500 rounded-full animate-pulse" style={{ animationDelay: '0ms' }}></div>
                            <div className="w-1 h-8 bg-orange-500 rounded-full animate-pulse" style={{ animationDelay: '150ms' }}></div>
                            <div className="w-1 h-8 bg-orange-500 rounded-full animate-pulse" style={{ animationDelay: '300ms' }}></div>
                        </div>
                        <p className="font-medium">Playing question...</p>
                    </div>
                ) : (
                    <button
                        onClick={onReplay}
                        className="flex items-center space-x-2 px-6 py-3 bg-white border-2 border-orange-500 text-orange-600 rounded-lg hover:bg-orange-50 transition-colors font-medium"
                    >
                        <span className="text-xl">▶️</span>
                        <span>Play Audio</span>
                    </button>
                )}
            </div>
        </div>
    );
}
