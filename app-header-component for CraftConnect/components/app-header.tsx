"use client"

import { useState } from "react"
import { Menu, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { LanguageSwitcher } from "@/components/language-switcher"

interface AppHeaderProps {
  currentRoute: string
  onLanguageChange: (lang: "en" | "hi" | "kn") => void
}

// Translation function placeholder - replace with your i18n implementation
const t = (key: string, lang = "en") => {
  const translations: Record<string, Record<string, string>> = {
    "app.name": {
      en: "Craft Analyzer",
      hi: "शिल्प विश्लेषक",
      kn: "ಕರಕುಶಲ ವಿಶ್ಲೇಷಕ",
    },
    "nav.dashboard": {
      en: "Dashboard",
      hi: "डैशबोर्ड",
      kn: "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
    },
    "nav.newAnalysis": {
      en: "New Analysis",
      hi: "नया विश्लेषण",
      kn: "ಹೊಸ ವಿಶ್ಲೇಷಣೆ",
    },
  }
  return translations[key]?.[lang] || key
}

export function AppHeader({ currentRoute, onLanguageChange }: AppHeaderProps) {
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false)
  const [currentLang, setCurrentLang] = useState<"en" | "hi" | "kn">("en")

  const handleLanguageChange = (lang: "en" | "hi" | "kn") => {
    setCurrentLang(lang)
    onLanguageChange(lang)
  }

  const navLinks = [
    { href: "/dashboard", label: t("nav.dashboard", currentLang) },
    { href: "/new-analysis", label: t("nav.newAnalysis", currentLang) },
  ]

  return (
    <header className="sticky top-0 z-50 w-full bg-gradient-to-r from-[#D2691E] via-[#FF6347] to-[#FFB347] border-b-4 border-[#DAA520] shadow-lg">
      <div
        className="absolute inset-0 opacity-10"
        style={{
          backgroundImage: `repeating-linear-gradient(45deg, transparent, transparent 10px, rgba(255,255,255,0.1) 10px, rgba(255,255,255,0.1) 20px)`,
        }}
      />
      <div className="container mx-auto px-4 sm:px-6 lg:px-8 relative">
        <div className="flex h-16 items-center justify-between">
          {/* Logo and Product Name */}
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-[#008B8B] to-[#20B2AA] flex items-center justify-center shadow-lg border-2 border-[#DAA520] transform hover:scale-105 transition-transform">
              <svg
                width="28"
                height="28"
                viewBox="0 0 24 24"
                fill="none"
                xmlns="http://www.w3.org/2000/svg"
                className="text-[#FFD700]"
              >
                <path
                  d="M12 2L2 7L12 12L22 7L12 2Z"
                  stroke="currentColor"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                <path
                  d="M2 17L12 22L22 17"
                  stroke="currentColor"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                <path
                  d="M2 12L12 17L22 12"
                  stroke="currentColor"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </div>
            <h1 className="text-xl font-bold text-[#FFF8DC] hidden sm:block drop-shadow-md">
              {t("app.name", currentLang)}
            </h1>
          </div>

          {/* Desktop Navigation */}
          <nav className="hidden md:flex items-center gap-6">
            {navLinks.map((link) => (
              <a
                key={link.href}
                href={link.href}
                className={`text-sm font-semibold transition-all px-3 py-2 rounded-lg ${
                  currentRoute === link.href
                    ? "bg-[#FFD700] text-[#8B4513] shadow-md scale-105"
                    : "text-[#FFF8DC] hover:bg-white/20 hover:text-[#FFD700]"
                }`}
              >
                {link.label}
              </a>
            ))}
          </nav>

          {/* Right Side - Language Switcher */}
          <div className="flex items-center gap-4">
            <div className="hidden md:block">
              <LanguageSwitcher currentLanguage={currentLang} onLanguageChange={handleLanguageChange} />
            </div>

            {/* Mobile Menu Button */}
            <Button
              variant="ghost"
              size="icon"
              className="md:hidden text-[#FFF8DC] hover:bg-[#FFD700]/30 hover:text-[#FFD700]"
              onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
            >
              {isMobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </Button>
          </div>
        </div>

        {/* Mobile Menu */}
        {isMobileMenuOpen && (
          <div className="md:hidden pb-4 pt-2 space-y-3 border-t-2 border-[#DAA520] mt-2">
            {navLinks.map((link) => (
              <a
                key={link.href}
                href={link.href}
                className={`block px-4 py-3 rounded-xl text-sm font-semibold transition-colors ${
                  currentRoute === link.href
                    ? "bg-[#FFD700] text-[#8B4513] shadow-md"
                    : "text-[#FFF8DC] hover:bg-white/20"
                }`}
                onClick={() => setIsMobileMenuOpen(false)}
              >
                {link.label}
              </a>
            ))}
            <div className="px-4 pt-2">
              <LanguageSwitcher currentLanguage={currentLang} onLanguageChange={handleLanguageChange} />
            </div>
          </div>
        )}
      </div>
    </header>
  )
}
