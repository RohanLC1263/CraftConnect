"use client"

interface FooterProps {
  currentLanguage?: "en" | "hi" | "kn"
}

export function Footer({ currentLanguage = "en" }: FooterProps) {
  const copyrightText = {
    en: "© Craft Analyzer",
    hi: "© शिल्प विश्लेषक",
    kn: "© ಕರಕುಶಲ ವಿಶ್ಲೇಷಕ",
  }

  return (
    <footer className="w-full py-6 mt-auto border-t border-[#FFE4B5] bg-gradient-to-r from-[#FFF8DC] to-[#FFE4B5]">
      <div className="container mx-auto px-4">
        <p className="text-center text-sm font-medium text-[#8B4513]">{copyrightText[currentLanguage]}</p>
      </div>
    </footer>
  )
}
