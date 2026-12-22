import { API_LOGIN_PATH, API_SESSION_PATH } from '../urls'

export async function getSession(): Promise<Response> {
    const response = await fetch(API_SESSION_PATH, { method: 'GET' })

    if (!response.ok) {
        throw new Error(`HTTP error: ${response.status}`)
    }

    return response.json()
}

export async function attemptSignIn(password: string): Promise<Response> {
    const response = await fetch(API_LOGIN_PATH, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ password }),
    })

    if (!response.ok) {
        if (response.status === 401) {
            throw new Error(`Incorrect password, please try again`)
        }
        throw new Error(`HTTP error: ${response.status}`)
    }

    return response.json()
}
