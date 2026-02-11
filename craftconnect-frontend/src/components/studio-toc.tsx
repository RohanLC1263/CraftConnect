import { Eye, ShieldCheck, PenTool, Stamp, Image as ImageIcon } from "lucide-react"

interface StudioTOCProps {
    missionStatus: string | null
    activeSection?: string
}

const SECTIONS = [
    { id: "project-source", label: "Project Source", icon: ImageIcon },
    { id: "visual-inspection", label: "Visual Inspection", icon: Eye },
    { id: "makers-mark", label: "Maker's Mark", icon: ShieldCheck },
    { id: "working-draft", label: "Working Draft", icon: PenTool },
    { id: "curators-seal", label: "Curator's Seal", icon: Stamp },
]

export function StudioTableOfContents({ missionStatus, activeSection }: StudioTOCProps) {

    const scrollToSection = (id: string) => {
        const element = document.getElementById(id)
        if (element) {
            element.scrollIntoView({ behavior: 'smooth', block: 'start' })
        }
    }

    return (
        <div className="hidden xl:block fixed right-8 top-32 w-64 animate-fade-in-left">
            <div className="bg-white/80 backdrop-blur-sm border border-stone-200 rounded-lg p-4 shadow-sm">
                <h3 className="font-serif text-sm font-medium text-midnight-indigo mb-4 uppercase tracking-wider pl-2">
                    Museum Guide
                </h3>

                <div className="space-y-1">
                    {SECTIONS.map((section) => (
                        <button
                            key={section.id}
                            onClick={() => scrollToSection(section.id)}
                            className={`
                                w-full flex items-center gap-3 px-3 py-2 rounded-md transition-all text-sm
                                ${activeSection === section.id
                                    ? 'bg-terracotta/10 text-deep-charcoal font-medium'
                                    : 'text-stone-500 hover:bg-stone-50 hover:text-stone-700'}
                            `}
                        >
                            <section.icon className={`w-4 h-4 ${activeSection === section.id ? 'text-terracotta' : 'text-stone-400'}`} />
                            <span>{section.label}</span>
                        </button>
                    ))}
                </div>

                {/* Status Indicator */}
                <div className="mt-6 pt-4 border-t border-stone-100 px-2">
                    <div className="flex items-center gap-2">
                        <div className={`w-2 h-2 rounded-full ${missionStatus === 'CURATED_CATALOG' ? 'bg-emerald-500' : 'bg-turmeric animate-pulse'}`} />
                        <span className="text-xs text-stone-500 font-mono uppercase">
                            {missionStatus === 'CURATED_CATALOG' ? 'Archives Sealed' : 'Curating...'}
                        </span>
                    </div>
                </div>
            </div>
        </div>
    )
}
