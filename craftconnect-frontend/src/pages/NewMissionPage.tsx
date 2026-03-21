import { useState } from "react"
import { useNavigate } from "react-router-dom"
import { useTranslation } from "react-i18next"
import { PageContainer } from "@/components/page-container"
import { EmptyEasel } from "@/components/chapters/empty-easel"

import { apiFetch } from "@/lib/api"

export default function NewMissionPage() {
    const navigate = useNavigate()
    const [error, setError] = useState<string>("")
    const [isUploading, setIsUploading] = useState(false)

    const { t } = useTranslation()

    const handleUpload = async (file: File) => {
        setIsUploading(true)
        setError("")

        try {
            const formData = new FormData()
            formData.append("file", file)

            const res = await apiFetch("/api/mission", {
                method: "POST",
                body: formData,
            })

            if (!res.ok) throw new Error(t("studio.new.upload_failed"))

            const data = await res.json()
            // Navigate to Studio with the new mission ID
            navigate(`/studio/${data.mission_id}`)
        } catch (err) {
            console.error(err)
            const errorObj = err as any
            const detailStr = errorObj.message ? errorObj.message : t("error.unknown")
            setError(`${t("studio.new.error")}: ${detailStr}`)
            setIsUploading(false)
        }
    }

    return (
        <PageContainer className="pt-0">
            {/* We use EmptyEasel directly as the page content */}
            <div className="flex flex-col items-center justify-start">
                <EmptyEasel
                    onImageUpload={handleUpload}
                    initialImage={undefined} // Explicitly generic mode
                />

                {/* Error Toast/Message */}
                {error && (
                    <div className="fixed bottom-8 left-1/2 -translate-x-1/2 bg-red-50 text-red-800 px-6 py-3 rounded-full shadow-lg animate-fade-up">
                        {error}
                    </div>
                )}

                {/* Loading State Overlay */}
                {isUploading && (
                    <div className="fixed inset-0 bg-white/80 backdrop-blur-sm z-50 flex items-center justify-center">
                        <div className="text-center space-y-4 animate-pulse">
                            <div className="text-terracotta text-xl font-serif">{t("studio.new.initiating")}</div>
                            <div className="w-12 h-12 border-4 border-terracotta border-t-transparent rounded-full animate-spin mx-auto" />
                        </div>
                    </div>
                )}
            </div>
        </PageContainer>
    )
}

