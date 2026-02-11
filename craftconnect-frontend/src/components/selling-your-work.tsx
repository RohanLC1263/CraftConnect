"use client"

import type { SellingYourWorkProps } from '@/types/selling-your-work';
import type { CatalogEntry } from '@/types/private-collection';
import { useTranslation } from 'react-i18next';

// --- Reusable UI Components ---

function ModuleHeader({ title, description }: { title: string; description: string }) {
    return (
        <div className="space-y-4 mb-12">
            <h2 className="text-3xl md:text-4xl font-serif text-midnight-indigo">{title}</h2>
            <p className="text-lg text-muted-foreground font-light leading-relaxed max-w-2xl">
                {description}
            </p>
        </div>
    );
}

function TextBlock({ title, content, keyPoint }: { title: string; content: string[]; keyPoint?: string }) {
    return (
        <div className="space-y-4 py-8 border-t border-stone-200 first:border-0">
            <h3 className="text-xl font-serif text-midnight-indigo">{title}</h3>
            <div className="space-y-4">
                {content.map((paragraph, idx) => (
                    <p key={idx} className="text-base text-deep-charcoal font-light leading-relaxed">
                        {paragraph}
                    </p>
                ))}
            </div>
            {keyPoint && (
                <div className="bg-canvas border-l-4 border-terracotta p-4 mt-6">
                    <p className="text-sm text-deep-charcoal italic font-medium">
                        {keyPoint}
                    </p>
                </div>
            )}
        </div>
    );
}

// --- Module 1: How Marketplaces See Handcrafted Work ---

// --- Module 1: How Marketplaces See Handcrafted Work ---
function Module1() {
    const { t } = useTranslation();
    return (
        <section className="max-w-3xl mx-auto py-16">
            <ModuleHeader
                title={t("selling.module1.title")}
                description={t("selling.module1.subtitle")}
            />

            <TextBlock
                title={t("selling.module1.images.title")}
                content={[
                    t("selling.module1.images.p1"),
                    t("selling.module1.images.p2")
                ]}
                keyPoint={t("selling.module1.images.key")}
            />

            <TextBlock
                title={t("selling.module1.care.title")}
                content={[
                    t("selling.module1.care.p1"),
                    t("selling.module1.care.p2")
                ]}
            />

            <TextBlock
                title={t("selling.module1.dimensions.title")}
                content={[
                    t("selling.module1.dimensions.p1"),
                    t("selling.module1.dimensions.p2")
                ]}
                keyPoint={t("selling.module1.dimensions.key")}
            />

            <TextBlock
                title={t("selling.module1.trust.title")}
                content={[
                    t("selling.module1.trust.p1"),
                    t("selling.module1.trust.p2")
                ]}
            />
        </section>
    );
}

// --- Module 2: Catalog to Listing Mapping ---

function Module2({ examples }: { examples: CatalogEntry[] }) {
    const { t } = useTranslation();
    const exampleEntry = examples[0] || {
        title: t("selling.module2.example.title"),
        image_url: "/madhubani-example.jpg",
        catalog_entry_id: "CC-0000"
    };

    return (
        <section className="max-w-4xl mx-auto py-16 bg-canvas/30 rounded-xl px-8 md:px-16 my-16">
            <ModuleHeader
                title={t("selling.module2.title")}
                description={t("selling.module2.subtitle")}
            />

            <div className="grid grid-cols-1 md:grid-cols-2 gap-12 items-center">
                {/* Left: Component */}
                <div className="space-y-8 relative">
                    <div className="absolute right-0 top-1/2 -mr-6 hidden md:block text-stone-300 transform -translate-y-1/2">
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <path d="M5 12h14m-7-7 7 7-7 7" />
                        </svg>
                    </div>

                    <div className="space-y-4">
                        <p className="text-xs uppercase tracking-wider text-muted-foreground text-center md:text-left">{t("selling.module2.your_catalog")}</p>

                        {/* Mock Catalog Card */}
                        <div className="bg-white p-4 border-2 border-stone-200 rounded-lg shadow-sm">
                            <div className="aspect-[4/3] bg-stone-100 mb-4 rounded-sm overflow-hidden border border-stone-100">
                                <img src={exampleEntry.image_url} alt="Artwork" className="w-full h-full object-cover" />
                            </div>
                            <h4 className="font-serif text-lg text-midnight-indigo">{exampleEntry.title}</h4>
                            <div className="mt-2 space-y-1 text-sm text-muted-foreground">
                                <p>{t("selling.module2.materials")}: {t("selling.module2.example.materials_val")}</p>
                                <p>{t("selling.module2.care")}: {t("selling.module2.example.care_val")}</p>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Right: Explanation */}
                <div className="space-y-8">
                    <div className="space-y-4">
                        <p className="text-xs uppercase tracking-wider text-forest-jade">{t("selling.module2.how_used")}</p>

                        <div className="space-y-6">
                            <div className="relative pl-6 border-l-2 border-stone-100">
                                <h5 className="font-medium text-midnight-indigo mb-1">{t("selling.module2.title_map")}</h5>
                                <p className="text-sm font-light text-deep-charcoal">{t("selling.module2.title_desc")}</p>
                            </div>

                            <div className="relative pl-6 border-l-2 border-stone-100">
                                <h5 className="font-medium text-midnight-indigo mb-1">{t("selling.module2.images_map")}</h5>
                                <p className="text-sm font-light text-deep-charcoal">{t("selling.module2.images_desc")}</p>
                            </div>

                            <div className="relative pl-6 border-l-2 border-stone-100">
                                <h5 className="font-medium text-midnight-indigo mb-1">{t("selling.module2.materials_map")}</h5>
                                <p className="text-sm font-light text-deep-charcoal">{t("selling.module2.materials_desc")}</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </section>
    );
}

// --- Module 3: Common Realities ---

function Module3() {
    const { t } = useTranslation();
    return (
        <section className="max-w-3xl mx-auto py-16">
            <ModuleHeader
                title={t("selling.module3.title")}
                description={t("selling.module3.subtitle")}
            />

            <div className="space-y-4">
                <details className="group border border-stone-200 rounded-lg bg-white open:bg-stone-50 transition-all p-4">
                    <summary className="cursor-pointer font-serif text-lg text-midnight-indigo flex justify-between items-center group-hover:text-terracotta transition-colors">
                        {t("selling.module3.returns.title")}
                        <span className="text-stone-400 group-open:rotate-180 transition-transform">▼</span>
                    </summary>
                    <div className="mt-4 text-base font-light text-deep-charcoal leading-relaxed space-y-2">
                        <p>{t("selling.module3.returns.p1")}</p>
                        <ul className="list-disc pl-5 space-y-1 text-stone-600">
                            <li>{t("selling.module3.returns.reason1")}</li>
                            <li>{t("selling.module3.returns.reason2")}</li>
                            <li>{t("selling.module3.returns.reason3")}</li>
                        </ul>
                        <p className="text-sm italic mt-2 text-stone-500">{t("selling.module3.returns.note")}</p>
                    </div>
                </details>

                <details className="group border border-stone-200 rounded-lg bg-white open:bg-stone-50 transition-all p-4">
                    <summary className="cursor-pointer font-serif text-lg text-midnight-indigo flex justify-between items-center group-hover:text-terracotta transition-colors">
                        {t("selling.module3.questions.title")}
                        <span className="text-stone-400 group-open:rotate-180 transition-transform">▼</span>
                    </summary>
                    <div className="mt-4 text-base font-light text-deep-charcoal leading-relaxed space-y-2">
                        <p>{t("selling.module3.questions.p1")}</p>
                        <p>{t("selling.module3.questions.p2")}</p>
                    </div>
                </details>

                <details className="group border border-stone-200 rounded-lg bg-white open:bg-stone-50 transition-all p-4">
                    <summary className="cursor-pointer font-serif text-lg text-midnight-indigo flex justify-between items-center group-hover:text-terracotta transition-colors">
                        {t("selling.module3.commissions.title")}
                        <span className="text-stone-400 group-open:rotate-180 transition-transform">▼</span>
                    </summary>
                    <div className="mt-4 text-base font-light text-deep-charcoal leading-relaxed space-y-2">
                        <p>{t("selling.module3.commissions.p1")}</p>
                        <ul className="list-disc pl-5 space-y-1 text-stone-600">
                            <li>{t("selling.module3.commissions.benefit1")}</li>
                            <li>{t("selling.module3.commissions.benefit2")}</li>
                            <li>{t("selling.module3.commissions.benefit3")}</li>
                            <li>{t("selling.module3.commissions.benefit4")}</li>
                        </ul>
                        <p>{t("selling.module3.commissions.p2")}</p>
                    </div>
                </details>

                <details className="group border border-stone-200 rounded-lg bg-white open:bg-stone-50 transition-all p-4">
                    <summary className="cursor-pointer font-serif text-lg text-midnight-indigo flex justify-between items-center group-hover:text-terracotta transition-colors">
                        {t("selling.module3.first_sale.title")}
                        <span className="text-stone-400 group-open:rotate-180 transition-transform">▼</span>
                    </summary>
                    <div className="mt-4 text-base font-light text-deep-charcoal leading-relaxed space-y-2">
                        <p>{t("selling.module3.first_sale.p1")}</p>
                        <p>{t("selling.module3.first_sale.p2")}</p>
                    </div>
                </details>
            </div>
        </section>
    );
}

// --- Module 4: Digital Basics ---

function Module4() {
    const { t } = useTranslation();
    return (
        <section className="max-w-3xl mx-auto py-16">
            <ModuleHeader
                title={t("selling.module4.title")}
                description={t("selling.module4.subtitle")}
            />

            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                <div className="space-y-3 p-6 border border-stone-200 rounded-lg bg-white">
                    <h4 className="font-serif text-lg text-midnight-indigo">{t("selling.module4.writing.title")}</h4>
                    <p className="text-sm font-light text-deep-charcoal leading-relaxed">
                        {t("selling.module4.writing.desc")}
                    </p>
                </div>

                <div className="space-y-3 p-6 border border-stone-200 rounded-lg bg-white">
                    <h4 className="font-serif text-lg text-midnight-indigo">{t("selling.module4.photos.title")}</h4>
                    <p className="text-sm font-light text-deep-charcoal leading-relaxed">
                        {t("selling.module4.photos.desc")}
                    </p>
                </div>

                <div className="space-y-3 p-6 border border-stone-200 rounded-lg bg-white">
                    <h4 className="font-serif text-lg text-midnight-indigo">{t("selling.module4.replies.title")}</h4>
                    <p className="text-sm font-light text-deep-charcoal leading-relaxed">
                        {t("selling.module4.replies.desc")}
                    </p>
                </div>

                <div className="space-y-3 p-6 border border-stone-200 rounded-lg bg-white">
                    <h4 className="font-serif text-lg text-midnight-indigo">{t("selling.module4.records.title")}</h4>
                    <p className="text-sm font-light text-deep-charcoal leading-relaxed">
                        {t("selling.module4.records.desc")}
                    </p>
                </div>

            </div>
        </section>
    );
}


// --- Main Container ---

export function SellingYourWork({ catalogEntries, className = '' }: SellingYourWorkProps) {
    const { t } = useTranslation();
    return (
        <div className={`min-h-screen bg-white ${className}`}>
            {/* Intro Hero */}
            <div className="bg-canvas border-b border-stone-200">
                <div className="max-w-4xl mx-auto px-8 py-20 text-center space-y-6">
                    <h1 className="text-5xl md:text-6xl font-serif font-normal text-midnight-indigo tracking-tight">
                        {t("selling.hero.title")}
                    </h1>
                    <p className="text-xl text-deep-charcoal font-light leading-relaxed">
                        {t("selling.hero.subtitle")}
                    </p>
                    <div className="pt-8">
                        <span className="inline-block w-16 h-1 bg-terracotta/30 rounded-full"></span>
                    </div>
                </div>
            </div>

            <div className="px-8">
                <Module1 />

                <div className="w-full h-px bg-stone-200 max-w-4xl mx-auto" />

                <Module2 examples={catalogEntries} />

                <div className="w-full h-px bg-stone-200 max-w-4xl mx-auto" />

                <Module3 />

                <div className="w-full h-px bg-stone-200 max-w-4xl mx-auto" />

                <Module4 />
            </div>

            {/* Footer / Conclusion */}
            <div className="bg-canvas border-t border-stone-200 mt-20">
                <div className="max-w-3xl mx-auto px-8 py-20 text-center space-y-6">
                    <h2 className="text-2xl font-serif text-midnight-indigo">{t("selling.footer.title")}</h2>
                    <p className="text-lg text-muted-foreground font-light leading-relaxed">
                        {t("selling.footer.message")}
                    </p>
                </div>
            </div>
        </div>
    );
}
