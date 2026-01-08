"use client"

import type { SellingYourWorkProps } from '@/types/selling-your-work';
import type { CatalogEntry } from '@/types/private-collection';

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

function Module1() {
    return (
        <section className="max-w-3xl mx-auto py-16">
            <ModuleHeader
                title="How Marketplaces See Handcrafted Work"
                description="Online platforms have specific requirements for listings. Understanding why these exist helps you prepare your work for a wider audience."
            />

            <TextBlock
                title="Why Multiple Images Are Required"
                content={[
                    "Marketplaces ask for multiple images because online buyers cannot touch or examine your work in person. Each angle helps them understand the physical reality of the object.",
                    "The front view shows overall design, the back view reveals construction quality, and detail shots prove your craftsmanship. Context shots help them imagine it in their space."
                ]}
                keyPoint="This isn't about marketing—it's about replacing the experience of holding your work in their hands."
            />

            <TextBlock
                title="Why Care Instructions Matter"
                content={[
                    "When you sell handcrafted items, buyers need to know how to preserve them. Care instructions prevent accidental damage (like washing a dry-clean item) and disappointed returns.",
                    "Marketplaces require this because it protects both you and the buyer from preventable mistakes."
                ]}
            />

            <TextBlock
                title="Why Dimensions and Materials Are Mandatory"
                content={[
                    "Platforms ask for exact dimensions and materials for specific legal and practical reasons. Customs regulations require material disclosure, and safety standards apply to certain categories.",
                    "Buyers also have allergies or sensitivities, and shipping costs depend heavily on accurate size and weight."
                ]}
                keyPoint="This information isn't optional—it's compliance."
            />

            <TextBlock
                title="Why Consistency Builds Trust"
                content={[
                    "When your listing matches what arrives in the mail, buyers trust you. Consistency means photos show the actual item, descriptions match the physical product, and listed materials are accurate.",
                    "Trust leads to repeat buyers and positive reviews, which are the currency of online marketplaces."
                ]}
            />
        </section>
    );
}

// --- Module 2: Catalog to Listing Mapping ---

function Module2({ examples }: { examples: CatalogEntry[] }) {
    const exampleEntry = examples[0] || {
        title: "Authentic Madhubani Handcrafted Art",
        image_url: "/placeholder-art.jpg", // Fallback if no entry
        catalog_entry_id: "CC-0000"
    };

    return (
        <section className="max-w-4xl mx-auto py-16 bg-canvas/30 rounded-xl px-8 md:px-16 my-16">
            <ModuleHeader
                title="From Catalog Entry → Marketplace Listing"
                description="See how your sealed catalog entry maps directly to marketplace requirements."
            />

            <div className="grid grid-cols-1 md:grid-cols-2 gap-12">
                {/* Left: Component */}
                <div className="space-y-8">
                    <div className="space-y-4">
                        <p className="text-xs uppercase tracking-wider text-muted-foreground">Your Catalog Entry</p>

                        {/* Mock Catalog Card */}
                        <div className="bg-white p-4 border-2 border-stone-200 rounded-lg shadow-sm">
                            <div className="aspect-[4/3] bg-stone-100 mb-4 rounded-sm overflow-hidden border border-stone-100">
                                <img src={exampleEntry.image_url} alt="Artwork" className="w-full h-full object-cover" />
                            </div>
                            <h4 className="font-serif text-lg text-midnight-indigo">{exampleEntry.title}</h4>
                            <div className="mt-2 space-y-1 text-sm text-muted-foreground">
                                <p>Materials: 100% Cotton, Natural Dyes</p>
                                <p>Care: Dry Clean Only</p>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Right: Explanation */}
                <div className="space-y-8">
                    <div className="space-y-4">
                        <p className="text-xs uppercase tracking-wider text-forest-jade">How Marketplaces Use This</p>

                        <div className="space-y-6">
                            <div>
                                <h5 className="font-medium text-midnight-indigo mb-1">Title → Product Title</h5>
                                <p className="text-sm font-light text-deep-charcoal">Platforms display this strict naming format in search results to help buyers find specific crafts.</p>
                            </div>

                            <div>
                                <h5 className="font-medium text-midnight-indigo mb-1">Images → Primary Gallery</h5>
                                <p className="text-sm font-light text-deep-charcoal">These become your high-resolution indicators. Buyers zoom into these to examine details closely.</p>
                            </div>

                            <div>
                                <h5 className="font-medium text-midnight-indigo mb-1">Materials → Specifications</h5>
                                <p className="text-sm font-light text-deep-charcoal">This appears in the technical specifications section, required for customs and allergy compliance.</p>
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
    return (
        <section className="max-w-3xl mx-auto py-16">
            <ModuleHeader
                title="Common Marketplace Realities (Without Fear)"
                description="Demystifying the parts of selling that can feel intimidating. These are normal business realities, not personal failures."
            />

            <div className="space-y-4">
                <details className="group border border-stone-200 rounded-lg bg-white open:bg-stone-50 transition-all p-4">
                    <summary className="cursor-pointer font-serif text-lg text-midnight-indigo flex justify-between items-center group-hover:text-terracotta transition-colors">
                        Returns: Why They Happen
                        <span className="text-stone-400 group-open:rotate-180 transition-transform">▼</span>
                    </summary>
                    <div className="mt-4 text-base font-light text-deep-charcoal leading-relaxed space-y-2">
                        <p>Returns are a normal part of online selling. They happen for many reasons: buyers ordering the wrong size, screens showing colors differently, or simple changes of mind.</p>
                        <p>Most returns aren't about your craftsmanship—they're about the limitations of online shopping. What matters is handling them professionally with accurate photos and honest descriptions.</p>
                    </div>
                </details>

                <details className="group border border-stone-200 rounded-lg bg-white open:bg-stone-50 transition-all p-4">
                    <summary className="cursor-pointer font-serif text-lg text-midnight-indigo flex justify-between items-center group-hover:text-terracotta transition-colors">
                        Customer Questions
                        <span className="text-stone-400 group-open:rotate-180 transition-transform">▼</span>
                    </summary>
                    <div className="mt-4 text-base font-light text-deep-charcoal leading-relaxed space-y-2">
                        <p>Buyers will ask questions like "Can you make this in blue?" or "Is this safe for kids?". This is healthy engagement.</p>
                        <p>Responding clearly and respectfully builds trust. You don't need to say yes to every request, but a polite response leaves a lasting positive impression.</p>
                    </div>
                </details>

                <details className="group border border-stone-200 rounded-lg bg-white open:bg-stone-50 transition-all p-4">
                    <summary className="cursor-pointer font-serif text-lg text-midnight-indigo flex justify-between items-center group-hover:text-terracotta transition-colors">
                        Platform Commissions (Conceptual)
                        <span className="text-stone-400 group-open:rotate-180 transition-transform">▼</span>
                    </summary>
                    <div className="mt-4 text-base font-light text-deep-charcoal leading-relaxed space-y-2">
                        <p>Marketplaces charge commissions to cover payment processing, support, and platform maintenance. This is the cost of reaching buyers you wouldn't find otherwise.</p>
                        <p>Factor this into your pricing, but don't artificially inflate prices to "beat" the commission—buyers compare prices across sellers.</p>
                    </div>
                </details>

                <details className="group border border-stone-200 rounded-lg bg-white open:bg-stone-50 transition-all p-4">
                    <summary className="cursor-pointer font-serif text-lg text-midnight-indigo flex justify-between items-center group-hover:text-terracotta transition-colors">
                        Responsibility & Communication
                        <span className="text-stone-400 group-open:rotate-180 transition-transform">▼</span>
                    </summary>
                    <div className="mt-4 text-base font-light text-deep-charcoal leading-relaxed space-y-2">
                        <p>You provide the service, the platform provides the space. You are responsible for shipping on time, packaging safely, and communicating.</p>
                        <p>Good communication prevents most problems. Update buyers if there's a delay, and answer questions within 24 hours.</p>
                    </div>
                </details>
            </div>
        </section>
    );
}

// --- Module 4: Digital Basics ---

function Module4() {
    return (
        <section className="max-w-3xl mx-auto py-16">
            <ModuleHeader
                title="Digital Basics for Independent Artisans"
                description="Foundational skills for presenting yourself in the digital world. These small habits make a big difference."
            />

            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                <div className="space-y-3 p-6 border border-stone-200 rounded-lg bg-white">
                    <h4 className="font-serif text-lg text-midnight-indigo">Writing Clearly</h4>
                    <p className="text-sm font-light text-deep-charcoal leading-relaxed">
                        Use simple sentences. Avoid jargon. Explain your process ("hand-painted" vs "printed") clearly. Remember, what's obvious to you may be new to a stranger.
                    </p>
                </div>

                <div className="space-y-3 p-6 border border-stone-200 rounded-lg bg-white">
                    <h4 className="font-serif text-lg text-midnight-indigo">Consistent Photos</h4>
                    <p className="text-sm font-light text-deep-charcoal leading-relaxed">
                        Use natural light. Keep backgrounds simple and consistent. Show the same angles for similar items. You don't need a pro camera—just consistency.
                    </p>
                </div>

                <div className="space-y-3 p-6 border border-stone-200 rounded-lg bg-white">
                    <h4 className="font-serif text-lg text-midnight-indigo">Respectful Replies</h4>
                    <p className="text-sm font-light text-deep-charcoal leading-relaxed">
                        Greet politely. Answer directly. Thank them for interest. Every message is a chance to build reputation, even if you don't make a sale.
                    </p>
                </div>

                <div className="space-y-3 p-6 border border-stone-200 rounded-lg bg-white">
                    <h4 className="font-serif text-lg text-midnight-indigo">Keeping Records</h4>
                    <p className="text-sm font-light text-deep-charcoal leading-relaxed">
                        Save order confirmations and shipping receipts. Document custom requests. This helps you resolve disputes and remember what works best.
                    </p>
                </div>
            </div>
        </section>
    );
}


// --- Main Container ---

export function SellingYourWork({ catalogEntries, className = '' }: SellingYourWorkProps) {
    return (
        <div className={`min-h-screen bg-white ${className}`}>
            {/* Intro Hero */}
            <div className="bg-canvas border-b border-stone-200">
                <div className="max-w-4xl mx-auto px-8 py-20 text-center space-y-6">
                    <h1 className="text-5xl md:text-6xl font-serif font-normal text-midnight-indigo tracking-tight">
                        Selling Your Work
                    </h1>
                    <p className="text-xl text-deep-charcoal font-light leading-relaxed">
                        A guide to understanding how the world connects with your craft.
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
                    <h2 className="text-2xl font-serif text-midnight-indigo">Your craft has dignity.</h2>
                    <p className="text-lg text-muted-foreground font-light leading-relaxed">
                        This space is here to help you navigate the marketplace with confidence. Take your time, learn at your own pace, and remember that your skill is the foundation of it all.
                    </p>
                </div>
            </div>
        </div>
    );
}
