import { API_BASE } from '@/lib/config'

export interface AiChatMessage {
    role: "user" | "model";
    content: string;
}

export interface AiChatResponse {
    explanation: string;
    interpretation?: string | null;
    actions?: string[];
}

/** Send the conversation (and page context) to the ColaAssist AI endpoint. */
export async function sendAiChat(messages: AiChatMessage[], context: unknown): Promise<AiChatResponse> {
    const response = await fetch(`${API_BASE}/api/ai/chat/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages, context }),
    });
    if (!response.ok) throw new Error("API Error");
    return response.json();
}
