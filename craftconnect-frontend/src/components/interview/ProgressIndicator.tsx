/**
 * ProgressIndicator Component
 * 
 * Visual progress tracker showing current question, total questions, and answered count.
 * Displays progress bar and dots for each question.
 */



interface ProgressIndicatorProps {
    current: number;  // 1-based
    total: number;
    answered: number;
}

export default function ProgressIndicator({
    current,
    total,
    answered
}: ProgressIndicatorProps) {
    return (
        <div className="mb-8">
            {/* Progress bar */}
            <div className="relative h-3 bg-gray-200 rounded-full overflow-hidden mb-6 shadow-inner">
                <div
                    className="absolute top-0 left-0 h-full bg-gradient-to-r from-orange-500 via-orange-400 to-amber-500 transition-all duration-700 ease-out shadow-sm"
                    style={{ width: `${(answered / total) * 100}%` }}
                />
            </div>

            {/* Progress dots */}
            <div className="flex justify-between items-center mb-4">
                {Array.from({ length: total }).map((_, index) => {
                    const questionNum = index + 1;
                    const isCompleted = index < answered;
                    const isCurrent = questionNum === current;
                    const isPending = questionNum > current;

                    return (
                        <div
                            key={index}
                            className="flex flex-col items-center"
                        >
                            <div
                                className={`
                  w-12 h-12 rounded-full flex items-center justify-center text-sm font-bold
                  transition-all duration-500 shadow-md
                  ${isCompleted ? 'bg-gradient-to-br from-green-500 to-green-600 text-white scale-100' : ''}
                  ${isCurrent ? 'bg-gradient-to-br from-orange-500 to-amber-500 text-white scale-110 ring-4 ring-orange-200 animate-pulse' : ''}
                  ${isPending ? 'bg-gray-200 text-gray-400 scale-90' : ''}
                `}
                            >
                                {isCompleted ? '✓' : questionNum}
                            </div>
                        </div>
                    );
                })}
            </div>

            {/* Progress text */}
            <p className="text-center text-gray-700 font-semibold text-lg">
                Question {current} of {total}
                {answered > 0 && <span className="text-green-600"> • {answered} answered</span>}
            </p>
        </div>
    );
}
