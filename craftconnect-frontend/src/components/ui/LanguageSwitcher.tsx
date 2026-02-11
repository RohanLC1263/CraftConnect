import { useTranslation } from 'react-i18next';
import { getSupportedLanguages, setStoredLanguage } from '@/i18n';
import { Globe } from 'lucide-react';
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Button } from "@/components/ui/button";

export function LanguageSwitcher() {
    const { i18n } = useTranslation();
    const languages = getSupportedLanguages();
    const currentLang = i18n.language;

    const handleChange = (langCode: string) => {
        setStoredLanguage(langCode);
    };

    return (
        <DropdownMenu>
            <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="sm" className="gap-2">
                    <Globe className="h-4 w-4" />
                    <span className="hidden sm:inline">
                        {languages.find(l => l.code === currentLang)?.nativeName || 'English'}
                    </span>
                </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
                {languages.map((lang) => (
                    <DropdownMenuItem
                        key={lang.code}
                        onClick={() => handleChange(lang.code)}
                        className={currentLang === lang.code ? 'bg-accent' : ''}
                    >
                        <span className="font-medium">{lang.nativeName}</span>
                        <span className="ml-2 text-muted-foreground text-xs">({lang.name})</span>
                    </DropdownMenuItem>
                ))}
            </DropdownMenuContent>
        </DropdownMenu>
    );
}
