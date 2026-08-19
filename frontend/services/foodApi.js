const EC2_URL =  'http://192.168.0.152:5001'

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

    logMeal: async (mealName, items) => {
        const res = await fetch(`${EC2_URL}/analyse`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ meal_name: mealName, items })
        })
        return res.json()
    },

    getMealHistory: async () => {
        const res = await fetch(`${EC2_URL}/history`)
        return res.json()
    }
}