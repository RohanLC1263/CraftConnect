"use client"

import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Camera, Sparkles, ShoppingBag, ChevronDown, Globe, FileText, Palette, BookOpen } from 'lucide-react';

// ============================================================================
// LANDING PAGE - Professional Dark Theme
// Uses project colors: Midnight Indigo, Terracotta, Canvas
// ============================================================================

export default function LandingPage() {
    return (
        <div className="min-h-screen bg-[#0F172A]">
            {/* Navigation */}
            <nav className="fixed top-0 left-0 right-0 z-50 bg-[#0F172A]/95 backdrop-blur-sm border-b border-white/5">
                <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
                    <Link to="/" className="font-serif text-2xl font-semibold text-white">
                        CraftConnect
                    </Link>
                    <div className="flex items-center gap-3">
                        <Link
                            to="/login"
                            className="px-5 py-2 text-sm text-white/80 hover:text-white transition-colors"
                        >
                            Login
                        </Link>
                        <Link
                            to="/signup"
                            className="px-5 py-2 bg-terracotta text-white rounded-md text-sm font-medium hover:bg-terracotta/90 transition-colors"
                        >
                            Sign Up
                        </Link>
                    </div>
                </div>
            </nav>

            {/* Hero Section */}
            <HeroSection />

            {/* How It Works */}
            <HowItWorksSection />

            {/* Features */}
            <FeaturesSection />

            {/* FAQ */}
            <FAQSection />

            {/* Footer */}
            <Footer />
        </div>
    );
}

// ============================================================================
// HERO SECTION - Professional & Minimal
// ============================================================================

function HeroSection() {
    return (
        <section className="pt-32 pb-24 px-6">
            <div className="max-w-4xl mx-auto text-center">
                {/* Headline */}
                <h1 className="text-4xl md:text-5xl lg:text-6xl font-serif text-white leading-tight mb-6">
                    Transform Your Craft Into
                    <span className="block text-terracotta">Global Sales</span>
                </h1>

                <p className="text-lg md:text-xl text-white/60 font-light mb-12 max-w-2xl mx-auto">
                    Upload a photo of your handcrafted work. Our AI creates professional marketplace listings with cultural stories that sell.
                </p>

                {/* CTA */}
                <div className="flex flex-col sm:flex-row gap-4 justify-center">
                    <Link
                        to="/signup"
                        className="px-8 py-4 bg-terracotta text-white rounded-lg text-lg font-medium hover:bg-terracotta/90 transition-all"
                    >
                        Get Started
                    </Link>
                    <Link
                        to="/selling-your-work"
                        className="px-8 py-4 bg-white/5 text-white border border-white/10 rounded-lg text-lg font-medium hover:bg-white/10 transition-all"
                    >
                        Learn More
                    </Link>
                </div>
            </div>
        </section>
    );
}

// ============================================================================
// HOW IT WORKS SECTION
// ============================================================================

function HowItWorksSection() {
    const steps = [
        {
            icon: Camera,
            number: "01",
            title: "Upload Photo",
            description: "Take a photo of your craft using your smartphone."
        },
        {
            icon: Sparkles,
            number: "02",
            title: "AI Analysis",
            description: "Our AI identifies the craft type and generates listing content."
        },
        {
            icon: ShoppingBag,
            number: "03",
            title: "Sell Globally",
            description: "Copy your Amazon-ready listing and reach worldwide buyers."
        }
    ];

    return (
        <section className="py-24 px-6 bg-[#0D1423]">
            <div className="max-w-5xl mx-auto">
                <div className="text-center mb-16">
                    <h2 className="text-3xl md:text-4xl font-serif text-white mb-4">
                        How It Works
                    </h2>
                    <p className="text-white/50 font-light">
                        Three simple steps to global sales
                    </p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
                    {steps.map((step, index) => (
                        <div key={step.number} className="relative">
                            {/* Connector */}
                            {index < steps.length - 1 && (
                                <div className="hidden md:block absolute top-8 left-[60%] w-full h-[1px] bg-gradient-to-r from-white/20 to-transparent" />
                            )}

                            <div className="p-6 bg-white/[0.02] border border-white/5 rounded-xl hover:border-terracotta/30 transition-colors">
                                {/* Number */}
                                <span className="text-xs font-mono text-terracotta mb-4 block">
                                    {step.number}
                                </span>

                                {/* Icon */}
                                <div className="w-12 h-12 rounded-lg bg-terracotta/10 flex items-center justify-center mb-4">
                                    <step.icon className="w-6 h-6 text-terracotta" />
                                </div>

                                {/* Content */}
                                <h3 className="text-lg font-medium text-white mb-2">
                                    {step.title}
                                </h3>
                                <p className="text-white/50 text-sm font-light">
                                    {step.description}
                                </p>
                            </div>
                        </div>
                    ))}
                </div>
            </div>
        </section>
    );
}

// ============================================================================
// FEATURES SECTION
// ============================================================================

function FeaturesSection() {
    const features = [
        {
            icon: Palette,
            title: "AI Craft Recognition",
            description: "Identifies Madhubani, Warli, Pichwai, Gond, and 50+ craft types automatically."
        },
        {
            icon: FileText,
            title: "Amazon-Ready Listings",
            description: "Professional titles, descriptions, and bullet points optimized for marketplaces."
        },
        {
            icon: BookOpen,
            title: "Heritage Stories",
            description: "AI-generated cultural narratives that connect buyers with your craft's significance."
        },
        {
            icon: Globe,
            title: "Multi-Language Support",
            description: "Work in English, Hindi, or Kannada. We handle the rest."
        }
    ];

    return (
        <section className="py-24 px-6 bg-[#0F172A]">
            <div className="max-w-5xl mx-auto">
                <div className="text-center mb-16">
                    <h2 className="text-3xl md:text-4xl font-serif text-white mb-4">
                        Built for Artisans
                    </h2>
                    <p className="text-white/50 font-light">
                        Everything you need to reach global markets
                    </p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {features.map((feature) => (
                        <div
                            key={feature.title}
                            className="p-6 bg-white/[0.02] border border-white/5 rounded-xl hover:border-terracotta/30 transition-colors group"
                        >
                            <div className="flex items-start gap-4">
                                <div className="w-10 h-10 rounded-lg bg-terracotta/10 flex items-center justify-center flex-shrink-0 group-hover:bg-terracotta/20 transition-colors">
                                    <feature.icon className="w-5 h-5 text-terracotta" />
                                </div>
                                <div>
                                    <h3 className="text-lg font-medium text-white mb-2">
                                        {feature.title}
                                    </h3>
                                    <p className="text-white/50 text-sm font-light leading-relaxed">
                                        {feature.description}
                                    </p>
                                </div>
                            </div>
                        </div>
                    ))}
                </div>
            </div>
        </section>
    );
}

// ============================================================================
// FAQ SECTION
// ============================================================================

function FAQSection() {
    const [openIndex, setOpenIndex] = useState<number | null>(null);

    const faqs = [
        {
            question: "What crafts do you support?",
            answer: "Madhubani, Warli, Pichwai, Gond, Kalighat, Kangra, Kerala Mural, and more. If it's handmade, we support it."
        },
        {
            question: "Can I edit the listing?",
            answer: "Yes! We generate the listing, but you can change anything before publishing. You're in full control."
        },
        {
            question: "How much does this cost?",
            answer: "Free to start. No credit card needed."
        }
    ];

    return (
        <section className="py-24 px-6 bg-[#0D1423]">
            <div className="max-w-2xl mx-auto">
                <div className="text-center mb-12">
                    <h2 className="text-3xl md:text-4xl font-serif text-white mb-4">
                        Questions & Answers
                    </h2>
                </div>

                <div className="space-y-3">
                    {faqs.map((faq, index) => (
                        <div
                            key={index}
                            className="border border-white/5 rounded-lg overflow-hidden"
                        >
                            <button
                                onClick={() => setOpenIndex(openIndex === index ? null : index)}
                                className="w-full px-6 py-4 flex items-center justify-between text-left bg-white/[0.02] hover:bg-white/[0.04] transition-colors"
                            >
                                <span className="font-medium text-white">
                                    {faq.question}
                                </span>
                                <ChevronDown
                                    className={`w-5 h-5 text-white/40 transition-transform ${openIndex === index ? 'rotate-180' : ''
                                        }`}
                                />
                            </button>
                            {openIndex === index && (
                                <div className="px-6 py-4 bg-white/[0.01] border-t border-white/5">
                                    <p className="text-white/60 text-sm leading-relaxed">
                                        {faq.answer}
                                    </p>
                                </div>
                            )}
                        </div>
                    ))}
                </div>
            </div>
        </section>
    );
}

// ============================================================================
// FOOTER
// ============================================================================

function Footer() {
    return (
        <footer className="py-12 px-6 bg-[#0F172A] border-t border-white/5">
            <div className="max-w-5xl mx-auto">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-8 mb-8">
                    {/* Brand */}
                    <div>
                        <h3 className="font-serif text-xl text-white mb-4">CraftConnect</h3>
                        <p className="text-white/40 text-sm font-light">
                            AI-powered marketplace listings for traditional artisans.
                        </p>
                    </div>

                    {/* Product */}
                    <div>
                        <h4 className="font-medium text-white/80 mb-4 text-sm uppercase tracking-wider">Product</h4>
                        <ul className="space-y-2 text-sm text-white/50">
                            <li><Link to="/studio" className="hover:text-terracotta transition-colors">Dashboard</Link></li>
                            <li><Link to="/collection" className="hover:text-terracotta transition-colors">Collection</Link></li>
                            <li><Link to="/selling-your-work" className="hover:text-terracotta transition-colors">Selling Guide</Link></li>
                        </ul>
                    </div>

                    {/* Support */}
                    <div>
                        <h4 className="font-medium text-white/80 mb-4 text-sm uppercase tracking-wider">Support</h4>
                        <ul className="space-y-2 text-sm text-white/50">
                            <li><a href="#" className="hover:text-terracotta transition-colors">Help Center</a></li>
                            <li><a href="#" className="hover:text-terracotta transition-colors">Contact</a></li>
                            <li><a href="#" className="hover:text-terracotta transition-colors">Privacy</a></li>
                        </ul>
                    </div>
                </div>

                <div className="pt-8 border-t border-white/5 text-center text-sm text-white/30">
                    <p>© 2025 CraftConnect. Built for Indian artisans.</p>
                </div>
            </div>
        </footer>
    );
}
