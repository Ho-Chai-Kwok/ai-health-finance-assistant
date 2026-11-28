// Same backend as foodApi.js; the trading + chat routes sit at its root.
const TRADING_URL = (process.env.EXPO_PUBLIC_API_URL || 'http://localhost:7860').replace(/\/$/, '')

const safeFetch = async (url, options = {}) => {
    try {
        const res = await fetch(url, options)

        const text = await res.text()

        try {
            const data = JSON.parse(text)
            // FastAPI errors (rate limit, AI offline) arrive as {detail}.
            if (!res.ok) return { error: true, message: data.detail || `Request failed (${res.status})` }
            return data
        } catch {
            return {
                error: true,
                message: "Invalid JSON response",
                raw: text
            }
        }

    } catch (err) {
        return {
            error: true,
            message: err.message
        }
    }
}

export const tradingApi = {

    analyseStock: async (ticker) => {
        return safeFetch(`${TRADING_URL}/trading/analyse`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ticker })
        })
    },

    getWatchlist: async () => {
        return safeFetch(`${TRADING_URL}/trading/watchlist`)
    },

    askFoodQuestion: async (question) => {
        return safeFetch(`${TRADING_URL}/food/ask`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question })
        })
    }
}