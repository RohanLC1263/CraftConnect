"use client"

import { Button } from "@/components/ui/button"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Globe } from "lucide-react"

interface LanguageSwitcherProps {
  currentLanguage: "en" | "hi" | "kn"
  onLanguageChange: (lang: "en" | "hi" | "kn") => void
}

const languages = [
  { code: "en" as const, name: "English", nativeName: "English" },
  { code: "hi" as const, name: "Hindi", nativeName: "हिन्दी" },
  { code: "kn" as const, name: "Kannada", nativeName: "ಕನ್ನಡ" },
]

export function LanguageSwitcher({ currentLanguage, onLanguageChange }: LanguageSwitcherProps) {
  const currentLangData = languages.find((lang) => lang.code === currentLanguage)

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="outline"
          size="sm"
          className="bg-[#FFD700] border-[#DAA520] text-[#008B8B] hover:bg-[#FFA500] hover:border-[#FF8C00] font-semibold rounded-xl h-9 shadow-md"
        >
          <Globe className="h-4 w-4 mr-2" />
          <span className="hidden sm:inline">{currentLangData?.nativeName}</span>
          <span className="sm:hidden">{currentLangData?.code.toUpperCase()}</span>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="bg-[#FFF8DC] border-2 border-[#DAA520] rounded-xl shadow-xl">
        {languages.map((lang) => (
          <DropdownMenuItem
            key={lang.code}
            onClick={() => onLanguageChange(lang.code)}
            className={`cursor-pointer rounded-lg font-medium ${
              currentLanguage === lang.code
                ? "bg-gradient-to-r from-[#FF6347] to-[#FF8C69] text-white focus:bg-gradient-to-r focus:from-[#FF6347] focus:to-[#FF8C69] focus:text-white"
                : "text-[#8B4513] hover:bg-[#FFE4B5] focus:bg-[#FFE4B5]"
            }`}
          >
            <span className="font-semibold">{lang.nativeName}</span>
            <span className="ml-2 text-xs opacity-70">({lang.name})</span>
          </DropdownMenuItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
