---
title: AI Health Finance Assistant API
emoji: 🍎
colorFrom: green
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
short_description: Backend for the AI Health Finance Assistant
---

# AI Health Finance Assistant backend

Both APIs of [AI Health Finance Assistant](https://github.com/Ho-Chai-Kwok/ai-health-finance-assistant)
in one container:

- `/nutrition`: food search, photo recognition (Food-101 ViT), nutrition
  category ([fine-tuned DistilBERT](https://huggingface.co/JacksonKwok/food-nutrition-distilbert)),
  meal logging
- `/`: LangGraph trading agent and RAG nutrition chat (OpenAI)

Front end: https://food-ai-beta.vercel.app. Live backend: Google Cloud Run
(see the main README's Deployment section). The front matter above lets the
same folder run as a Hugging Face Docker Space. Health checks: `/health`,
`/nutrition/health`.
