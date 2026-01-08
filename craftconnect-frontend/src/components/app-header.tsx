"use client"

import { useState } from "react"

import { LanguageSwitcher } from "@/components/language-switcher"

interface AppHeaderProps {
  onLanguageChange: (lang: "en" | "hi" | "kn") => void
}

export function AppHeader({ onLanguageChange }: AppHeaderProps) {
  const [currentLang, setCurrentLang] = useState<"en" | "hi" | "kn">("en")

  const handleLanguageChange = (lang: "en" | "hi" | "kn") => {
    setCurrentLang(lang)
    onLanguageChange(lang)
  }

  return (
    <header className="sticky top-0 z-50 w-full bg-transparent p-4 md:p-6 pointer-events-none">
      <div className="container mx-auto flex justify-end pointer-events-auto">
        {/* Right Side - Language Switcher Only */}
        <div className="flex items-center gap-4 bg-cream/80 backdrop-blur-sm px-4 py-2 rounded-full border border-stone-200">
          <LanguageSwitcher currentLanguage={currentLang} onLanguageChange={handleLanguageChange} />
        </div>
      </div>
    </header>
  )
}
