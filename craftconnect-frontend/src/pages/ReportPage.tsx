import { useEffect, useState, useRef } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { useTranslation } from "react-i18next"
import { Download, Loader2, ArrowLeft, FileText } from "lucide-react"

import { apiFetch } from "@/lib/api"

export default function ReportPage() {
    const { id } = useParams()
    const navigate = useNavigate()
    const { t } = useTranslation()
    const [pdfUrl, setPdfUrl] = useState<string | null>(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)
    const blobRef = useRef<Blob | null>(null)

    useEffect(() => {
        let objectUrl: string | null = null

        const fetchPdf = async () => {
            try {
                setError(null)
                setLoading(true)

                const res = await apiFetch(`/api/mission/${id}/report/pdf`)
                if (!res.ok) {
                    const text = await res.text().catch(() => "")
                    throw new Error(text || t("report.error.generate"))
                }

                const blob = await res.blob()
                blobRef.current = blob
                objectUrl = URL.createObjectURL(blob)
                setPdfUrl(objectUrl)
            } catch (err) {
                console.error("Failed to load PDF report:", err)
                const errMsg = err instanceof Error ? err.message : t("report.error.load")
                setError(errMsg)
            } finally {
                setLoading(false)
            }
        }

        fetchPdf()

        return () => {
            if (objectUrl) URL.revokeObjectURL(objectUrl)
        }
    }, [id, t])

    const handleDownload = () => {
        if (!blobRef.current) return
        const url = URL.createObjectURL(blobRef.current)
        const a = document.createElement("a")
        a.href = url
        a.download = `CraftConnect_Report_${id?.slice(0, 8) || "report"}.pdf`
        document.body.appendChild(a)
        a.click()
        document.body.removeChild(a)
        URL.revokeObjectURL(url)
    }

    if (loading) {
        return (
            <div className="min-h-screen bg-canvas flex flex-col items-center justify-center gap-4">
                <Loader2 className="w-10 h-10 text-terracotta animate-spin" />
                <p className="text-stone-500 font-light text-lg">
                    {t("report.loading.generating")}
                </p>
                <p className="text-stone-400 text-sm">
                    {t("report.loading.subtitle")}
                </p>
            </div>
        )
    }

    if (error) {
        return (
            <div className="min-h-screen bg-canvas flex items-center justify-center p-8">
                <div className="max-w-md w-full bg-white border border-stone-200 rounded-xl p-8 text-center space-y-4">
                    <FileText className="w-12 h-12 text-stone-300 mx-auto" />
                    <h1 className="text-xl font-serif text-midnight-indigo">
                        {t("report.error.unable_title")}
                    </h1>
                    <p className="text-sm text-stone-500">{error}</p>
                    <button
                        onClick={() => navigate("/collection")}
                        className="inline-flex items-center gap-2 px-4 py-2 text-sm text-terracotta hover:text-terracotta-dark transition-colors"
                    >
                        <ArrowLeft className="w-4 h-4" />
                        {t("report.footer.back_collection")}
                    </button>
                </div>
            </div>
        )
    }

    return (
        <div className="min-h-screen bg-canvas">
            <div className="max-w-5xl mx-auto px-4 pt-12 pb-6">
                <div className="text-center space-y-3 mb-10">
                    <h1 className="text-5xl md:text-6xl font-serif font-normal text-midnight-indigo tracking-tight">
                        {t("report.artisan_report")}
                    </h1>
                    <p className="text-lg text-muted-foreground font-light leading-relaxed max-w-2xl mx-auto">
                        {t("report.artisan_report_desc")}
                    </p>
                </div>

                <div className="bg-white border border-stone-200 rounded-xl overflow-hidden shadow-sm">
                    {pdfUrl ? (
                        <iframe
                            src={pdfUrl}
                            title={t("report.title")}
                            className="w-full border-0"
                            style={{ height: "calc(100vh - 140px)", minHeight: "600px" }}
                        />
                    ) : (
                        <div className="h-96 flex items-center justify-center text-stone-400">
                            {t("report.empty")}
                        </div>
                    )}
                </div>

                <div className="mt-8 flex justify-center">
                    <button
                        onClick={handleDownload}
                        className="inline-flex items-center gap-2 px-8 py-3.5 bg-terracotta hover:bg-terracotta-dark text-white rounded-xl font-medium text-lg shadow-md shadow-terracotta/20 hover:shadow-lg hover:shadow-terracotta/30 transition-all hover:scale-[1.02]"
                    >
                        <Download className="w-6 h-6" />
                        {t("report.download_the_report")}
                    </button>
                </div>
            </div>
        </div>
    )
}


