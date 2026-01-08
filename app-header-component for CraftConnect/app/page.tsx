"use client"

import { useState } from "react"
import { AppHeader } from "@/components/app-header"
import { PageContainer } from "@/components/page-container"
import { Card } from "@/components/card"
import { Button } from "@/components/button"
import { StatusBadge } from "@/components/status-badge"
import { Spinner } from "@/components/spinner"
import { Footer } from "@/components/footer"
import { MissionCard } from "@/components/mission-card"
import { UploadArea } from "@/components/upload-area"
import { MissionProgressBar } from "@/components/mission-progress-bar"
import { AgentDetailCard } from "@/components/agent-detail-card"
import { HeritageStoryReader } from "@/components/heritage-story-reader"
import { AuthenticityBadge } from "@/components/authenticity-badge"
import { SocialPreviewGrid } from "@/components/social-preview-grid"

export default function Home() {
  const [currentLang, setCurrentLang] = useState<"en" | "hi" | "kn">("en")
  const [uploadError, setUploadError] = useState<string>("")
  const [selectedFile, setSelectedFile] = useState<File | null>(null)

  const handleLanguageChange = (lang: "en" | "hi" | "kn") => {
    setCurrentLang(lang)
  }

  const handleFileSelect = (file: File) => {
    setSelectedFile(file)
    setUploadError("")
  }

  const handleSubmit = () => {
    if (selectedFile) {
      console.log("[v0] Submitting file:", selectedFile.name)
      // Demo: Show success message
      alert(`Analysis started for ${selectedFile.name}`)
    }
  }

  // Demo data for new components
  const sampleStory = `# The Art of Indian Pottery

Indian pottery is one of the oldest crafts, dating back to the **Indus Valley Civilization**. Each piece tells a story of tradition and cultural heritage.

## Traditional Techniques

The pottery is handcrafted using *ancient wheel-throwing methods* passed down through generations. Artisans carefully shape the clay, creating unique forms that reflect their regional identity.

### Regional Styles

From the **blue pottery of Jaipur** to the *terracotta of Bengal*, each region has its distinctive style and aesthetic.`

  const sampleCitations = [
    "Archaeological Survey of India - Indus Valley Pottery Study, 2018",
    "Crafts Council of India - Traditional Indian Pottery Techniques, 2020",
    "UNESCO - Intangible Cultural Heritage of Pottery in India, 2019",
  ]

  const socialContent = {
    instagram: {
      mockCard: {
        image: "/indian-handicraft-pottery.jpg",
        title: "Authentic Handcrafted Pottery 🏺",
        description: "Traditional blue pottery from Jaipur, handmade with love by skilled artisans.",
      },
      copyText: `✨ Authentic Handcrafted Pottery 🏺

Discover the timeless beauty of traditional Indian blue pottery from Jaipur! Each piece is lovingly handcrafted by skilled artisans using centuries-old techniques.

🎨 Features:
• 100% handmade
• Traditional techniques
• Unique designs
• Cultural heritage

#IndianHandicrafts #BluePottery #Jaipur #Handmade #TraditionalArt #CulturalHeritage`,
    },
    etsy: {
      mockCard: {
        image: "/indian-handicraft-pottery.jpg",
        title: "Blue Pottery Bowl - Handmade in Jaipur",
        description: "Authentic Indian handicraft, perfect for home decor.",
      },
      copyText: `Blue Pottery Bowl - Handmade in Jaipur, India

This stunning blue pottery bowl is handcrafted by skilled artisans in Jaipur using traditional techniques passed down through generations.

Product Details:
- Material: Clay with natural dyes
- Size: 8 inches diameter
- Origin: Jaipur, Rajasthan, India
- Technique: Hand-painted traditional patterns
- Care: Hand wash only

Each piece is unique and may have slight variations, adding to its authentic charm.

Perfect for:
✓ Home decor
✓ Serving bowls
✓ Gift giving
✓ Cultural collectors`,
    },
    whatsapp: {
      mockCard: {
        image: "/indian-handicraft-pottery.jpg",
        title: "Special Offer: Blue Pottery",
        description: "Limited stock available. Order now!",
      },
      copyText: `🏺 *Special Offer - Authentic Jaipur Blue Pottery* 🏺

Hello! 👋

I'm excited to share this beautiful handcrafted blue pottery piece with you. Made by traditional artisans in Jaipur using centuries-old techniques.

*Features:*
✅ 100% Handmade
✅ Traditional design
✅ Premium quality
✅ Cultural heritage piece

*Price:* ₹2,499
*Limited Stock Available!*

Interested? Reply to this message or call me directly.

Thank you! 🙏`,
    },
  }

  return (
    <div className="min-h-screen bg-[#FAF7F0] flex flex-col">
      <AppHeader currentRoute="/" onLanguageChange={handleLanguageChange} />
      <PageContainer>
        <div className="space-y-8">
          <Card
            header={
              <h2 className="text-2xl font-semibold text-[#3E2723]">
                {currentLang === "en" && "Welcome to Craft Analyzer"}
                {currentLang === "hi" && "शिल्प विश्लेषक में आपका स्वागत है"}
                {currentLang === "kn" && "ಕರಕುಶಲ ವಿಶ್ಲೇಷಕಕ್ಕೆ ಸ್ವಾಗತ"}
              </h2>
            }
          >
            <p className="text-[#6D5D52] leading-relaxed mb-6">
              {currentLang === "en" &&
                "This platform helps traditional artisans and cultural sellers analyze and showcase their beautiful handicrafts."}
              {currentLang === "hi" &&
                "यह मंच पारंपरिक कारीगरों और सांस्कृतिक विक्रेताओं को अपने सुंदर हस्तशिल्प का विश्लेषण और प्रदर्शन करने में मदद करता है।"}
              {currentLang === "kn" &&
                "ಈ ವೇದಿಕೆಯು ಸಾಂಪ್ರದಾಯಿಕ ಕುಶಲಕರ್ಮಿಗಳು ಮತ್ತು ಸಾಂಸ್ಕೃತಿಕ ಮಾರಾಟಗಾರರಿಗೆ ತಮ್ಮ ಸುಂದರ ಕರಕುಶಲ ವಸ್ತುಗಳನ್ನು ವಿಶ್ಲೇಷಿಸಲು ಮತ್ತು ಪ್ರದರ್ಶಿಸಲು ಸಹಾಯ ಮಾಡುತ್ತದೆ."}
            </p>
            <div className="flex gap-4">
              <Button variant="primary">
                {currentLang === "en" && "Get Started"}
                {currentLang === "hi" && "शुरू करें"}
                {currentLang === "kn" && "ಪ್ರಾರಂಭಿಸಿ"}
              </Button>
              <Button variant="secondary">
                {currentLang === "en" && "Learn More"}
                {currentLang === "hi" && "और जानें"}
                {currentLang === "kn" && "ಇನ್ನಷ್ಟು ತಿಳಿಯಿರಿ"}
              </Button>
              <Button variant="outline">
                {currentLang === "en" && "Contact"}
                {currentLang === "hi" && "संपर्क करें"}
                {currentLang === "kn" && "ಸಂಪರ್ಕಿಸಿ"}
              </Button>
            </div>
          </Card>

          <Card
            header={
              <h3 className="text-xl font-semibold text-[#3E2723]">
                {currentLang === "en" && "Upload Handicraft Image"}
                {currentLang === "hi" && "हस्तशिल्प छवि अपलोड करें"}
                {currentLang === "kn" && "ಕರಕುಶಲ ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ"}
              </h3>
            }
          >
            <UploadArea onFileSelect={handleFileSelect} onSubmit={handleSubmit} error={uploadError} />
          </Card>

          <div className="space-y-4">
            <h3 className="text-2xl font-semibold text-[#3E2723]">
              {currentLang === "en" && "AI Agent Analysis Pipeline"}
              {currentLang === "hi" && "एआई एजेंट विश्लेषण पाइपलाइन"}
              {currentLang === "kn" && "AI ಏಜೆಂಟ್ ವಿಶ್ಲೇಷಣೆ ಪೈಪ್‌ಲೈನ್"}
            </h3>
            <div className="grid gap-4">
              <AgentDetailCard
                agentName="Vision Analysis Agent"
                description="Analyzing the handicraft image to identify materials, patterns, and artistic techniques using computer vision."
                status="success"
              />
              <AgentDetailCard
                agentName="Heritage Search Agent"
                description="Searching historical databases and cultural archives to find the origin and traditional significance of this craft."
                status="running"
                showSpinner
              />
              <AgentDetailCard
                agentName="Authenticity Verification Agent"
                description="Verifying the authenticity of traditional methods and materials used in the handicraft creation."
                status="pending"
              />
            </div>
          </div>

          <div className="space-y-4">
            <h3 className="text-2xl font-semibold text-[#3E2723]">
              {currentLang === "en" && "Heritage Story"}
              {currentLang === "hi" && "विरासत की कहानी"}
              {currentLang === "kn" && "ಪರಂಪರೆಯ ಕಥೆ"}
            </h3>
            <HeritageStoryReader markdownText={sampleStory} citations={sampleCitations} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <MissionProgressBar
              currentStepIndex={2}
              stepStatuses={[
                { status: "success" },
                { status: "success" },
                { status: "running" },
                { status: "pending" },
                { status: "pending" },
                { status: "pending" },
                { status: "pending" },
                { status: "pending" },
                { status: "pending" },
              ]}
            />

            <div className="space-y-4">
              <h3 className="text-xl font-semibold text-[#3E2723]">
                {currentLang === "en" && "Recent Missions"}
                {currentLang === "hi" && "हाल के मिशन"}
                {currentLang === "kn" && "ಇತ್ತೀಚಿನ ಕಾರ್ಯಾಚರಣೆಗಳು"}
              </h3>
              <MissionCard
                missionId="M-2024-001"
                imageUrl="/indian-handicraft-pottery.jpg"
                status="success"
                timestamp="2 hours ago"
                onViewReport={() => alert("View Report: M-2024-001")}
              />
            </div>
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <div className="space-y-4">
              <h3 className="text-2xl font-semibold text-[#3E2723]">
                {currentLang === "en" && "Authenticity Score"}
                {currentLang === "hi" && "प्रामाणिकता स्कोर"}
                {currentLang === "kn" && "ದೃಢೀಕರಣ ಅಂಕ"}
              </h3>
              <AuthenticityBadge
                score={87}
                warnings={[
                  "Some modern dyes detected in the color palette",
                  "Minor deviation from traditional pattern geometry",
                ]}
              />
            </div>
            <div className="space-y-4">
              <h3 className="text-2xl font-semibold text-[#3E2723]">
                {currentLang === "en" && "Market Potential"}
                {currentLang === "hi" && "बाज़ार क्षमता"}
                {currentLang === "kn" && "ಮಾರುಕಟ್ಟೆ ಸಾಮರ್ಥ್ಯ"}
              </h3>
              <AuthenticityBadge score={92} />
            </div>
          </div>

          <div className="space-y-4">
            <h3 className="text-2xl font-semibold text-[#3E2723]">
              {currentLang === "en" && "Social Media & Marketing"}
              {currentLang === "hi" && "सोशल मीडिया और मार्केटिंग"}
              {currentLang === "kn" && "ಸಾಮಾಜಿಕ ಮಾಧ್ಯಮ ಮತ್ತು ಮಾರ್ಕೆಟಿಂಗ್"}
            </h3>
            <SocialPreviewGrid contentByPlatform={socialContent} />
          </div>

          <Card
            header={
              <h3 className="text-xl font-semibold text-[#3E2723]">
                {currentLang === "en" && "Component Showcase"}
                {currentLang === "hi" && "घटक प्रदर्शन"}
                {currentLang === "kn" && "ಘಟಕ ಪ್ರದರ್ಶನ"}
              </h3>
            }
          >
            <div className="space-y-6">
              <div>
                <h4 className="text-sm font-semibold text-[#8B4513] mb-3">Status Badges</h4>
                <div className="flex flex-wrap gap-3">
                  <StatusBadge status="pending" />
                  <StatusBadge status="running" />
                  <StatusBadge status="success" />
                  <StatusBadge status="failed" />
                </div>
              </div>

              <div>
                <h4 className="text-sm font-semibold text-[#8B4513] mb-3">Spinners</h4>
                <div className="flex items-center gap-6">
                  <Spinner size="sm" />
                  <Spinner size="md" />
                  <Spinner size="lg" />
                </div>
              </div>
            </div>
          </Card>
        </div>
      </PageContainer>
      <Footer currentLanguage={currentLang} />
    </div>
  )
}
