/**
 * RecordingControls Component
 * 
 * Manages audio recording with start/stop controls and timer display.
 */



interface RecordingControlsProps {
    isRecording: boolean;
    recordingDuration: number;
    isEnabled: boolean;
    onStartRecording: () => void;
    onStopRecording: () => void;
}

export default function RecordingControls({
    isRecording,
    recordingDuration,
    isEnabled,
    onStartRecording,
    onStopRecording
}: RecordingControlsProps) {

    const formatDuration = (seconds: number) => {
        const mins = Math.floor(seconds / 60);
        const secs = seconds % 60;
        return `${mins}:${secs.toString().padStart(2, '0')}`;
    };

    return (
        <div className="border-t-2 border-gray-100 pt-6">
            <div className="flex items-center mb-4">
                <span className="text-3xl mr-3">🎤</span>
                <h2 className="text-2xl font-bold text-gray-900">
                    Your Answer
                </h2>
            </div>

            {!isRecording ? (
                <div className="text-center">
                    <button
                        onClick={onStartRecording}
                        disabled={!isEnabled}
                        className={`
              px-8 py-4 rounded-xl font-semibold text-lg transition-all transform
              ${isEnabled
                                ? 'bg-gradient-to-r from-red-500 to-red-600 text-white hover:from-red-600 hover:to-red-700 hover:scale-105 shadow-lg hover:shadow-xl'
                                : 'bg-gray-300 text-gray-500 cursor-not-allowed'
                            }
            `}
                    >
                        <span className="flex items-center space-x-3">
                            <span className="text-2xl">🎤</span>
                            <span>Record Answer</span>
                        </span>
                    </button>

                    {!isEnabled && (
                        <p className="mt-3 text-sm text-gray-500">
                            Please wait for the question to finish playing
                        </p>
                    )}
                </div>
            ) : (
                <div className="bg-red-50 rounded-xl p-6">
                    <div className="flex items-center justify-center space-x-4 mb-4">
                        <div className="relative">
                            <div className="w-4 h-4 bg-red-500 rounded-full animate-pulse"></div>
                            <div className="absolute inset-0 w-4 h-4 bg-red-500 rounded-full animate-ping"></div>
                        </div>
                        <span className="text-red-600 font-semibold text-lg">
                            Recording...
                        </span>
                    </div>

                    <div className="text-center mb-4">
                        <div className="text-4xl font-mono font-bold text-gray-900">
                            {formatDuration(recordingDuration)}
                        </div>
                        <p className="text-sm text-gray-500 mt-1">
                            Max duration: 2:00
                        </p>
                    </div>

                    <div className="flex justify-center">
                        <button
                            onClick={onStopRecording}
                            className="px-8 py-3 bg-gray-900 text-white rounded-lg hover:bg-gray-800 transition-colors font-semibold"
                        >
                            <span className="flex items-center space-x-2">
                                <span className="text-xl">⏹️</span>
                                <span>Stop Recording</span>
                            </span>
                        </button>
                    </div>

                    <p className="text-center text-sm text-gray-600 mt-4">
                        💡 Speak clearly and naturally. Take your time.
                    </p>
                </div>
            )}
        </div>
    );
}
