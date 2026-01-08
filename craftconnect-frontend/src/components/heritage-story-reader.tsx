"use client"

import { Card } from "./card"
import { cn } from "@/lib/utils"
import type React from "react" // Import React to declare JSX

interface HeritageStoryReaderProps {
  markdownText: string
  citations?: string[]
  className?: string
}

export function HeritageStoryReader({ markdownText, citations, className }: HeritageStoryReaderProps) {
  // Simple markdown-to-HTML conversion
  const renderMarkdown = (text: string) => {
    return text
      .split("\n\n")
      .map((paragraph, i) => {
        // Headers
        if (paragraph.startsWith("# ")) {
          return (
            <h1 key={i} className="text-3xl font-bold text-[#8B4513] mb-4 mt-6">
              {paragraph.slice(2)}
            </h1>
          )
        }
        if (paragraph.startsWith("## ")) {
          return (
            <h2 key={i} className="text-2xl font-bold text-[#D2691E] mb-3 mt-5">
              {paragraph.slice(3)}
            </h2>
          )
        }
        if (paragraph.startsWith("### ")) {
          return (
            <h3 key={i} className="text-xl font-semibold text-[#008B8B] mb-2 mt-4">
              {paragraph.slice(4)}
            </h3>
          )
        }

        // Bold and italic
        const content = paragraph
        const boldRegex = /\*\*(.*?)\*\*/g
        const italicRegex = /\*(.*?)\*/g

        const parts: (string | React.ReactElement)[] = [] // Declare JSX.Element
        let lastIndex = 0
        const matches: Array<{ index: number; length: number; type: "bold" | "italic"; text: string }> = []

        // Find all bold matches
        let mat: RegExpExecArray | null
        while ((mat = boldRegex.exec(content)) !== null) {
          matches.push({ index: mat.index, length: mat[0].length, type: "bold", text: mat[1] })
        }

        // Find all italic matches
        while ((mat = italicRegex.exec(content)) !== null) {
          const currentMat = mat // Capture for closure safety
          // Skip if it's part of a bold match
          if (!matches.some((m) => currentMat.index >= m.index && currentMat.index < m.index + m.length)) {
            matches.push({ index: currentMat.index, length: currentMat[0].length, type: "italic", text: currentMat[1] })
          }
        }

        // Sort matches by index
        matches.sort((a, b) => a.index - b.index)

        matches.forEach((m, idx) => {
          parts.push(content.slice(lastIndex, m.index))
          if (m.type === "bold") {
            parts.push(
              <strong key={`bold-${idx}`} className="font-bold text-[#8B4513]">
                {m.text}
              </strong>,
            )
          } else {
            parts.push(
              <em key={`italic-${idx}`} className="italic text-[#D2691E]">
                {m.text}
              </em>,
            )
          }
          lastIndex = m.index + m.length
        })

        parts.push(content.slice(lastIndex))

        return (
          <p key={i} className="text-base leading-relaxed text-gray-700 mb-4 font-serif">
            {parts}
          </p>
        )
      })
      .filter(Boolean)
  }

  return (
    <Card className={cn("max-w-3xl mx-auto", className)}>
      <div className="prose prose-lg max-w-none">
        <div className="space-y-4">{renderMarkdown(markdownText)}</div>

        {citations && citations.length > 0 && (
          <div className="mt-8 pt-6 border-t-2 border-[#FFE4B5]">
            <h4 className="text-lg font-bold text-[#8B4513] mb-3">Citations & References</h4>
            <ul className="space-y-2">
              {citations.map((citation, index) => (
                <li key={index} className="text-sm text-gray-600 flex gap-2">
                  <span className="text-[#D2691E] font-semibold">[{index + 1}]</span>
                  <span className="font-serif leading-relaxed">{citation}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </Card>
  )
}
