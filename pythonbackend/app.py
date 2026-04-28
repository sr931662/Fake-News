from flask import Flask, request, jsonify
from flask_cors import CORS
import os
from groq import Groq
from dotenv import load_dotenv
from ddgs import DDGS  # free web search, no API key
import json

load_dotenv()

app = Flask(__name__)
CORS(app)

# Setup Groq client
try:
    groq_api_key = os.environ['GROQ_API_KEY']
    client = Groq(api_key=groq_api_key)
    print("Groq client initialized successfully.")
except KeyError:
    client = None
    print("WARNING: GROQ_API_KEY environment variable not set. LLM prediction will be disabled.")

def search_web(query: str, max_results: int = 5) -> str:
    """
    Search the web for the given query and return a concatenated string
    of titles and snippets from the top results.
    """
    try:
        with DDGS() as ddgs:
            results = ddgs.text(query, max_results=max_results)
            snippets = []
            for r in results:
                title = r.get('title', '')
                body = r.get('body', '')
                snippets.append(f"- {title}\n  {body}")
            return "\n".join(snippets) if snippets else "No search results found."
    except Exception as e:
        print(f"Web search error: {e}")
        return "Search currently unavailable."

@app.route('/predict', methods=['POST'])
def predict():
    try:
        data = request.get_json()
        if not data or 'news' not in data:
            return jsonify({'error': 'No news text provided.'}), 400

        news = data['news']

        if not client:
            return jsonify({'error': 'Groq API key not configured on the server.'}), 503

        # Step 1: Search the web using a shorter summary for better DuckDuckGo results
        search_query = " ".join(news.split()[:15]) + " fact check"
        web_results = search_web(search_query)
        
        # Debugging: Print the search results to the console so you can see what DDG returns
        print(f"--- WEB SEARCH QUERY ---\n{search_query}")
        print(f"--- WEB SEARCH RESULTS ---\n{web_results}\n------------------------")

        # Step 2: Build a prompt that allows the model to use both its knowledge and search results
        system_prompt = (
            """You are a strict fact-checking system.

Rules:
1. Analyze the claim using BOTH your extensive internal knowledge AND the live search results.
2. If the search results are empty, irrelevant, or say "Search currently unavailable", rely ENTIRELY on your internal knowledge and logic.
3. Be highly critical. Just because a claim appears in the search results does NOT make it true. If search results explicitly debunk the claim or state it is fake, you MUST label it as Fake News.
4. If the claim contains absurd elements, future-dated events, or lacks verification from official sources, label it as Fake News.
5. If multiple independent reliable sources explicitly confirm the exact claim, label it as True News.

You MUST respond ONLY in valid JSON format with the following exact keys:
{
  "reason": "Step-by-step logical analysis of the claims and search results",
  "confidence": "High, Medium, or Low",
  "verdict": "Fake News or True News"
}"""
        )

        user_message = (
            f"News to check:\n{news}\n\n"
            f"Live search results:\n{web_results}\n\n"
            "Based on the above, determine if the news is Fake or True."
        )

        # Step 3: Call Groq with the enriched prompt
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.2,
            response_format={"type": "json_object"},
        )
        llm_prediction = chat_completion.choices[0].message.content.strip()

        # Parse JSON to separate the verdict from the reasoning
        try:
            parsed_response = json.loads(llm_prediction)
            verdict = parsed_response.get("verdict", "Fake News")
            reason = parsed_response.get("reason", "")
        except json.JSONDecodeError:
            verdict = "Fake News"
            reason = llm_prediction

        return jsonify({
            "LLM Prediction": verdict,
            "Reason": reason,
            "prediction": verdict,  
            "reason": reason
        })

    except Exception as e:
        print(f"Error during prediction: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/')
def hello_world():
    return 'Hello, World! The LLM-based Fake News Detector is running.'

if __name__ == '__main__':
    app.run(debug=False, port=5000)