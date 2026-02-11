-- Seed Data: Interview Questions
-- Created: 2026-02-07
-- Description: Inserts 5 predefined interview questions in English, Hindi, and Kannada

INSERT OR REPLACE INTO interview_questions (id, order_index, category, english_text, hindi_text, kannada_text) VALUES
(
    'subject_matter',
    0,
    'subject',
    'What is depicted in this painting? What story does it tell?',
    'इस पेंटिंग में क्या दिखाया गया है? यह कौन सी कहानी बताती है?',
    'ಈ ಚಿತ್ರದಲ್ಲಿ ಏನು ತೋರಿಸಲಾಗಿದೆ? ಇದು ಯಾವ ಕಥೆಯನ್ನು ಹೇಳುತ್ತದೆ?'
),
(
    'special_technique',
    1,
    'technique',
    'What special techniques or methods did you use in this painting?',
    'इस पेंटिंग में आपने कौन सी खास तकनीक या विधि का इस्तेमाल किया?',
    'ಈ ಚಿತ್ರದಲ್ಲಿ ನೀವು ಯಾವ ವಿಶೇಷ ತಂತ್ರ ಅಥವಾ ವಿಧಾನವನ್ನು ಬಳಸಿದ್ದೀರಿ?'
),
(
    'time_investment',
    2,
    'time',
    'How long did it take you to create this piece?',
    'इस कलाकृति को बनाने में आपको कितना समय लगा?',
    'ಈ ಕಲಾಕೃತಿಯನ್ನು ರಚಿಸಲು ನಿಮಗೆ ಎಷ್ಟು ಸಮಯ ತೆಗೆದುಕೊಂಡಿತು?'
),
(
    'personal_inspiration',
    3,
    'story',
    'What inspired you to create this specific piece? Is there a personal story?',
    'इस विशेष कलाकृति को बनाने के लिए आपको किस बात ने प्रेरित किया? क्या कोई व्यक्तिगत कहानी है?',
    'ಈ ನಿರ್ದಿಷ್ಟ ಕಲಾಕೃತಿಯನ್ನು ರಚಿಸಲು ನಿಮಗೆ ಏನು ಪ್ರೇರಣೆ ನೀಡಿತು? ವೈಯಕ್ತಿಕ ಕಥೆ ಇದೆಯೇ?'
),
(
    'unique_elements',
    4,
    'uniqueness',
    'What makes this painting unique or different from others?',
    'यह पेंटिंग दूसरों से अलग या खास क्यों है?',
    'ಈ ಚಿತ್ರವನ್ನು ಇತರರಿಗಿಂತ ವಿಶಿಷ್ಟ ಅಥವಾ ವಿಭಿನ್ನವಾಗಿಸುವುದು ಯಾವುದು?'
);
