import { useEffect, useRef, useState } from 'react'
import type { Lang, TutorialStep } from './steps'
import {
    LoginScreen,
    StudioScreen,
    UploadScreen,
    AnalysisScreen,
    InterviewScreen,
    DraftScreen,
    ReviewScreen,
    CollectionScreen,
    ReportScreen,
    ConversationScreen
} from './screens'

export * from './screens'

interface SimulatorProps {
    currentStep: TutorialStep
    lang: Lang
    scale: number
    setScale: (scale: number) => void
    simInnerRef: React.RefObject<HTMLDivElement>
}

export function TutorialSimulator({ currentStep, lang, scale, setScale, simInnerRef }: SimulatorProps) {
    const outerRef = useRef<HTMLDivElement>(null)
    const [activeScreen, setActiveScreen] = useState(currentStep.screen)
    const [isTransitioning, setIsTransitioning] = useState(false)

    useEffect(() => {
        if (!outerRef.current) return
        const observer = new ResizeObserver((entries) => {
            for (const entry of entries) {
                const outerWidth = entry.contentRect.width
                setScale(outerWidth / 1440)
            }
        })
        observer.observe(outerRef.current)
        return () => observer.disconnect()
    }, [setScale])

    useEffect(() => {
        if (activeScreen !== currentStep.screen) {
            setIsTransitioning(true)
            const timer = setTimeout(() => {
                setActiveScreen(currentStep.screen)
                setIsTransitioning(false)
            }, 280)
            return () => clearTimeout(timer)
        }
    }, [currentStep.screen, activeScreen])

    const renderScreen = (screenId: string) => {
        switch (screenId) {
            case 'login':
                return <LoginScreen lang={lang} mode={currentStep.id === 'login-signup' ? 'signup' : 'login'} />
            case 'studio':
                return <StudioScreen lang={lang} />
            case 'upload':
                return <UploadScreen lang={lang} />
            case 'analysis':
                return <AnalysisScreen lang={lang} />
            case 'interview':
                return <InterviewScreen lang={lang} subStep={currentStep.id.includes('record') ? 'record' : currentStep.id.includes('transcribe') ? 'transcribe' : 'confirm'} />
            case 'draft':
                return <DraftScreen lang={lang} />
            case 'review':
                return <ReviewScreen lang={lang} />
            case 'collection':
                return <CollectionScreen lang={lang} />
            case 'report':
                return <ReportScreen lang={lang} />
            case 'conversation':
                return <ConversationScreen lang={lang} />
            default:
                return null
        }
    }

    return (
        <div
            ref={outerRef}
            className="w-full relative overflow-hidden rounded-2xl bg-canvas"
            style={{ aspectRatio: '16/10' }}
        >
            <div
                ref={simInnerRef}
                className="absolute top-0 left-0 bg-canvas overflow-hidden"
                style={{
                    width: '1440px',
                    height: '900px',
                    transformOrigin: 'top left',
                    transform: `scale(${scale})`
                }}
            >
                <div
                    className="absolute inset-0 z-10"
                    style={{
                        transition: 'opacity 300ms ease, transform 300ms ease',
                        opacity: isTransitioning ? 0 : 1,
                        transform: isTransitioning ? 'scale(0.985)' : 'scale(1)'
                    }}
                >
                    {renderScreen(activeScreen)}
                </div>
            </div>
        </div>
    )
}
