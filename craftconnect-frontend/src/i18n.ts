import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

// ============================================================================
// ENGLISH TRANSLATIONS (Strict Mono-lingual Mode)
// ============================================================================
const resources = {
    en: {
        translation: {
            // App & Navigation
            "app.title": "Craft Analyzer",
            "nav.dashboard": "Dashboard",
            "nav.logout": "Logout",
            "nav.studio": "Studio",
            "nav.collection": "Collection",
            "nav.selling_your_work": "Selling Your Work",
            "nav.visual_inspection": "Visual Inspection",
            "nav.makers_mark": "Maker's Mark",
            "nav.working_draft": "Working Draft",
            "nav.curators_seal": "Curator's Seal",
            "nav.new_analysis": "New Analysis",

            // Dashboard
            "dashboard.title": "Begin Your Craft Journey",
            "dashboard.subtitle": "Upload an image of your handcrafted item to discover its story",
            "dashboard.cta": "Start New Analysis",
            "dashboard.no_missions": "No missions found",
            "dashboard.status.open": "Open",
            "dashboard.alert.delete_sealed": "Are you sure you want to delete the sealed mission \"{{title}}\"? This cannot be undone.",
            "dashboard.alert.delete_mission": "Are you sure you want to delete \"{{title}}\"?",
            "dashboard.alert.delete_all": "Are you sure you want to delete ALL missions? This cannot be undone.",
            "dashboard.btn.delete_all": "Delete All Missions",
            "dashboard.toast.deleted": "Mission deleted",
            "dashboard.toast.delete_failed": "Failed to delete mission",
            "dashboard.toast.all_deleted": "All missions deleted",

            // Mission Status
            "mission.status.progress": "In Progress",
            "mission.status.pending": "Pending",
            "mission.status.completed": "Completed",
            "mission.status.failed": "Failed",

            // Studio Landing / Upload (Empty Easel)
            "studio.landing.title": "The Artisan's Studio",
            "studio.landing.subtitle": "A digital workspace for documenting, analyzing, and preserving your handcrafted heritage.",
            "studio.landing.masterpiece": "Your Masterpiece",
            "studio.upload.place": "Place your craft here",
            "studio.upload.release": "Release to upload",
            "studio.upload.browse": "or browse files",
            "studio.upload.formats": "JPG, PNG, WEBP UP TO 10MB",
            "studio.upload.guidance": "Upload a clear, well-lit photo of your item to begin the analysis ritual.",
            "studio.ritual.underway": "Analysis Ritual Underway...",
            "studio.ritual.s1": "Recognizing forms...",
            "studio.ritual.s2": "Tracing heritage...",
            "studio.ritual.s3": "Weaving stories...",
            "studio.ritual.s4": "Identifying techniques...",
            "studio.ritual.s5": "Preparing workspace...",
            "studio.ritual.moments": "This may take a few moments",
            "studio.ritual.complete": "Analysis Complete",
            "studio.new.error": "Failed to create mission",
            "studio.new.initiating": "Initiating Studio...",

            // Studio Page Main
            "studio.page.error_not_available": "Studio data is not available",
            "studio.page.status_encounter_issues": "This mission encountered issues during analysis.",
            "studio.page.sections_appear_ready": "Sections will appear here as they become ready.",
            "studio.page.remaining_sections": "Remaining Sections",

            // Studio Navigation
            "studio.analysis": "Analysis",
            "studio.analysis.title": "Visual Inspection",
            "studio.draft": "Draft",
            "studio.draft.title": "Working Draft",
            "studio.review": "Review",
            "studio.review.title": "Curator's Seal",
            "studio.conversation": "Assistant",
            "conversation.title": "Conversation",

            // Report / Heritage Report
            "report.title": "Heritage Report",
            "report.download": "Download All",
            "report.header.title": "Heritage Report",
            "report.header.mission": "Mission",
            "report.status.verified": "Verified",
            "report.status.complete": "Complete",
            "report.status.partial": "Partial Data",
            "report.status.failed": "Analysis Failed",
            "report.hero.identified_craft": "Identified Craft",
            "report.hero.confidence": "Confidence",
            "report.hero.verified": "Verified",
            "report.hero.confirm_text": "Our analysis has identified this item with high confidence. Review the details below to confirm the heritage story.",
            "report.btn.open_editor": "Open in Studio",
            "report.btn.download_assets": "Download Assets",
            "report.audio.title": "Audio Narration",
            "report.audio.subtitle": "Listen to the heritage story",
            "report.section.story": "Heritage Story",
            "report.section.title": "Product Title",
            "report.section.short_desc": "Short Description",
            "report.section.features": "Key Features",
            "report.section.tags": "Tags",
            "report.section.social_title": "Social Media",
            "report.section.social_subtitle": "Ready-to-post content",
            "report.footer.mission_id": "Mission ID",
            "report.footer.backend": "Backend",
            "report.footer.back_collection": "Back to Collection",
            "report.footer.open_studio": "Open Studio",

            // Collection
            "collection.title": "Private Collection",
            "collection.subtitle": "A curated archive of your analyzed and sealed heritage artifacts.",
            "collection.count_one": "{{count}} Artifact",
            "collection.count_other": "{{count}} Artifacts",
            "collection.btn.delete_all": "Delete All",
            "collection.empty.title": "Collection Empty",
            "collection.empty.desc": "Complete and seal a mission to add it to your private collection.",
            "collection.create.title": "New Entry",
            "collection.create.subtitle": "Start Analysis",
            "collection.card.delete": "Delete",
            "collection.card.entry_prefix": "Entry #",
            "collection.card.cataloged_prefix": "Cataloged",
            "collection.card.state_sealed": "Sealed & Archived",

            "collection.loading": "Loading your collection...",
            "collection.error.load": "Failed to load collection",
            "collection.alert.delete_entry": "Delete \"{{title}}\" from collection?",
            "collection.alert.delete_all": "Delete entire collection?",
            "collection.toast.deleted": "Entry deleted",
            "collection.toast.delete_failed": "Failed to delete entry",
            "collection.toast.clean_success": "Collection cleared",
            "collection.toast.clean_failed": "Failed to clear collection",

            // Selling Your Work
            "selling.hero.title": "Selling Your Work",
            "selling.hero.subtitle": "A guide to translating your heritage craft into a digital listing.",
            "selling.footer.title": "Ready to Start?",
            "selling.footer.message": "Go to your Studio to draft your first listing.",

            // Selling Modules
            "selling.module1.title": "How Marketplaces See Work",
            "selling.module1.subtitle": "Understanding the digital shelf.",
            "selling.module1.images.title": "Photography",
            "selling.module1.images.p1": "Clear photos are your shop window.",
            "selling.module1.images.p2": "Use natural light and simple backgrounds.",
            "selling.module1.images.key": "Key: Show details clearly.",
            "selling.module1.care.title": "Care Instructions",
            "selling.module1.care.p1": "Buyers want to know how to maintain the item.",
            "selling.module1.care.p2": "Be specific about materials.",
            "selling.module1.dimensions.title": "Dimensions",
            "selling.module1.dimensions.p1": "Size matters for shipping and fit.",
            "selling.module1.dimensions.p2": "Measure twice, write once.",
            "selling.module1.dimensions.key": "Key: Include units (cm/in).",
            "selling.module1.trust.title": "Building Trust",
            "selling.module1.trust.p1": "Share your story to connect with buyers.",
            "selling.module1.trust.p2": "Authenticity sells.",

            "selling.module2.title": "From Catalog to Listing",
            "selling.module2.subtitle": "Mapping your data to the market.",
            "selling.module2.your_catalog": "Your Catalog Entry",
            "selling.module2.example.title": "Madhubani Painting",
            "selling.module2.materials": "Materials",
            "selling.module2.example.materials_val": "Natural dyes, handmade paper",
            "selling.module2.care": "Care",
            "selling.module2.example.care_val": "Keep away from direct sunlight",
            "selling.module2.how_used": "How it's used",
            "selling.module2.title_map": "Title Mapping",
            "selling.module2.title_desc": "Your catalog title becomes the product name.",
            "selling.module2.images_map": "Image Usage",
            "selling.module2.images_desc": "Your documentation photos become the product gallery.",
            "selling.module2.materials_map": "Materials & Care",
            "selling.module2.materials_desc": "These details populate the specifications section.",

            "selling.module3.title": "Common Realities",
            "selling.module3.subtitle": "What to expect when selling online.",
            "selling.module3.returns.title": "Returns & Refunds",
            "selling.module3.returns.p1": "Have a clear policy.",
            "selling.module3.returns.reason1": "Item didn't match description",
            "selling.module3.returns.reason2": "Damaged in shipping",
            "selling.module3.returns.reason3": "Changed mind",
            "selling.module3.returns.note": "Note: You can set 'No Returns' for custom items.",
            "selling.module3.questions.title": "Customer Questions",
            "selling.module3.questions.p1": "Respond quickly to build trust.",
            "selling.module3.questions.p2": "Common Qs: Customization, Shipping time.",
            "selling.module3.commissions.title": "Commissions",
            "selling.module3.commissions.p1": "Taking custom orders.",
            "selling.module3.commissions.benefit1": "Higher price point",
            "selling.module3.commissions.benefit2": "Personal connection",
            "selling.module3.commissions.benefit3": "Reduced inventory risk",
            "selling.module3.commissions.benefit4": "Unique portfolio pieces",
            "selling.module3.commissions.p2": "Ensure clear timelines and deposits.",
            "selling.module3.first_sale.title": "Your First Sale",
            "selling.module3.first_sale.p1": "Celebrate the milestone!",
            "selling.module3.first_sale.p2": "Pack with care and ship promptly.",

            "selling.module4.title": "Digital Basics",
            "selling.module4.subtitle": " Essential skills for the digital artisan.",
            "selling.module4.writing.title": "Writing",
            "selling.module4.writing.desc": "Simple, descriptive language works best.",
            "selling.module4.photos.title": "Photography",
            "selling.module4.photos.desc": "Learn basic editing (crop, brightness).",
            "selling.module4.replies.title": "Communication",
            "selling.module4.replies.desc": "Professional and polite tone.",
            "selling.module4.records.title": "Record Keeping",
            "selling.module4.records.desc": "Track sales and expenses.",

            // Digitalization Guide (Roadmap)
            "report.roadmap.title": "Digitalization Roadmap",
            "report.roadmap.subtitle": "Step-by-step guide to taking this product online",
            "report.roadmap.channels_count": "4 Channels Available",

            "report.roadmap.c1.title": "Personal Website",
            "report.roadmap.c1.subtitle": "Your own digital storefront",
            "report.roadmap.c1.difficulty": "Beginner",
            "report.roadmap.c1.time": "2-3 hours",
            "report.roadmap.c1.s1": "Choose a platform (Wix, Squarespace, Google Sites)",
            "report.roadmap.c1.s2": "Select a template that highlights imagery",
            "report.roadmap.c1.s3": "Create an 'About' page using your Heritage Story",
            "report.roadmap.c1.s4": "Upload product photos",
            "report.roadmap.c1.s5": "Add contact details for inquiries",
            "report.roadmap.c1.placeholder": "Your heritage story text...",
            "report.roadmap.c1.copy_label": "Copy Story for 'About' Page",
            "report.roadmap.c1.l1": "Google Sites",
            "report.roadmap.c1.l2": "Wix",

            "report.roadmap.c2.title": "E-commerce Marketplaces",
            "report.roadmap.c2.subtitle": "Amazon Karigar / Flipkart Samarth",
            "report.roadmap.c2.difficulty": "Intermediate",
            "report.roadmap.c2.time": "2-5 days",
            "report.roadmap.c2.s1": "Register as a seller (GST required)",
            "report.roadmap.c2.s2": "Apply for artisan programs (Karigar/Samarth)",
            "report.roadmap.c2.s3": "List product using the generated Title",
            "report.roadmap.c2.s4": "Use bullet points for Key Features",
            "report.roadmap.c2.s5": "Set competitive pricing",
            "report.roadmap.c2.s6": "Arrange for shipping/logistics",
            "report.roadmap.c2.placeholder": "Your product title...",
            "report.roadmap.c2.copy_label": "Copy Title for Listing",
            "report.roadmap.c2.l1": "Amazon Karigar",
            "report.roadmap.c2.l2": "Flipkart Samarth",

            "report.roadmap.c3.title": "Social Commerce",
            "report.roadmap.c3.subtitle": "Instagram / WhatsApp Business",
            "report.roadmap.c3.difficulty": "Beginner",
            "report.roadmap.c3.time": "30 mins",
            "report.roadmap.c3.s1": "Set up a Business Profile",
            "report.roadmap.c3.s2": "Post photo with the generated caption",
            "report.roadmap.c3.s3": "Use the suggested hashtags",
            "report.roadmap.c3.s4": "Add price and 'DM to buy' in caption",
            "report.roadmap.c3.s5": "Share to Stories",
            "report.roadmap.c3.s6": "Engage with comments",
            "report.roadmap.c3.placeholder": "Your social caption...",
            "report.roadmap.c3.copy_label": "Copy Caption",
            "report.roadmap.c3.l1": "Instagram Business",
            "report.roadmap.c3.l2": "WhatsApp Business",

            "report.roadmap.c4.title": "Government Schemes",
            "report.roadmap.c4.subtitle": "GI Tags & Financial Aid",
            "report.roadmap.c4.difficulty": "Advanced",
            "report.roadmap.c4.time": "1-2 months",
            "report.roadmap.c4.s1": "Check eligibility for GI (Geographical Indication) Tag",
            "report.roadmap.c4.s2": "Register on GeM (Govt e-Marketplace)",
            "report.roadmap.c4.s3": "Apply for Mudra Yojana loans if scaling",
            "report.roadmap.c4.s4": "Participate in state-organized exhibitions",
            "report.roadmap.c4.s5": "Contact local handicrafts development office",
            "report.roadmap.c4.l1": "GI Registry",
            "report.roadmap.c4.l2": "GeM Portal",
            "report.roadmap.c4.l3": "Mudra Loans",

            // Common / Generic
            "common.loading": "Loading...",
            "error.generic": "Something went wrong",
            "error.not_found": "Resource not found",
            "error.unauthorized": "Unauthorized access",
        }
    }
};

// ============================================================================
// I18N INITIALIZATION
// ============================================================================

i18n
    .use(initReactI18next)
    .init({
        resources,
        lng: "en",
        fallbackLng: "en",
        debug: true,
        interpolation: {
            escapeValue: false
        },
        react: {
            useSuspense: false // Avoid suspense loading states
        }
    });

// ============================================================================
// LANGUAGE UTILITIES (Simplified)
// ============================================================================

export const LANGUAGE_OPTIONS = [
    { code: 'en', name: 'English', nativeName: 'English' }
    // Hindi and Kannada removed to ensure strict English-only mode
];

export function getSupportedLanguages() {
    return LANGUAGE_OPTIONS;
}

export function setStoredLanguage(langCode: string) {
    // No-op in mono-lingual mode
    console.log(`Language fixed to English. Ignoring request to set: ${langCode}`);
}

// Force English to ensure no lingering cache issues
if (i18n.language !== 'en') {
    i18n.changeLanguage('en');
}

export default i18n;
