"use client"

import { useState, useRef, type DragEvent, type ChangeEvent } from "react"
import { Button } from "./button"
import { cn } from "@/lib/utils"

interface UploadAreaProps {
  onFileSelect: (file: File) => void
  onSubmit: () => void
  error?: string
}

export function UploadArea({ onFileSelect, onSubmit, error }: UploadAreaProps) {
  const [isDragging, setIsDragging] = useState(false)
  const [preview, setPreview] = useState<string | null>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setIsDragging(true)
  }

  const handleDragLeave = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setIsDragging(false)
  }

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setIsDragging(false)

    const files = e.dataTransfer.files
    if (files.length > 0) {
      handleFile(files[0])
    }
  }

  const handleFileInput = (e: ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files
    if (files && files.length > 0) {
      handleFile(files[0])
    }
  }

  const handleFile = (file: File) => {
    if (!file.type.startsWith("image/")) {
      return
    }

    setSelectedFile(file)
    onFileSelect(file)

    const reader = new FileReader()
    reader.onloadend = () => {
      setPreview(reader.result as string)
    }
    reader.readAsDataURL(file)
  }

  const handleClick = () => {
    fileInputRef.current?.click()
  }

  const handleSubmitClick = () => {
    if (selectedFile) {
      onSubmit()
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {/* Upload Area */}
      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={handleClick}
        className={cn(
          "relative border-[3px] border-dashed rounded-2xl p-12 transition-all duration-300 cursor-pointer",
          "hover:border-[#D2691E] hover:bg-[#FFF8DC]/50",
          isDragging
            ? "border-[#D2691E] bg-[#FFE4B5]/50 scale-[1.02]"
            : "border-[#FFE4B5] bg-gradient-to-br from-[#FFF8DC] to-white",
          preview && "border-[#008B8B]",
        )}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          onChange={handleFileInput}
          className="hidden"
          aria-label="Upload image file"
        />

        {!preview ? (
          <div className="flex flex-col items-center justify-center gap-4 text-center">
            {/* Upload Icon */}
            <div className="w-16 h-16 rounded-full bg-gradient-to-br from-[#D2691E] to-[#FF6347] flex items-center justify-center shadow-lg">
              <svg
                className="w-8 h-8 text-white"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
                aria-hidden="true"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
                />
              </svg>
            </div>

            <div className="flex flex-col gap-2">
              <p className="text-lg font-semibold text-[#8B4513]">
                {isDragging ? "Drop your image here" : "Drag & drop your handicraft image"}
              </p>
              <p className="text-sm text-gray-600">or click to browse</p>
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center gap-4">
            {/* Image Preview */}
            <div className="relative w-full max-w-md h-64 rounded-xl overflow-hidden shadow-lg">
              <img
                src={preview || "/placeholder.svg"}
                alt="Preview"
                className="w-full h-full object-contain"
              />
            </div>
            <p className="text-sm font-medium text-[#008B8B]">{selectedFile?.name || "Image selected"}</p>
          </div>
        )}
      </div>

      {/* Error Display */}
      {error && (
        <div className="flex items-center gap-3 px-4 py-3 bg-gradient-to-r from-[#DC143C]/10 to-[#F08080]/10 border border-[#DC143C] rounded-xl">
          <svg className="w-5 h-5 text-[#DC143C] flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
            <path
              fillRule="evenodd"
              d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
              clipRule="evenodd"
            />
          </svg>
          <p className="text-sm font-medium text-[#DC143C]">{error}</p>
        </div>
      )}

      {/* Start Analysis Button */}
      {preview && (
        <Button variant="primary" onClick={handleSubmitClick} className="w-full text-base py-4">
          Start Analysis
        </Button>
      )}
    </div>
  )
}
