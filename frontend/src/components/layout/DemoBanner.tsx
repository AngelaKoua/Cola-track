"use client"

import { Eye } from "lucide-react"
import { useAuth } from "@/context/AuthContext"

/** Shown during a demo session: explains that modifications are disabled. */
export function DemoBanner() {
    const { user, logout } = useAuth()
    if (!user?.isDemo) return null

    return (
        <div className="flex items-center justify-center gap-2 bg-amber-50 border-b border-amber-200 px-4 py-2 text-sm text-amber-800">
            <Eye className="h-4 w-4 shrink-0" />
            <span>
                Mode démo : vous pouvez tout consulter, mais les modifications sont désactivées.
            </span>
            <button onClick={logout} className="ml-2 font-medium underline underline-offset-4 hover:text-amber-900">
                Quitter la démo
            </button>
        </div>
    )
}
