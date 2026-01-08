import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

i18n
    .use(initReactI18next)
    .init({
        resources: {
            en: {
                translation: {
                    "app.title": "Craft Analyzer",
                    "nav.dashboard": "Dashboard",
                    "nav.new_analysis": "New Analysis",
                    "dashboard.title": "Begin Your Craft Journey",
                    "dashboard.subtitle": "Upload an image of your handcrafted item to discover its story",
                    "dashboard.cta": "Start New Analysis",
                    "upload.title": "Upload Your Craft Image",
                    "upload.drag_drop": "Or drag and drop here",
                    "mission.status.progress": "In Progress",
                    "mission.status.completed": "Completed",
                    "mission.status.failed": "Failed",
                    "report.title": "Heritage Report",
                    "report.download": "Download All"
                }
            },
            hi: {
                translation: {
                    "app.title": "शिल्प विश्लेषक",
                    "nav.dashboard": "डैशबोर्ड",
                    "nav.new_analysis": "नया विश्लेषण",
                    "dashboard.title": "अपनी शिल्प यात्रा शुरू करें",
                    "dashboard.subtitle": "अपनी हस्तकला की कहानी जानने के लिए चित्र अपलोड करें",
                    "dashboard.cta": "नया विश्लेषण शुरू करें",
                    "upload.title": "अपनी शिल्प की तस्वीर अपलोड करें",
                    "upload.drag_drop": "या यहाँ खींचें और छोड़ें",
                    "mission.status.progress": "प्रगति में",
                    "mission.status.completed": "पूर्ण",
                    "mission.status.failed": "विफल",
                    "report.title": "विरासत रिपोर्ट",
                    "report.download": "सभी डाउनलोड करें"
                }
            },
            kn: {
                translation: {
                    "app.title": "ಹಸ್ತಕಲೆ ವಿಶ್ಲೇಷಕ",
                    "nav.dashboard": "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
                    "nav.new_analysis": "ಹೊಸ ವಿಶ್ಲೇಷಣೆ",
                    "dashboard.title": "ನಿಮ್ಮ ಕರಕುಶಲ ಪ್ರಯಾಣ ಪ್ರಾರಂಭಿಸಿ",
                    "dashboard.subtitle": "ನಿಮ್ಮ ಕರಕುಶಲ ವಸ್ತುವಿನ ಕಥೆಯನ್ನು ಅನ್ವೇಷಿಸಲು ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
                    "dashboard.cta": "ಹೊಸ ವಿಶ್ಲೇಷಣೆ ಪ್ರಾರಂಭಿಸಿ",
                    "upload.title": "ನಿಮ್ಮ ಹಸ್ತಕಲೆ ಚಿತ್ರ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
                    "upload.drag_drop": "ಅಥವಾ ಇಲ್ಲಿ ಎಳೆಯಿರಿ",
                    "mission.status.progress": "ಪ್ರಗತಿಯಲ್ಲಿ",
                    "mission.status.completed": "ಪೂರ್ಣಗೊಂಡಿದೆ",
                    "mission.status.failed": "ವಿಫಲವಾಗಿದೆ",
                    "report.title": "ಪರಂಪರೆ ವರದಿ",
                    "report.download": "ಎಲ್ಲವನ್ನೂ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ"
                }
            }
        },
        lng: "en",
        fallbackLng: "en",
        interpolation: {
            escapeValue: false
        }
    });

export default i18n;
