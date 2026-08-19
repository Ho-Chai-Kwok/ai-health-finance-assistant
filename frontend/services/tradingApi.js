const TRADING_URL = 'http://192.168.0.152:8000'

const safeFetch = async (url, options = {}) => {
    try {
        const res = await fetch(url, options)

        const text = await res.text()

        try {
            return JSON.parse(text)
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