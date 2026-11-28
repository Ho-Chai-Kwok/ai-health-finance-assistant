import { authHeader } from './supabase'

// Set at build time (Vercel env / frontend/.env): the backend's /nutrition
// routes. Defaults to a backend running locally (uvicorn server:app --port 7860).
const API = (process.env.EXPO_PUBLIC_API_URL || 'http://localhost:7860').replace(/\/$/, '')
const EC2_URL = `${API}/nutrition`

export const foodApi = {
    health: async () => {
        const res = await fetch(`${EC2_URL}/health`)
        return res.json()
    },

    lookupFood: async (name) => {
        const res = await fetch(`${EC2_URL}/food/${name}`)
        return res.json()
    },

    // services/foodApi.js
analyseImage: async (imageFile) => {
    const formData = new FormData()
    formData.append('image', imageFile)

    const controller = new AbortController()
    const timeout    = setTimeout(() => controller.abort(), 120000) // 2 min timeout

    try {
        const res = await fetch(`${EC2_URL}/predict/image`, {
            method: 'POST',
            body:   formData,
            signal: controller.signal
        })
        clearTimeout(timeout)
        return res.json()
    } catch (e) {
        clearTimeout(timeout)
        if (e.name === 'AbortError') {
            throw new Error('Request timed out — the model is loading, please try again')
        }
        throw e
    }
},

    // Meal logs belong to the signed-in user; signed out, these return
    // { error, auth_required } / an empty list.
    logMeal: async (mealName, items) => {
        const res = await fetch(`${EC2_URL}/analyse`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', ...(await authHeader()) },
            body: JSON.stringify({ meal_name: mealName, items })
        })
        return res.json()
    },

    deleteMeal: async (id) => {
        const res = await fetch(`${EC2_URL}/history/${encodeURIComponent(id)}`, {
            method: 'DELETE', headers: await authHeader()
        })
        return res.json()
    },

    getMealHistory: async () => {
        const res = await fetch(`${EC2_URL}/history`, { headers: await authHeader() })
        const data = await res.json()
        return Array.isArray(data) ? data : []
    }
}