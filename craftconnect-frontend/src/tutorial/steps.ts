export type Lang = 'en' | 'hi' | 'kn'

export type ScreenId =
    | 'login' | 'studio' | 'upload' | 'analysis'
    | 'interview' | 'draft' | 'review' | 'report'
    | 'collection' | 'conversation'

export interface TutorialStep {
    id: string
    screen: ScreenId
    targetId: string
    title: Record<Lang, string>
    desc: Record<Lang, string>
    cta: Record<Lang, string>
    audio: Record<Lang, string>
}

export const STEPS: TutorialStep[] = [
    {
        id: 'login-signup',
        screen: 'login',
        targetId: 'sim-btn-signup',
        title: {
            en: 'Create your account',
            hi: 'अपना खाता बनाएं',
            kn: 'ನಿಮ್ಮ ಖಾತೆಯನ್ನು ರಚಿಸಿ',
        },
        desc: {
            en: 'This is the real onboarding moment in the CraftConnect flow. Start by creating a free artisan account.',
            hi: 'यह CraftConnect की वास्तविक शुरुआत है। सबसे पहले अपना मुफ्त कारीगर खाता बनाइए।',
            kn: 'ಇದು CraftConnect ಪ್ರಯಾಣದ ನಿಜವಾದ ಆರಂಭ. ಮೊದಲು ಉಚಿತ ಕರಕುಶಲಕರ ಖಾತೆಯನ್ನು ರಚಿಸಿ.',
        },
        cta: {
            en: 'Tap Create Account',
            hi: 'खाता बनाएं पर टैप करें',
            kn: 'ಖಾತೆ ರಚಿಸಿ ಮೇಲೆ ಟ್ಯಾಪ್ ಮಾಡಿ',
        },
        audio: {
            en: 'Start by creating your free account on CraftConnect.',
            hi: 'CraftConnect पर अपना मुफ्त खाता बनाकर शुरुआत करें।',
            kn: 'CraftConnect ನಲ್ಲಿ ನಿಮ್ಮ ಉಚಿತ ಖಾತೆ ರಚಿಸುವುದರಿಂದ ಆರಂಭಿಸಿ.',
        },
    },
    {
        id: 'login-signin',
        screen: 'login',
        targetId: 'sim-btn-signin',
        title: {
            en: 'Enter your studio',
            hi: 'अपने स्टूडियो में प्रवेश करें',
            kn: 'ನಿಮ್ಮ ಸ್ಟುಡಿಯೊಗೆ ಪ್ರವೇಶಿಸಿ',
        },
        desc: {
            en: 'After registration, sign in to open your studio dashboard and begin your first craft journey.',
            hi: 'पंजीकरण के बाद साइन इन करें और अपना स्टूडियो डैशबोर्ड खोलें।',
            kn: 'ನೋಂದಣಿಯ ನಂತರ ಸೈನ್ ಇನ್ ಮಾಡಿ ಮತ್ತು ನಿಮ್ಮ ಸ್ಟುಡಿಯೊ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ತೆರೆಯಿರಿ.',
        },
        cta: {
            en: 'Tap Sign In',
            hi: 'साइन इन पर टैप करें',
            kn: 'ಸೈನ್ ಇನ್ ಮೇಲೆ ಟ್ಯಾಪ್ ಮಾಡಿ',
        },
        audio: {
            en: 'Sign in to continue into your studio dashboard.',
            hi: 'अपने स्टूडियो डैशबोर्ड में जाने के लिए साइन इन करें।',
            kn: 'ನಿಮ್ಮ ಸ್ಟುಡಿಯೊ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್‌ಗೆ ಮುಂದುವರಿಯಲು ಸೈನ್ ಇನ್ ಮಾಡಿ.',
        },
    },
    {
        id: 'studio-start-analysis',
        screen: 'studio',
        targetId: 'sim-btn-start-analysis',
        title: {
            en: 'Begin your craft journey',
            hi: 'अपनी क्राफ्ट यात्रा शुरू करें',
            kn: 'ನಿಮ್ಮ ಕರಕುಶಲ ಪ್ರಯಾಣ ಆರಂಭಿಸಿ',
        },
        desc: {
            en: 'The Studio dashboard shows your missions and lets you start a new analysis with one click.',
            hi: 'स्टूडियो डैशबोर्ड आपकी मिशन सूची दिखाता है और नया विश्लेषण शुरू करने देता है।',
            kn: 'ಸ್ಟುಡಿಯೊ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ನಿಮ್ಮ ಮಿಷನ್‌ಗಳನ್ನು ತೋರಿಸಿ ಹೊಸ ವಿಶ್ಲೇಷಣೆಯನ್ನು ಆರಂಭಿಸಲು ಅವಕಾಶ ನೀಡುತ್ತದೆ.',
        },
        cta: {
            en: 'Tap Start New Analysis',
            hi: 'नया विश्लेषण शुरू करें',
            kn: 'ಹೊಸ ವಿಶ್ಲೇಷಣೆ ಆರಂಭಿಸಿ',
        },
        audio: {
            en: 'From the studio dashboard, start a new analysis.',
            hi: 'स्टूडियो डैशबोर्ड से नया विश्लेषण शुरू करें।',
            kn: 'ಸ್ಟುಡಿಯೊ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್‌ನಿಂದ ಹೊಸ ವಿಶ್ಲೇಷಣೆ ಆರಂಭಿಸಿ.',
        },
    },
    {
        id: 'upload-photo',
        screen: 'upload',
        targetId: 'sim-btn-upload-zone',
        title: {
            en: 'Upload your handcrafted item',
            hi: 'अपने हस्तनिर्मित उत्पाद को अपलोड करें',
            kn: 'ನಿಮ್ಮ ಕೈಕೆಲಸದ ವಸ್ತುವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ',
        },
        desc: {
            en: 'Drop or choose a clear image of the craft. This is the upload step that starts the mission.',
            hi: 'कला की साफ तस्वीर चुनें या ड्रॉप करें। इसी से मिशन शुरू होता है।',
            kn: 'ಕರಕುಶಲದ ಸ್ಪಷ್ಟ ಚಿತ್ರವನ್ನು ಆಯ್ಕೆಮಾಡಿ ಅಥವಾ ಬಿಡಿ. ಇದರಿಂದಲೇ ಮಿಷನ್ ಆರಂಭವಾಗುತ್ತದೆ.',
        },
        cta: {
            en: 'Tap the upload area',
            hi: 'अपलोड क्षेत्र पर टैप करें',
            kn: 'ಅಪ್‌ಲೋಡ್ ಪ್ರದೇಶದ ಮೇಲೆ ಟ್ಯಾಪ್ ಮಾಡಿ',
        },
        audio: {
            en: 'Upload a clear image of the handmade craft.',
            hi: 'हस्तनिर्मित वस्तु की साफ तस्वीर अपलोड करें।',
            kn: 'ಕೈಕೆಲಸದ ವಸ್ತುವಿನ ಸ್ಪಷ್ಟ ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.',
        },
    },
    {
        id: 'analysis-start-interview',
        screen: 'analysis',
        targetId: 'sim-btn-start-interview',
        title: {
            en: 'Review the visual analysis',
            hi: 'दृश्य विश्लेषण देखें',
            kn: 'ದೃಶ್ಯ ವಿಶ್ಲೇಷಣೆಯನ್ನು ಪರಿಶೀಲಿಸಿ',
        },
        desc: {
            en: 'CraftConnect identifies the craft, shows confidence, and invites the artisan interview to enrich the listing.',
            hi: 'CraftConnect शिल्प की पहचान करता है, भरोसे का स्तर दिखाता है और इंटरव्यू के लिए आगे बढ़ाता है।',
            kn: 'CraftConnect ಕರಕುಶಲವನ್ನು ಗುರುತಿಸಿ, ವಿಶ್ವಾಸ ಮಟ್ಟವನ್ನು ತೋರಿಸಿ, ಸಂದರ್ಶನದತ್ತ ಮುಂದುವರಿಸುತ್ತದೆ.',
        },
        cta: {
            en: 'Tap Start Interview',
            hi: 'इंटरव्यू शुरू करें',
            kn: 'ಸಂದರ್ಶನ ಆರಂಭಿಸಿ',
        },
        audio: {
            en: 'Review the visual analysis, then continue to the interview.',
            hi: 'दृश्य विश्लेषण देखें और फिर इंटरव्यू पर जाएं।',
            kn: 'ದೃಶ್ಯ ವಿಶ್ಲೇಷಣೆಯನ್ನು ನೋಡಿ ನಂತರ ಸಂದರ್ಶನಕ್ಕೆ ಮುಂದುವರಿಯಿರಿ.',
        },
    },
    {
        id: 'interview-record',
        screen: 'interview',
        targetId: 'sim-btn-record',
        title: {
            en: 'Record your answer',
            hi: 'अपना उत्तर रिकॉर्ड करें',
            kn: 'ನಿಮ್ಮ ಉತ್ತರವನ್ನು ದಾಖಲಿಸಿ',
        },
        desc: {
            en: 'The interview page captures the artisan voice in a guided sequence of simple questions.',
            hi: 'इंटरव्यू पेज आसान सवालों के माध्यम से कारीगर की आवाज़ दर्ज करता है।',
            kn: 'ಸಂದರ್ಶನ ಪುಟ ಸರಳ ಪ್ರಶ್ನೆಗಳ ಮೂಲಕ ಕರಕುಶಲಕರ ಧ್ವನಿಯನ್ನು ದಾಖಲಿಸುತ್ತದೆ.',
        },
        cta: {
            en: 'Tap Voice Input',
            hi: 'वॉइस इनपुट पर टैप करें',
            kn: 'ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಮೇಲೆ ಟ್ಯಾಪ್ ಮಾಡಿ',
        },
        audio: {
            en: 'Record your answer in your preferred language.',
            hi: 'अपनी पसंदीदा भाषा में उत्तर रिकॉर्ड करें।',
            kn: 'ನಿಮ್ಮ ಇಷ್ಟದ ಭಾಷೆಯಲ್ಲಿ ಉತ್ತರವನ್ನು ದಾಖಲಿಸಿ.',
        },
    },
    {
        id: 'interview-transcribe',
        screen: 'interview',
        targetId: 'sim-btn-transcribe',
        title: {
            en: 'Transcribe the response',
            hi: 'उत्तर का लिप्यंतरण करें',
            kn: 'ಉತ್ತರವನ್ನು ಲಿಪ್ಯಂತರಿಸಿ',
        },
        desc: {
            en: 'After recording, the answer is transcribed and prepared for review before moving forward.',
            hi: 'रिकॉर्डिंग के बाद उत्तर का लिप्यंतरण होता है और उसे समीक्षा के लिए तैयार किया जाता है।',
            kn: 'ದಾಖಲಿಸಿದ ನಂತರ ಉತ್ತರವನ್ನು ಲಿಪ್ಯಂತರಿಸಿ ಪರಿಶೀಲನೆಗೆ ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತದೆ.',
        },
        cta: {
            en: 'Tap Transcribe',
            hi: 'लिप्यंतरण पर टैप करें',
            kn: 'ಲಿಪ್ಯಂತರಿಸಿ ಮೇಲೆ ಟ್ಯಾಪ್ ಮಾಡಿ',
        },
        audio: {
            en: 'Transcribe the recorded answer.',
            hi: 'रिकॉर्ड किए गए उत्तर का लिप्यंतरण करें।',
            kn: 'ದಾಖಲಿಸಿದ ಉತ್ತರವನ್ನು ಲಿಪ್ಯಂತರಿಸಿ.',
        },
    },
    {
        id: 'interview-confirm',
        screen: 'interview',
        targetId: 'sim-btn-confirm',
        title: {
            en: 'Confirm and continue',
            hi: 'पुष्टि करें और आगे बढ़ें',
            kn: 'ದೃಢೀಕರಿಸಿ ಮತ್ತು ಮುಂದುವರಿಯಿರಿ',
        },
        desc: {
            en: 'Once the response looks right, confirm it and move into the editable draft listing.',
            hi: 'उत्तर सही लगे तो उसकी पुष्टि करें और ड्राफ्ट लिस्टिंग पर जाएं।',
            kn: 'ಉತ್ತರ ಸರಿಯಾಗಿ ಕಂಡರೆ ದೃಢೀಕರಿಸಿ ಮತ್ತು ಕರಡು ಪಟ್ಟಿಗೆ ಹೋಗಿ.',
        },
        cta: {
            en: 'Tap Confirm and Continue',
            hi: 'पुष्टि करें और आगे बढ़ें',
            kn: 'ದೃಢೀಕರಿಸಿ ಮತ್ತು ಮುಂದುವರಿಯಿರಿ',
        },
        audio: {
            en: 'Confirm the answer to continue to the draft listing.',
            hi: 'ड्राफ्ट लिस्टिंग पर जाने के लिए उत्तर की पुष्टि करें।',
            kn: 'ಕರಡು ಪಟ್ಟಿಗೆ ಮುಂದುವರಿಯಲು ಉತ್ತರವನ್ನು ದೃಢೀಕರಿಸಿ.',
        },
    },
    {
        id: 'draft-review',
        screen: 'draft',
        targetId: 'sim-btn-go-to-review',
        title: {
            en: 'Shape the draft listing',
            hi: 'ड्राफ्ट लिस्टिंग को संवारें',
            kn: 'ಕರಡು ಪಟ್ಟಿಯನ್ನು ರೂಪಿಸಿ',
        },
        desc: {
            en: 'The draft listing is editable, giving the artisan a clean starting point before the final review.',
            hi: 'ड्राफ्ट लिस्टिंग संपादन योग्य है, जिससे अंतिम समीक्षा से पहले साफ शुरुआत मिलती है।',
            kn: 'ಕರಡು ಪಟ್ಟಿ ಸಂಪಾದಿಸಬಹುದಾದದ್ದು; ಅಂತಿಮ ಪರಿಶೀಲನೆಗೆ ಮುನ್ನ ಇದು ಉತ್ತಮ ಆರಂಭ ನೀಡುತ್ತದೆ.',
        },
        cta: {
            en: 'Tap Go to Review',
            hi: 'समीक्षा पर जाएं',
            kn: 'ಪರಿಶೀಲನೆಗೆ ಹೋಗಿ',
        },
        audio: {
            en: 'Review the AI draft and move to the final review stage.',
            hi: 'एआई ड्राफ्ट देखें और अंतिम समीक्षा पर जाएं।',
            kn: 'ಎಐ ಕರಡನ್ನು ನೋಡಿ ಅಂತಿಮ ಪರಿಶೀಲನೆಗೆ ಮುಂದುವರಿಯಿರಿ.',
        },
    },
    {
        id: 'review-seal',
        screen: 'review',
        targetId: 'sim-btn-seal',
        title: {
            en: 'Seal the listing',
            hi: 'लिस्टिंग को सील करें',
            kn: 'ಪಟ್ಟಿಯನ್ನು ಮುದ್ರಿಸಿ',
        },
        desc: {
            en: 'The review page checks readiness and archives the mission into the private collection.',
            hi: 'रिव्यू पेज तैयारियों की जांच करता है और मिशन को निजी संग्रह में सुरक्षित करता है।',
            kn: 'ಪರಿಶೀಲನೆ ಪುಟ ಸಿದ್ಧತೆಯನ್ನು ಪರಿಶೀಲಿಸಿ ಮಿಷನ್ ಅನ್ನು ಖಾಸಗಿ ಸಂಗ್ರಹಕ್ಕೆ ಸಂಗ್ರಹಿಸುತ್ತದೆ.',
        },
        cta: {
            en: 'Tap Seal and Archive',
            hi: 'सील और संग्रहित करें',
            kn: 'ಮುದ್ರಿಸಿ ಮತ್ತು ಸಂಗ್ರಹಿಸಿ',
        },
        audio: {
            en: 'Seal and archive the craft once all checks are complete.',
            hi: 'सभी जाँच पूरी होने पर क्राफ्ट को सील और संग्रहित करें।',
            kn: 'ಎಲ್ಲ ಪರಿಶೀಲನೆಗಳು ಪೂರ್ಣಗೊಂಡ ನಂತರ ಕರಕುಶಲವನ್ನು ಮುದ್ರಿಸಿ ಸಂಗ್ರಹಿಸಿ.',
        },
    },
    {
        id: 'collection-open',
        screen: 'collection',
        targetId: 'sim-btn-mission-card',
        title: {
            en: 'Open the private collection',
            hi: 'निजी संग्रह खोलें',
            kn: 'ಖಾಸಗಿ ಸಂಗ್ರಹವನ್ನು ತೆರೆಯಿರಿ',
        },
        desc: {
            en: 'Sealed works appear in the Private Collection as cataloged entries ready for reference and sharing.',
            hi: 'सील किए गए कार्य निजी संग्रह में सूचीबद्ध प्रविष्टियों के रूप में दिखाई देते हैं।',
            kn: 'ಮುದ್ರಿತ ಕೃತಿಗಳು ಖಾಸಗಿ ಸಂಗ್ರಹದಲ್ಲಿ ದಾಖಲಾದ ನೊಂದಣಿಗಳಾಗಿ ಕಾಣಿಸುತ್ತವೆ.',
        },
        cta: {
            en: 'Tap the collection card',
            hi: 'संग्रह कार्ड पर टैप करें',
            kn: 'ಸಂಗ್ರಹ ಕಾರ್ಡ್ ಮೇಲೆ ಟ್ಯಾಪ್ ಮಾಡಿ',
        },
        audio: {
            en: 'Open the sealed work from the private collection.',
            hi: 'निजी संग्रह से सील किए गए कार्य को खोलें।',
            kn: 'ಖಾಸಗಿ ಸಂಗ್ರಹದಿಂದ ಮುದ್ರಿತ ಕೃತಿಯನ್ನು ತೆರೆಯಿರಿ.',
        },
    },
    {
        id: 'report-download',
        screen: 'report',
        targetId: 'sim-btn-download',
        title: {
            en: 'Open the artisan report',
            hi: 'कारीगर रिपोर्ट खोलें',
            kn: 'ಕರಕುಶಲಕರ ವರದಿಯನ್ನು ತೆರೆಯಿರಿ',
        },
        desc: {
            en: 'The report page presents the polished listing summary and lets you download the final artisan report.',
            hi: 'रिपोर्ट पेज तैयार सारांश दिखाता है और अंतिम कारीगर रिपोर्ट डाउनलोड करने देता है।',
            kn: 'ವರದಿ ಪುಟ ಅಂತಿಮ ಸಾರಾಂಶವನ್ನು ತೋರಿಸಿ ಕರಕುಶಲಕರ ವರದಿಯನ್ನು ಡೌನ್‌ಲೋಡ್ ಮಾಡಲು ಅವಕಾಶ ನೀಡುತ್ತದೆ.',
        },
        cta: {
            en: 'Tap Download Report',
            hi: 'रिपोर्ट डाउनलोड करें',
            kn: 'ವರದಿಯನ್ನು ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ',
        },
        audio: {
            en: 'Open and download the artisan report.',
            hi: 'कारीगर रिपोर्ट खोलें और डाउनलोड करें।',
            kn: 'ಕರಕುಶಲಕರ ವರದಿಯನ್ನು ತೆರೆಯಿರಿ ಮತ್ತು ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ.',
        },
    },
    {
        id: 'conversation-input',
        screen: 'conversation',
        targetId: 'sim-inp-message',
        title: {
            en: 'Use the conversation assistant',
            hi: 'संवाद सहायक का उपयोग करें',
            kn: 'ಸಂಭಾಷಣೆ ಸಹಾಯಕವನ್ನು ಬಳಸಿ',
        },
        desc: {
            en: 'The assistant helps artisans understand buyer messages and draft polished replies from the same frontend flow.',
            hi: 'यह सहायक खरीदार संदेश समझने और जवाब तैयार करने में मदद करता है।',
            kn: 'ಈ ಸಹಾಯಕ ಖರೀದಿದಾರರ ಸಂದೇಶಗಳನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳಲು ಮತ್ತು ಉತ್ತರಗಳನ್ನು ರಚಿಸಲು ಸಹಾಯ ಮಾಡುತ್ತದೆ.',
        },
        cta: {
            en: 'Tap the message input',
            hi: 'संदेश बॉक्स पर टैप करें',
            kn: 'ಸಂದೇಶ ಬಾಕ್ಸ್ ಮೇಲೆ ಟ್ಯಾಪ್ ಮಾಡಿ',
        },
        audio: {
            en: 'Use the conversation assistant to translate and draft replies.',
            hi: 'अनुवाद और उत्तर तैयार करने के लिए संवाद सहायक का उपयोग करें।',
            kn: 'ಅನುವಾದ ಮತ್ತು ಉತ್ತರ ರಚಿಸಲು ಸಂಭಾಷಣೆ ಸಹಾಯಕವನ್ನು ಬಳಸಿ.',
        },
    },
]
