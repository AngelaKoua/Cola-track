"use client"

import React, { createContext, useContext, useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import { SESSION_KEYS } from "@/lib/auth"

interface User {
    username: string
    role: "technician" | "manager"
    userId: number
    /** Read-only demo session: the backend rejects every modification. */
    isDemo: boolean
}

interface AuthContextType {
    user: User | null
    login: (username: string, role: string, token: string, userId: number, isDemo?: boolean) => void
    logout: () => void
    isLoading: boolean
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
    const [user, setUser] = useState<User | null>(null)
    const [isLoading, setIsLoading] = useState(true)
    const router = useRouter()

    useEffect(() => {
        // Initialize from local storage
        const token = localStorage.getItem("token")
        const role = localStorage.getItem("role") as "technician" | "manager"
        const username = localStorage.getItem("username")
        const storedUserId = localStorage.getItem("user_id")
        const isDemo = localStorage.getItem("demo") === "1"

        if (token && role && username && storedUserId) {
            setUser({ username, role, userId: parseInt(storedUserId), isDemo })
        }
        setIsLoading(false)
    }, [])

    const login = (username: string, role: string, token: string, userId: number, isDemo = false) => {
        localStorage.setItem("token", token)
        localStorage.setItem("role", role)
        localStorage.setItem("username", username)
        localStorage.setItem("user_id", String(userId))
        if (isDemo) localStorage.setItem("demo", "1")
        else localStorage.removeItem("demo")
        setUser({ username, role: role as "technician" | "manager", userId, isDemo })
        router.push("/dashboard")
    }

    const logout = () => {
        SESSION_KEYS.forEach((key) => localStorage.removeItem(key))
        setUser(null)
        router.push("/")
    }

    return (
        <AuthContext.Provider value={{ user, login, logout, isLoading }}>
            {children}
        </AuthContext.Provider>
    )
}

export function useAuth() {
    const context = useContext(AuthContext)
    if (context === undefined) {
        throw new Error("useAuth must be used within an AuthProvider")
    }
    return context
}
