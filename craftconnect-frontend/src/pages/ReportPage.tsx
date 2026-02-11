import { useEffect, useState } from "react"

import { useParams } from "react-router-dom"

import { PageContainer } from "@/components/page-container"

import { HeritageStoryReader } from "@/components/heritage-story-reader"



import { SocialPreviewGrid } from "@/components/social-preview-grid"

import { Card } from "@/components/card"

import { Button } from "@/components/button"



import { apiFetch, toAssetUrl } from "@/lib/api"



export default function ReportPage() {

    const { id } = useParams()

    const [data, setData] = useState<Record<string, any>>({})

    const [loading, setLoading] = useState(true)

    const [error, setError] = useState<string | null>(null)



    useEffect(() => {

        const fetchData = async () => {

            try {

                setError(null)

                // 1. Get the manifest of artifacts from the API

                const manifestRes = await apiFetch(`/api/mission/${id}/report`)

                if (!manifestRes.ok) throw new Error("Report not ready")

                const manifest = await manifestRes.json()



                const resolve = (url?: string | null) => (url ? toAssetUrl(url) : null)

                const fetchJsonIfPresent = async (url?: string | null) => {

                    const resolved = resolve(url)

                    if (!resolved) return null

                    const res = await apiFetch(resolved)

                    return res.ok ? res.json() : null

                }



                // 2. Fetch the actual content using the paths from the manifest

                // Note: Some artifacts are JSON, some are text (markdown), others are media URLs (audio/img)

                const [vision, story, auth, market, social] = await Promise.all([

                    fetchJsonIfPresent(manifest.vision),

                    fetchJsonIfPresent(manifest.story), // Changed to JSON

                    fetchJsonIfPresent(manifest.auth),

                    fetchJsonIfPresent(manifest.market),

                    fetchJsonIfPresent(manifest.social)

                ])



                setData({

                    vision,

                    story,

                    auth,

                    market,

                    social,

                    audioUrl: resolve(manifest.audio), // Pass URL directly to audio player

                    bundleUrl: resolve(manifest.bundle),  // Pass URL directly to download button

                    imageUrl: resolve(manifest.image) // Dynamic image URL from API

                })

            } catch (err) {

                console.error("Failed to load report data:", err)

                setError(err instanceof Error ? err.message : 'Failed to load report')

            } finally {

                setLoading(false)

            }

        }

        fetchData()

    }, [id])



    if (loading) {

        return (

            <PageContainer>

                <div className="flex items-center justify-center min-h-screen">

                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[#D2691E]"></div>

                </div>

            </PageContainer>

        )

    }



    if (error) {

        return (

            <PageContainer>

                <div className="min-h-[60vh] flex items-center justify-center">

                    <div className="max-w-md w-full bg-white border border-stone-200 rounded-xl p-6 text-center space-y-3">

                        <h1 className="text-xl font-serif text-midnight-indigo">Unable to load report</h1>

                        <p className="text-sm text-stone-500">{error}</p>

                    </div>

                </div>

            </PageContainer>

        )

    }



    return (

        <PageContainer>

            <div className="py-10 space-y-12 max-w-7xl mx-auto">

                {/* Header */}

                <div className="text-center space-y-2">

                    <div className="inline-block px-4 py-1 bg-amber-100 text-amber-800 text-sm font-medium rounded-full mb-2">

                        Legacy Analysis View

                    </div>

                    <h1 className="text-4xl font-bold text-[#8B4513]">Heritage Verification Report</h1>

                    <p className="text-gray-600">Mission ID: {id}</p>

                </div>



                {/* 1. Vision Analysis */}

                <section className="space-y-4">

                    <h2 className="text-2xl font-semibold text-[#D2691E] border-b pb-2 border-[#D2691E]/20">Visual Analysis</h2>

                    <div className="bg-white p-6 rounded-2xl shadow-sm border border-[#FFE4B5]">

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">

                            <div className="relative h-72 w-full rounded-xl overflow-hidden bg-gray-50">

                                <img

                                    src={data.imageUrl}

                                    className="object-contain w-full h-full"

                                    alt="Artifact"

                                    onError={(e) => (e.currentTarget.src = "/placeholder.svg")}

                                />

                            </div>

                            <div className="space-y-6">

                                <div>

                                    <h3 className="font-semibold mb-2 text-[#8B4513]">Craft Classification</h3>

                                    <p className="text-xl text-[#008B8B] font-bold">

                                        {data.vision?.predicted_class || "Unidentified"}

                                    </p>

                                    {data.vision?.confidence_score && (

                                        <p className="text-sm text-gray-500 mt-1">

                                            Confidence: {(data.vision.confidence_score * 100).toFixed(1)}%

                                        </p>

                                    )}

                                </div>

                                {data.vision?.decision_type && (

                                    <div>

                                        <h3 className="font-semibold mb-2 text-[#8B4513]">Classification Decision</h3>

                                        <p className="text-gray-700">

                                            {data.vision.decision_type.replace(/_/g, ' ')}

                                        </p>

                                    </div>

                                )}

                            </div>

                        </div>

                    </div>

                </section>



                {/* Authenticity Score - REMOVED: Not accurate for AI-generated content without RAG sources */}

                {/* {data.auth && (

                    <section className="space-y-4">

                        <h2 className="text-2xl font-semibold text-[#D2691E] border-b pb-2 border-[#D2691E]/20">Authenticity Verification</h2>

                        <div className="flex justify-center py-6">

                            <AuthenticityBadge

                                score={data.auth.authenticity_score ?? 0}

                                warnings={data.auth.validation_report?.warnings || []}

                            />

                        </div>

                    </section>

                )} */}



                {/* 3. Story */}

                <section className="space-y-4">

                    <h2 className="text-2xl font-semibold text-[#D2691E] border-b pb-2 border-[#D2691E]/20">The Story</h2>

                    {data.story ? (

                        <HeritageStoryReader

                            markdownText={data.story.story_text || data.story}

                            citations={data.story.citations || []}

                        />

                    ) : (

                        <div className="h-40 bg-gray-50 rounded-xl flex items-center justify-center text-gray-400">Story generation pending...</div>

                    )}

                </section>



                {/* 4. Audio Narration - Issue 24: Only render if valid audio */}

                {data.audioUrl && (

                    <section className="space-y-4">

                        <h2 className="text-2xl font-semibold text-[#D2691E] border-b pb-2 border-[#D2691E]/20">Audio Narration</h2>

                        <Card className="bg-[#FAF7F0] p-6 border-[#D2691E]/20 flex flex-col md:flex-row items-center justify-between gap-4">

                            <div className="flex items-center gap-4">

                                <div className="w-12 h-12 rounded-full bg-[#D2691E] flex items-center justify-center text-white">

                                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z" /></svg>

                                </div>

                                <div>

                                    <h3 className="font-semibold text-[#8B4513]">Listen to the Story</h3>

                                    <p className="text-sm text-gray-500">English Narration</p>

                                </div>

                            </div>

                            <audio controls src={data.audioUrl} className="w-full md:w-96" />

                        </Card>

                    </section>

                )}



                {/* 5. Market Analysis */}

                {data.market && (

                    <section className="space-y-4">

                        <h2 className="text-2xl font-semibold text-[#D2691E] border-b pb-2 border-[#D2691E]/20">Market Intelligence</h2>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">

                            <Card className="p-6 bg-gradient-to-br from-[#F0FFF4] to-white border-[#90EE90]">

                                <h3 className="text-sm uppercase tracking-wide text-gray-500 font-semibold mb-2">Estimated Value</h3>

                                <div className="text-4xl font-bold text-[#2E8B57]">

                                    {data.market.price_range?.currency || "INR"} {data.market.price_range?.min || "?"} - {data.market.price_range?.max || "?"}

                                </div>

                                <p className="text-sm text-green-700 mt-2">Based on similar items in {data.vision?.cultural_context?.likely_region || "region"}</p>

                            </Card>

                            <Card className="p-6">

                                <h3 className="text-sm uppercase tracking-wide text-gray-500 font-semibold mb-2">Market Insights</h3>

                                {data.market.target_audience ? (

                                    <>

                                        <h4 className="text-lg font-bold text-[#8B4513] mb-1">{data.market.target_audience?.persona_name}</h4>

                                        <p className="text-sm text-gray-600">{data.market.target_audience?.traits?.join(", ")}</p>

                                    </>

                                ) : (

                                    <ul className="list-disc pl-4 text-sm text-gray-600 space-y-1">

                                        {data.market.insights?.map((insight: string, i: number) => (

                                            <li key={i}>{insight}</li>

                                        )) || <p>No specific insights available.</p>}

                                    </ul>

                                )}

                            </Card>

                        </div>

                    </section>

                )}



                {/* 6. Social Previews - Issue 24: Defensive access */}

                {data.social?.platforms && (

                    <section className="space-y-4">

                        <h2 className="text-2xl font-semibold text-[#D2691E] border-b pb-2 border-[#D2691E]/20">Social Media Content</h2>

                        <SocialPreviewGrid

                            contentByPlatform={{

                                instagram: {

                                    mockCard: {

                                        image: data.imageUrl,

                                        title: data.social.platforms.instagram?.title || "Instagram Post",

                                        description: data.social.platforms.instagram?.description || ""

                                    },

                                    copyText: `${data.social.platforms.instagram?.description || ""}\n\n${(data.social.platforms.instagram?.tags || []).join(" ")}`

                                },

                                etsy: {

                                    mockCard: {

                                        image: data.imageUrl,

                                        title: data.social.platforms.etsy?.title || "Etsy Listing",

                                        description: (data.social.platforms.etsy?.description || "").substring(0, 100) + "..."

                                    },

                                    copyText: data.social.platforms.etsy?.description || ""

                                },

                                whatsapp: {

                                    mockCard: {

                                        image: data.imageUrl,

                                        title: data.social.platforms.whatsapp?.title || "WhatsApp Share",

                                        description: data.social.platforms.whatsapp?.description || ""

                                    },

                                    copyText: data.social.platforms.whatsapp?.description || ""

                                }

                            }}

                        />

                    </section>

                )}



                {/* Download Action */}

                <div className="fixed bottom-8 right-8">

                    <a href={data.bundleUrl} download>

                        <Button className="shadow-2xl bg-[#D2691E] hover:bg-[#A0522D] text-white px-8 py-6 rounded-full text-lg animate-bounce">

                            Download Full Bundle

                        </Button>

                    </a>

                </div>

            </div>

        </PageContainer>

    )

}

