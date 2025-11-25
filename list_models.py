import os
import google.generativeai as genai

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

print("🔍 Listing available Gemini models...\n")

models = genai.list_models()

for m in models:
    print(m.name)
