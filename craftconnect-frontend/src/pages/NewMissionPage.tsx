import { useState } from "react"
import { useTranslation } from "react-i18next"
import { useNavigate } from "react-router-dom"
import { PageContainer } from "@/components/page-container"
import { UploadArea } from "@/components/upload-area"

export default function NewMissionPage() {
    const { t } = useTranslation()
    const navigate = useNavigate()
    const [error, setError] = useState<string>("")
    const [selectedFile, setSelectedFile] = useState<File | null>(null)

    const handleFileSelect = (file: File) => {
        setSelectedFile(file)
        setError("")
    }

    const handleSubmit = async () => {
        if (!selectedFile) {
            setError("Please select a file first")
            return
        }

        try {
            const formData = new FormData()
            formData.append("file", selectedFile)

            const res = await fetch("/api/mission", {
                method: "POST",
                body: formData,
            })

            if (!res.ok) throw new Error("Upload failed")

            const data = await res.json()
            navigate(`/mission/${data.mission_id}`)
        } catch (err) {
            console.error(err)
            setError("Failed to start mission. Ensure backend is running.")
        }
    }

    return (
        <PageContainer>
            <div className="max-w-2xl mx-auto py-10 space-y-8">
                <div className="text-center space-y-2">
                    <h1 className="text-3xl font-bold text-[#8B4513]">{t("upload.title")}</h1>
                    <p className="text-gray-600">Supports JPG, PNG (Max 10MB)</p>
                </div>

                <div className="bg-white p-6 rounded-2xl shadow-sm">
                    <UploadArea
                        onFileSelect={handleFileSelect}
                        onSubmit={handleSubmit}
                        error={error}
                    />
                </div>
            </div>
        </PageContainer>
    )
}
