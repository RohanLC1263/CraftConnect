"use client"

import { useEffect, useState } from "react"
import { useNavigate } from "react-router-dom"
import { useAuth } from "@/contexts/AuthContext"
import { apiFetch } from "@/lib/api"
import { PageContainer } from "@/components/page-container"
import { Button } from "@/components/ui/button"

interface Mission {
    mission_id: string
    title: string
    status: string
    created_at: string
}

export default function AdminPage() {
    const { user, isLoading } = useAuth()
    const navigate = useNavigate()
    const [missions, setMissions] = useState<Mission[]>([])

    useEffect(() => {
        if (!isLoading) {
            if (!user?.isAdmin) {
                navigate("/studio") // Redirect non-admins
            } else {
                fetchMissions()
            }
        }
    }, [user, isLoading])

    const fetchMissions = async () => {
        try {
            const res = await apiFetch("/api/missions") // Admin gets ALL
            if (res.ok) {
                const data = await res.json()
                setMissions(data)
            }
        } catch (e) {
            console.error(e)
        }
    }

    const deleteMission = async (id: string) => {
        if (!confirm("Are you sure?")) return
        try {
            await apiFetch(`/api/mission/${id}?force=true`, { method: "DELETE" })
            fetchMissions()
        } catch (e) {
            alert("Delete failed")
        }
    }

    if (isLoading || !user?.isAdmin) return <div className="p-10">Loading Admin...</div>

    return (
        <PageContainer>
            <div className="py-10">
                <div className="flex justify-between items-center mb-6">
                    <h1 className="text-3xl font-bold">Admin Console</h1>
                    <Button onClick={fetchMissions}>Refresh</Button>
                </div>

                <div className="bg-white rounded-lg shadow overflow-hidden">
                    <table className="min-w-full divide-y divide-gray-200">
                        <thead className="bg-gray-50">
                            <tr>
                                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Mission</th>
                                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Status</th>
                                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Created</th>
                                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Actions</th>
                            </tr>
                        </thead>
                        <tbody className="bg-white divide-y divide-gray-200">
                            {missions.map(m => (
                                <tr key={m.mission_id}>
                                    <td className="px-6 py-4 whitespace-nowrap font-medium">{m.title}</td>
                                    <td className="px-6 py-4 whitespace-nowrap">
                                        <span className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${m.status === 'completed' ? 'bg-green-100 text-green-800' :
                                                m.status === 'failed' ? 'bg-red-100 text-red-800' : 'bg-yellow-100 text-yellow-800'
                                            }`}>
                                            {m.status}
                                        </span>
                                    </td>
                                    <td className="px-6 py-4 whitespace-nowrap text-gray-500">{new Date(m.created_at).toLocaleDateString()}</td>
                                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                                        <button onClick={() => deleteMission(m.mission_id)} className="text-red-600 hover:text-red-900">Delete</button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </PageContainer>
    )
}
