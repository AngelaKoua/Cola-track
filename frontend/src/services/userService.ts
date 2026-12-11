import { API_BASE } from '@/lib/config'
import { authHeaders } from '@/lib/auth'

export interface PlatformUser {
    id: number;
    username: string;
    role: string;
}

/** Search platform users by name (empty query = every user). Returns [] on error. */
export async function searchUsers(query: string): Promise<PlatformUser[]> {
    const res = await fetch(
        `${API_BASE}/api/users/list?search=${encodeURIComponent(query)}`,
        { headers: authHeaders() }
    );
    return res.ok ? res.json() : [];
}
