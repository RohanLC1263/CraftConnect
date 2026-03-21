import fs from 'fs';
import path from 'path';

const outPath = 'd:\\Projects\\CraftConnect\\requested_files.md';
const basePath = 'd:\\Projects\\CraftConnect\\craftconnect-frontend';
const files = [
    'src/components/layout/AppHeader.tsx',
    'src/components/navigation-spine.tsx',
    'src/components/chapters/empty-easel.tsx',
    'src/components/chapters/visual-inspection.tsx',
    'src/components/chapters/makers-mark.tsx',
    'src/components/chapters/working-draft.tsx',
    'src/components/chapters/curators-seal.tsx',
    'src/pages/LoginPage.tsx',
    'src/pages/SignupPage.tsx',
    'src/pages/DashboardPage.tsx',
    'src/pages/CollectionPage.tsx',
    'src/pages/ReportPage.tsx',
    'src/pages/studio/VisualAnalysisPage.tsx',
    'src/pages/studio/InterviewPage.tsx',
    'src/pages/studio/DraftListingPage.tsx',
    'src/pages/studio/ReviewSealPage.tsx',
    'src/pages/studio/ConversationPage.tsx',
    'src/pages/studio/StudioLayout.tsx',
    'src/components/interview/interview-flow.tsx',
    'src/components/interview/question-card.tsx',
    'src/components/interview/chat-bubble.tsx',
    'src/components/mission-card.tsx',
    'src/components/private-collection.tsx',
    'src/components/report/ListingPreviewCard.tsx',
    'src/components/report/TrustProfileCard.tsx',
    'src/components/report/MarketIntelCard.tsx',
    'src/index.css'
];

let out = '# Requested File Contents\n\n';
for (const f of files) {
    const p = path.join(basePath, f);
    out += `## \`${f}\`\n\n`;
    if (fs.existsSync(p)) {
        const ext = path.extname(f).substring(1) || 'text';
        out += '```' + ext + '\n' + fs.readFileSync(p, 'utf8') + '\n```\n\n';
    } else {
        out += '_File does not exist._\n\n';
    }
}

fs.writeFileSync(outPath, out);
console.log('Successfully wrote all file contents to artifact.');
