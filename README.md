# AI Real Estate Assistant USA

A bilingual AI-powered real estate demo application built with Python and Streamlit.

The application helps users explore a sample catalogue of residential properties in the United States, search using natural language, apply filters, compare properties, and interact with Emily, a real estate assistant.

## Features

### Property Search
- Natural language property search in English and Russian.
- Search by location, property type, budget, and number of bedrooms.
- Additional filters for state, city, property type, price range, and bedrooms.
- Property cards with prices, area, bedrooms, and bathrooms.
- Favorites list.

### Emily AI Assistant

Emily supports two response modes:

**Demo Mode**
- Uses local Python search and response logic.
- Does not require an OpenAI API key.
- Supports property search, recommendations, and comparisons.

**AI Mode**
- Uses the OpenAI API through the Responses API.
- Configured model: `gpt-6-luna`.
- Receives the property catalogue as context.
- Supports conversation history and responses in English or Russian.
- Uses catalogue information to answer questions and explain recommendations.

The application can be used in Demo Mode without configuring an API key. AI Mode requires an OpenAI API key.

### Bilingual Interface
- English
- Russian

## Demo Catalogue

The application includes 9 illustrative residential property records across three US cities:

| City | State | Properties |
|---|---|---:|
| Miami | Florida | 3 |
| Austin | Texas | 3 |
| San Francisco | California | 3 |

The catalogue contains sample property information, including prices, property types, locations, bedrooms, bathrooms, and floor areas.

**Important:** This is a demonstration dataset. Properties, prices, and photos are illustrative and are not live real estate listings.

## Technology Stack

- Python
- Streamlit
- OpenAI Python SDK
- OpenAI Responses API
- JSON property catalogue

## Project Structure


```text
ai-real-estate-assistant/
├── app.py
├── assistant.py
├── ai_client.py
├── requirements.txt
├── data/
│   └── properties.json
├── assets/
│   └── emily.png
└── .streamlit/
    └── config.toml
```


## Installation

### 1. Clone the repository

Clone the project:

    git clone -b demo-final https://github.com/Ivan-Pankov/ai-real-estate-assistant.git
    cd ai-real-estate-assistant

### 2. Create a virtual environment

    python3 -m venv .venv
    source .venv/bin/activate

### 3. Install dependencies

    pip install -r requirements.txt

### 4. Run the application

    streamlit run app.py

Open the application at http://localhost:8501.


## OpenAI API Configuration

Demo Mode works without an API key.

To enable AI Mode, create the file `.streamlit/secrets.toml` and add:

    OPENAI_API_KEY = "your-api-key"

Restart the Streamlit application and select **AI Mode** in Emily's chat.

Keep your API key private. Do not commit `.streamlit/secrets.toml` or `.env` to GitHub.

OpenAI API usage may incur separate charges according to your account and API pricing.

## Application Notes

- Demo Mode uses local Python logic.
- AI Mode sends the sample property catalogue and conversation context to the configured OpenAI model.
- The application does not connect to live property listing services.
- AI-generated recommendations are based on information in the sample catalogue.

## Author

**Ivan Pankov**

GitHub: https://github.com/Ivan-Pankov

Project repository: https://github.com/Ivan-Pankov/ai-real-estate-assistant/tree/demo-final
