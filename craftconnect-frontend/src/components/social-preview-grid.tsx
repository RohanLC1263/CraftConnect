"use client"

import { useState } from "react"
import { Card } from "./card"
import { Button } from "./button"
import { cn } from "@/lib/utils"
import { Instagram, Package, MessageCircle, Copy, Check } from "lucide-react"

interface PlatformContent {
  mockCard: {
    image: string
    title: string
    description: string
  }
  copyText: string
}

interface SocialPreviewGridProps {
  contentByPlatform: {
    instagram: PlatformContent
    etsy?: PlatformContent
    whatsapp: PlatformContent
  }
  className?: string
}

export function SocialPreviewGrid({ contentByPlatform, className }: SocialPreviewGridProps) {
  const [activeTab, setActiveTab] = useState<"instagram" | "etsy" | "whatsapp">("instagram")
  const [copied, setCopied] = useState(false)

  const allTabs = [
    { id: "instagram" as const, label: "Instagram", icon: Instagram },
    { id: "etsy" as const, label: "Etsy", icon: Package },
    { id: "whatsapp" as const, label: "WhatsApp", icon: MessageCircle },
  ]

  // Filter tabs based on available content
  const tabs = allTabs.filter(tab => contentByPlatform[tab.id])

  const handleCopy = () => {
    const content = contentByPlatform[activeTab]
    if (content) {
      navigator.clipboard.writeText(content.copyText)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    }
  }

  const currentContent = contentByPlatform[activeTab]

  if (!currentContent) return null

  return (
    <Card className={cn("", className)}>
      {/* Tabs */}
      <div className="flex gap-2 mb-6 border-b-2 border-[#FFE4B5] pb-4">
        {tabs.map((tab) => {
          const Icon = tab.icon
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={cn(
                "flex items-center gap-2 px-4 py-2 rounded-lg font-semibold transition-all duration-200",
                activeTab === tab.id
                  ? "bg-gradient-to-r from-[#D2691E] to-[#FF6347] text-white shadow-md"
                  : "bg-gray-100 text-gray-600 hover:bg-gray-200",
              )}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          )
        })}
      </div>

      {/* Platform-specific Mock Card */}
      <div className="grid md:grid-cols-2 gap-6">
        <div>
          <h4 className="text-sm font-bold text-[#8B4513] mb-3">Preview</h4>
          <div className="bg-gradient-to-br from-[#FFF8DC] to-[#FFE4B5] rounded-xl p-4 border-2 border-[#FFB347]">
            <img
              src={currentContent.mockCard.image || "/placeholder.svg"}
              alt={currentContent.mockCard.title}
              className="w-full h-48 object-cover rounded-lg mb-3"
            />
            <h5 className="font-bold text-[#8B4513] mb-1">{currentContent.mockCard.title}</h5>
            <p className="text-sm text-gray-600 leading-relaxed">{currentContent.mockCard.description}</p>
          </div>
        </div>

        {/* Copy-ready Text Area */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <h4 className="text-sm font-bold text-[#8B4513]">Copy Text</h4>
            <Button
              variant="outline"
              onClick={handleCopy}
              className="flex items-center gap-2 px-3 py-1 text-xs bg-transparent"
            >
              {copied ? (
                <>
                  <Check className="w-3 h-3" />
                  Copied!
                </>
              ) : (
                <>
                  <Copy className="w-3 h-3" />
                  Copy
                </>
              )}
            </Button>
          </div>
          <textarea
            readOnly
            value={currentContent.copyText}
            className="w-full h-64 p-4 border-2 border-[#FFE4B5] rounded-lg font-mono text-sm bg-white focus:outline-none focus:ring-2 focus:ring-[#D2691E] resize-none"
          />
        </div>
      </div>
    </Card>
  )
}
