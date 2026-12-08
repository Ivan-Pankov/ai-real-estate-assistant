import hmac
import json
import re
from pathlib import Path

import streamlit as st

from assistant import search_properties, describe_criteria, extract_budget
from ai_client import get_ai_response


st.set_page_config(
    page_title="AI Real Estate Assistant | USA",
    page_icon="🏡",
    layout="wide"
)


# LANGUAGE SELECTOR
if "language" not in st.session_state:
    st.session_state.language = "ru"

lang_col1, lang_col2, _ = st.columns([1, 1, 8])

with lang_col1:
    if st.button(
        "RU",
        key="language_ru",
        type="primary" if st.session_state.language == "ru" else "secondary"
    ):
        st.session_state.language = "ru"
        st.rerun()

with lang_col2:
    if st.button(
        "EN",
        key="language_en",
        type="primary" if st.session_state.language == "en" else "secondary"
    ):
        st.session_state.language = "en"
        st.rerun()

LANG = st.session_state.language

if st.session_state.get("previous_language") != LANG:
    st.session_state.pop("emily_messages", None)
    st.session_state.pop("emily_last_results", None)
    st.session_state.pop("emily_pending_query", None)

    if st.session_state.get("previous_language") is not None:
        st.session_state["filter_state"] = "Все штаты"
        st.session_state["filter_city"] = "Все города"
        st.session_state["filter_type"] = "Любой тип"
        st.session_state["filter_bedrooms"] = "Любое количество"

    st.session_state.previous_language = LANG



DATA_PATH = Path(__file__).parent / "data" / "properties.json"


PROPERTY_IMAGES = {
    "MIA-001": "https://images.unsplash.com/photo-1600585154340-be6161a56a0c?w=1000",
    "MIA-002": "https://images.unsplash.com/photo-1600607687939-ce8a6c25118c?w=1000",
    "MIA-003": "https://images.unsplash.com/photo-1600047509807-ba8f99d2cdde?w=1000",
    "AUS-001": "https://images.unsplash.com/photo-1600566753086-00f18fb6b3ea?w=1000",
    "AUS-002": "https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?w=1000",
    "AUS-003": "https://images.unsplash.com/photo-1600607687920-4e2a09cf159d?w=1000",
    "SFO-001": "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?w=1000",
    "SFO-002": "https://images.unsplash.com/photo-1600607687644-c7171b42498f?w=1000",
    "SFO-003": "https://images.unsplash.com/photo-1600566753190-17f0baa2a6c3?w=1000",
}


@st.cache_data
def load_properties():
    with DATA_PATH.open(encoding="utf-8") as file:
        return json.load(file)


try:
    properties = load_properties()
except Exception as error:
    st.error(f"Ошибка загрузки каталога: {error}")
    st.stop()


if "favorites" not in st.session_state:
    st.session_state.favorites = set()


# CSS
st.markdown("""
<style>
.stApp {
    background-color: #f5f7fa;
}
.block-container {
    padding-top: 4rem;
    max-width: 1400px;
}
.property-title {
    font-size: 1.25rem;
    font-weight: 700;
    margin-bottom: 0.3rem;
}
.property-price {
    font-size: 1.65rem;
    font-weight: 800;
    color: #176b50;
}
.property-location {
    color: #667085;
    font-size: 0.95rem;
}

/* Emily comparison button */
div[data-testid="stButton"]:has(button[kind="primary"]) button {
    background: linear-gradient(135deg, #087a50, #10a66f);
    color: #ffffff !important;
    border: none;
    border-radius: 12px;
    min-height: 54px;
    font-size: 17px;
    font-weight: 700;
    box-shadow: 0 4px 12px rgba(8, 122, 80, 0.22);
}

div[data-testid="stButton"]:has(button[kind="primary"]) button:hover {
    background: linear-gradient(135deg, #06633f, #087a50);
    color: #ffffff !important;
    border: none;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: white;
    border-radius: 14px;
}

/* Unified typography */
html, body, .stApp {
    font-family: Arial, sans-serif !important;
    font-size: 16px !important;
}

.stApp p,
.stApp li,
.stApp label,
.stApp [data-testid="stMarkdownContainer"],
.stApp [data-testid="stWidgetLabel"],
.stApp [data-testid="stTable"] th,
.stApp [data-testid="stTable"] td,
.stApp input,
.stApp select,
.stApp textarea {
    font-family: Arial, sans-serif !important;
    font-size: 16px !important;
    line-height: 1.45 !important;
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] input {
    font-size: 16px !important;
}

[data-testid="stTable"] th,
[data-testid="stTable"] td {
    font-size: 16px !important;
    padding: 8px 10px !important;
}

.stButton button {
    font-family: Arial, sans-serif !important;
    font-size: 16px !important;
    font-weight: 600 !important;
    min-height: 44px;
}

[data-testid="stCaptionContainer"] {
    font-size: 15px !important;
}

.stApp h1 { font-size: 28px !important; }
.stApp h2 { font-size: 24px !important; }
.stApp h3 { font-size: 21px !important; }



</style>
""", unsafe_allow_html=True)



def compare_properties(first, second, family_question=False, language="ru"):
    """Compare two properties using only available catalogue data."""

    en = language == "en"
    price_difference = abs(first["price"] - second["price"])
    area_difference = abs(first["area_m2"] - second["area_m2"])

    if en:
        lines = [
            f"### Comparison: {first['id']} and {second['id']}",
            "",
            f"**1. {first['id']} · {first['district']}**",
            f"- Price: ${first['price']:,}",
            f"- Area: {first['area_m2']} m²",
            f"- Bedrooms: {first['bedrooms']}",
            f"- Bathrooms: {first['bathrooms']}",
            f"- Description: {first['description']}",
            "",
            f"**2. {second['id']} · {second['district']}**",
            f"- Price: ${second['price']:,}",
            f"- Area: {second['area_m2']} m²",
            f"- Bedrooms: {second['bedrooms']}",
            f"- Bathrooms: {second['bathrooms']}",
            f"- Description: {second['description']}",
            "",
            "### Key differences",
        ]
    else:
        lines = [
            f"### Сравнение {first['id']} и {second['id']}",
            "",
            f"**1. {first['id']} · {first['district']}**",
            f"- Цена: ${first['price']:,}",
            f"- Площадь: {first['area_m2']} м²",
            f"- Спальни: {first['bedrooms']}",
            f"- Ванные: {first['bathrooms']}",
            f"- Описание: {first['description']}",
            "",
            f"**2. {second['id']} · {second['district']}**",
            f"- Цена: ${second['price']:,}",
            f"- Площадь: {second['area_m2']} м²",
            f"- Спальни: {second['bedrooms']}",
            f"- Ванные: {second['bathrooms']}",
            f"- Описание: {second['description']}",
            "",
            "### Что отличается",
        ]

    cheaper = first if first["price"] <= second["price"] else second
    larger = first if first["area_m2"] >= second["area_m2"] else second

    if en:
        lines.append(
            f"- **Price:** {cheaper['id']} is cheaper by ${price_difference:,}."
        )
        lines.append(
            f"- **Area:** {larger['id']} is larger by {area_difference} m²."
        )
        if first["bedrooms"] == second["bedrooms"]:
            lines.append(
                f"- **Bedrooms:** both properties have {first['bedrooms']}."
            )
        else:
            more_bedrooms = first if first["bedrooms"] > second["bedrooms"] else second
            fewer_bedrooms = second if more_bedrooms is first else first
            lines.append(
                f"- **Bedrooms:** {more_bedrooms['id']} has "
                f"{more_bedrooms['bedrooms']} vs {fewer_bedrooms['bedrooms']}."
            )
        if first["bathrooms"] == second["bathrooms"]:
            lines.append(
                f"- **Bathrooms:** both properties have {first['bathrooms']}."
            )
    else:
        lines.append(
            f"- **Цена:** {cheaper['id']} дешевле на ${price_difference:,}."
        )
        lines.append(
            f"- **Площадь:** {larger['id']} больше на {area_difference} м²."
        )
        if first["bedrooms"] == second["bedrooms"]:
            lines.append(
                f"- **Спальни:** у обоих вариантов одинаково, {first['bedrooms']}."
            )
        else:
            more_bedrooms = first if first["bedrooms"] > second["bedrooms"] else second
            fewer_bedrooms = second if more_bedrooms is first else first
            lines.append(
                f"- **Спальни:** у {more_bedrooms['id']} "
                f"{more_bedrooms['bedrooms']}, у {fewer_bedrooms['id']} "
                f"{fewer_bedrooms['bedrooms']}."
            )
        if first["bathrooms"] == second["bathrooms"]:
            lines.append(
                f"- **Ванные:** у обоих вариантов одинаково, {first['bathrooms']}."
            )

    if family_question:
        if en:
            lines.extend([
                "",
                "### Recommendation for a family with children",
                "",
                f"I would tentatively recommend **{larger['id']}** because "
                f"it has more living space ({larger['area_m2']} m²) "
                f"and {larger['bedrooms']} bedrooms, compared with "
                f"{second['bedrooms'] if larger is first else first['bedrooms']} "
                f"in {second['id'] if larger is first else first['id']}.",
                "",
                f"However, **{cheaper['id']}** costs ${price_difference:,} less. "
                "That could leave more room in your budget for furnishing the home.",
                "",
                "The available catalogue does not provide enough information "
                "to compare schools, neighborhood safety, or local amenities. "
                "These should be checked before making a final decision."
            ])
        else:
            lines.extend([
                "",
                "### Рекомендация для семьи с детьми",
                "",
                f"Я бы предварительно выделила **{larger['id']}**: "
                f"у него больше площадь ({larger['area_m2']} м²) "
                f"и {larger['bedrooms']} спальни, по сравнению с "
                f"{second['bedrooms'] if larger is first else first['bedrooms']} "
                f"в объекте {second['id'] if larger is first else first['id']}.",
                "",
                f"Но **{cheaper['id']}** дешевле на ${price_difference:,}. "
                "Это может быть важным преимуществом, если вы хотите "
                "сохранить часть бюджета на обустройство дома.",
                "",
                "По имеющимся данным нельзя достоверно сравнить школы, "
                "безопасность районов и инфраструктуру. Для окончательного "
                "выбора эти сведения нужно проверить отдельно."
            ])

    return "\n".join(lines)


def get_emily_response(message, properties, language="ru"):
    """Generate a local demo response in the selected language."""
    en = language == "en"
    query = message.strip()

    property_ids = re.findall(r"\b[A-Z]{3}-\d{3}\b", query.upper())
    lower_query = query.lower()

    family_question = any(
        word in lower_query
        for word in (
            "family", "children", "kids", "семь",
            "дет", "ребён", "ребен"
        )
    )

    comparison_question = any(
        word in lower_query
        for word in (
            "compare", "comparison", "сравни",
            "сравнение", "разница", "which",
            "recommend", "посовет", "лучше"
        )
    )

    if comparison_question:
        if len(property_ids) >= 2:
            selected = [
                p for p in properties
                if p["id"] in property_ids[:2]
            ]
        else:
            selected = st.session_state.get(
                "emily_last_results", []
            )[:2]

            if len(selected) < 2:
                search_results, _ = search_properties(properties, query)
                selected = search_results[:2]

        if len(selected) == 2:
            min_budget, max_budget = extract_budget(query)

            if max_budget is not None:
                affordable = [
                    p for p in selected
                    if p["price"] <= max_budget
                ]

                if not affordable:
                    if en:
                        return (
                            f"Neither of the two properties fits your budget "
                            f"of ${max_budget:,}. I can search for other options."
                        )
                    return (
                        f"При бюджете до ${max_budget:,} ни один из двух "
                        "рассматриваемых домов не подходит. "
                        "Могу поискать другие варианты."
                    )

                if len(affordable) == 1:
                    best = affordable[0]
                    if en:
                        return (
                            f"### My recommendation: {best['id']}\n\n"
                            f"**{best['district']}**\n\n"
                            f"- Price: ${best['price']:,}\n"
                            f"- Area: {best['area_m2']} m²\n"
                            f"- Bedrooms: {best['bedrooms']}\n"
                            f"- Bathrooms: {best['bathrooms']}\n\n"
                            f"This property fits your budget of ${max_budget:,}. "
                            "The other option exceeds your budget.\n\n"
                            "This recommendation is based on the demonstration catalogue."
                        )
                    return (
                        f"### Моя рекомендация: {best['id']}\n\n"
                        f"**{best['district']}**\n\n"
                        f"- Цена: ${best['price']:,}\n"
                        f"- Площадь: {best['area_m2']} м²\n"
                        f"- Спальни: {best['bedrooms']}\n"
                        f"- Ванные: {best['bathrooms']}\n\n"
                        f"Этот дом укладывается в ваш бюджет ${max_budget:,}. "
                        "Второй вариант дороже установленного лимита.\n\n"
                        "Рекомендация основана на данных демонстрационного каталога."
                    )

                selected = affordable

            return compare_properties(
                selected[0],
                selected[1],
                family_question,
                language
            )

    pending_query = st.session_state.get("emily_pending_query")
    if pending_query and query:
        query = f"{pending_query} {query}"
        st.session_state.pop("emily_pending_query", None)

    if not query:
        return "Please tell me what you are looking for." if en else "Напишите, пожалуйста, что именно вы ищете."

    greeting_words = (
        "hello", "hi", "привет", "здравствуй", "добрый день"
    )
    if any(re.search(rf"\b{re.escape(word)}\b", query.lower()) for word in greeting_words):
        if en:
            return (
                "Hello! I'm Emily. I can help you find a house or apartment "
                "in Miami, Austin, or San Francisco. "
                "For example: 'A house in Miami under $500,000.'"
            )
        return (
            "Здравствуйте! Я Emily. Могу помочь найти дом или квартиру "
            "в Майами, Остине или Сан-Франциско. "
            "Например, напишите: «Дом в Майами до 500 тысяч долларов»."
        )

    results, criteria = search_properties(properties, query)
    if results:
        st.session_state.emily_last_results = results[:5]

    if en:
        recognized = []
        cities = {
            "miami": "Miami",
            "austin": "Austin",
            "san francisco": "San Francisco",
        }
        if criteria["city"]:
            recognized.append(f"City: {cities.get(criteria['city'], criteria['city'].title())}")
        if criteria["state"]:
            recognized.append(f"State: {criteria['state']}")
        if criteria["property_type"]:
            kind = str(criteria["property_type"]).lower()
            recognized.append(
                "Property type: " + (
                    "house" if kind in ("house", "дом") else
                    "apartment" if kind in ("apartment", "квартира") else kind
                )
            )
        if criteria["min_price"] is not None:
            recognized.append(f"Minimum price: ${criteria['min_price']:,}")
        if criteria["max_price"] is not None:
            recognized.append(f"Maximum price: ${criteria['max_price']:,}")
        if criteria["bedrooms"] is not None:
            recognized.append(f"Bedrooms: {criteria['bedrooms']}")
    else:
        recognized = describe_criteria(criteria)

    if criteria["property_type"] and not criteria["city"] and not criteria["state"]:
        st.session_state.emily_pending_query = query
        if en:
            return "Which city are you looking in: Miami, Austin, or San Francisco?"
        return "С удовольствием помогу! В каком городе вы ищете недвижимость: Майами, Остин или Сан-Франциско?"

    if (
        criteria["property_type"]
        and (criteria["city"] or criteria["state"])
        and criteria["min_price"] is None
        and criteria["max_price"] is None
    ):
        st.session_state.emily_pending_query = query
        if en:
            return "What is your planned budget? For example, up to $400,000."
        return (
            "Поняла, какой объект и город вы рассматриваете. "
            "Какой бюджет покупки вы планируете? Например, до 400 тысяч долларов."
        )

    if recognized:
        if not results:
            if en:
                return (
                    "I understood your request: " + "; ".join(recognized) +
                    ". However, the demo catalogue has no properties matching "
                    "these criteria. Try changing the budget, city, or number of bedrooms."
                )
            return (
                "Я поняла ваш запрос: " + "; ".join(recognized) +
                ". Но в демонстрационном каталоге нет объектов с такими параметрами. "
                "Попробуйте изменить бюджет, город или количество спален."
            )

        return {
            "kind": "property_results",
            "content": (
                "I found matching properties in the demo catalogue:"
                if en else
                "Я нашла подходящие варианты в демонстрационном каталоге:"
            ),
            "properties": results[:5],
            "total": len(results)
        }

    if any(word in lower_query for word in (
        "compare", "comparison", "сравнить", "сравнение", "разница"
    )):
        if en:
            return (
                "Sure! Open the Property Comparison section below, "
                "select two properties, and click 'Ask Emily to compare'."
            )
        return (
            "Конечно! Откройте раздел «Сравнение недвижимости» ниже "
            "в приложении, выберите два объекта и нажмите "
            "«Попросить Emily сравнить»."
        )

    if any(word in lower_query for word in (
        "help", "what can you do", "помощь", "что умеешь", "возможности"
    )):
        if en:
            return (
                "I can search for houses and apartments in Miami, Austin, "
                "and San Francisco, apply budget and bedroom filters, show "
                "property details, and help compare two options. "
                "Try entering a specific search request."
            )
        return (
            "Я могу искать дома и квартиры в Майами, Остине и Сан-Франциско, "
            "учитывать бюджет и количество спален, показывать характеристики "
            "объектов и помогать сравнивать два варианта. "
            "Попробуйте задать конкретный запрос."
        )

    if en:
        return (
            "I'm currently running in demo mode and answering from the property "
            "catalogue. Please specify a city, property type, and budget. "
            "For example: 'An apartment in Austin under $400,000.'"
        )
    return (
        "Пока я работаю в демонстрационном режиме и отвечаю по каталогу недвижимости. "
        "Укажите город, тип объекта и бюджет. "
        "Например: «Квартира в Остине до 400 тысяч долларов»."
    )



def get_emily_reply(message):
    """Route Emily requests to Demo Mode or authorized OpenAI AI Mode."""

    ai_authorized = st.session_state.get("ai_access_granted", False)
    ai_selected = st.session_state.get("emily_mode", "demo") == "ai"

    if not ai_authorized or not ai_selected:
        return get_emily_response(message, properties, LANG)

    try:
        api_key = st.secrets.get("OPENAI_API_KEY")
    except Exception:
        api_key = None

    if not api_key:
        return (
            "OpenAI API key is not configured."
            if LANG == "en" else
            "Ключ OpenAI API не настроен."
        )

    try:
        history = st.session_state.get("emily_messages", [])[:-1]
        return get_ai_response(
            message=message,
            properties=properties,
            history=history,
            language=LANG,
            api_key=api_key
        )
    except Exception as error:
        return (
            f"OpenAI request failed: {error}"
            if LANG == "en" else
            f"Ошибка запроса к OpenAI: {error}"
        )



def set_emily_query(query):
    st.session_state.emily_messages.append(
        {"role": "user", "content": query}
    )

    answer = get_emily_reply(query)

    if isinstance(answer, dict):
        st.session_state.emily_messages.append(
            {"role": "assistant", **answer}
        )
    else:
        st.session_state.emily_messages.append(
            {"role": "assistant", "content": answer}
        )


# EMILY AI ASSISTANT
with st.container(border=True):
    emily_photo, emily_text = st.columns(
        [1, 4],
        vertical_alignment="center"
    )

    with emily_photo:
        st.image("assets/emily.png", width=180)

    with emily_text:
        st.markdown("## " + ("Hi! I’m Emily, your virtual real estate assistant" if LANG == "en" else "Привет! Я Emily, ваш виртуальный консультант"))
        st.write(
            ("I can help you explore properties, compare options, and find "
            "real estate in the USA." if LANG == "en" else
            "Помогу разобраться с объектами, сравнить варианты и подобрать "
            "недвижимость в США.")
        )
        st.caption("🟢 AI assistant · Demo mode" if LANG == "en" else "🟢 AI-консультант · Демонстрационный режим")

        button1, button2, button3 = st.columns(3)

        with button1:
            st.button(
                ("🏡 House in Miami" if LANG == "en" else "🏡 Дом в Майами"),
                key="emily_miami",
                use_container_width=True,
                on_click=set_emily_query,
                args=(("Find a house in Miami under $500,000" if LANG == "en" else "Дом в Майами до 500 тысяч долларов"),)
            )

        with button2:
            st.button(
                ("🏢 Apartment in Austin" if LANG == "en" else "🏢 Квартира в Остине"),
                key="emily_austin",
                use_container_width=True,
                on_click=set_emily_query,
                args=(("Find a 2-bedroom apartment in Austin" if LANG == "en" else "Квартира в Остине с 2 спальнями"),)
            )

        with button3:
            st.button(
                ("🌉 House in San Francisco" if LANG == "en" else "🌉 Дом в Сан-Франциско"),
                key="emily_sf",
                use_container_width=True,
                on_click=set_emily_query,
                args=(("Find a house in San Francisco under $900,000" if LANG == "en" else "Дом в Сан-Франциско до 900 тысяч долларов"),)
            )



# EMILY CHAT
st.divider()
st.subheader("💬 Chat with Emily" if LANG == "en" else "💬 Чат с Emily")

if "emily_mode" not in st.session_state:
    st.session_state.emily_mode = "demo"

if "ai_access_granted" not in st.session_state:
    st.session_state.ai_access_granted = False

if not st.session_state.ai_access_granted:
    st.session_state.emily_mode = "demo"

    if LANG == "en":
        st.caption("Demo Mode is available to everyone.")
        st.markdown("**AI Mode is available by invitation.**")
        access_input = st.text_input(
            "Enter AI access code",
            type="password",
            key="ai_access_input"
        )
        if st.button("Unlock AI Mode", key="unlock_ai_mode"):
            try:
                expected_code = st.secrets.get("AI_ACCESS_CODE", "")
            except Exception:
                expected_code = ""

            if expected_code and hmac.compare_digest(
                access_input, str(expected_code)
            ):
                st.session_state.ai_access_granted = True
                st.session_state.emily_mode = "demo"
                st.rerun()
            else:
                st.error("Invalid access code.")
    else:
        st.caption("Демонстрационный режим доступен всем.")
        st.markdown("**Доступ к AI Mode предоставляется по приглашению.**")
        access_input = st.text_input(
            "Введите код доступа к AI Mode",
            type="password",
            key="ai_access_input"
        )
        if st.button("Разблокировать AI Mode", key="unlock_ai_mode"):
            try:
                expected_code = st.secrets.get("AI_ACCESS_CODE", "")
            except Exception:
                expected_code = ""

            if expected_code and hmac.compare_digest(
                access_input, str(expected_code)
            ):
                st.session_state.ai_access_granted = True
                st.session_state.emily_mode = "demo"
                st.rerun()
            else:
                st.error("Неверный код доступа.")
else:
    st.radio(
        "Response mode" if LANG == "en" else "Режим ответов",
        options=["demo", "ai"],
        format_func=lambda mode: (
            "Demo Mode" if mode == "demo" else "AI Mode"
        ),
        horizontal=True,
        key="emily_mode"
    )

    if LANG == "en":
        mode_caption = (
            "Local Python logic"
            if st.session_state.emily_mode == "demo"
            else "Powered by OpenAI API"
        )
        lock_label = "Lock AI access"
    else:
        mode_caption = (
            "Локальная логика Python"
            if st.session_state.emily_mode == "demo"
            else "Работает через OpenAI API"
        )
        lock_label = "Заблокировать AI Mode"

    st.caption(mode_caption)

    if st.button(lock_label, key="lock_ai_mode"):
        st.session_state.ai_access_granted = False
        st.session_state.emily_mode = "demo"
        st.rerun()



if "emily_messages" not in st.session_state:
    st.session_state.emily_messages = [
        {
            "role": "assistant",
            "content": ("How can I help you find a property?" if LANG == "en" else "Чем могу помочь с подбором недвижимости?")
        }
    ]

with st.container(border=True):
    for message in st.session_state.emily_messages:
        with st.chat_message(message["role"]):
            if message.get("kind") == "property_results":
                st.markdown(message["content"])

                for prop in message["properties"]:
                    with st.container(border=True):
                        st.markdown(f"**🏡 {prop['id']}**")
                        st.caption(f"📍 {prop['district']}, {prop['city']}")
                        st.markdown(
                            f"<div style='font-size:25px; font-weight:700; "
                            f"color:#176b50;'>${prop['price']:,}</div>",
                            unsafe_allow_html=True
                        )

                        info1, info2, info3 = st.columns(3)
                        info1.metric("Bedrooms" if LANG == "en" else "Спальни", prop["bedrooms"])
                        info2.metric("Area" if LANG == "en" else "Площадь", f"{prop['area_m2']} m²")
                        info3.metric("Bathrooms" if LANG == "en" else "Ванные", prop["bathrooms"])

                st.caption(
                    f"{'Properties found' if LANG == 'en' else 'Найдено объектов'}: {message['total']}"
                )
            else:
                st.markdown(message["content"])

    user_message = st.chat_input(
        ("Type a message to Emily..." if LANG == "en" else "Напишите сообщение Emily..."),
        key="emily_chat_input"
    )

    if user_message:
        st.session_state.emily_messages.append(
            {"role": "user", "content": user_message}
        )

        answer = get_emily_reply(user_message)

        if isinstance(answer, dict):
            st.session_state.emily_messages.append(
                {"role": "assistant", **answer}
            )
        else:
            st.session_state.emily_messages.append(
                {"role": "assistant", "content": answer}
            )

        st.rerun()

if st.button("🗑️ Clear chat" if LANG == "en" else "🗑️ Очистить переписку", key="clear_emily_chat"):
    st.session_state.emily_messages = [
        {
            "role": "assistant",
            "content": ("How can I help you find a property?" if LANG == "en" else "Чем могу помочь с подбором недвижимости?")
        }
    ]
    st.rerun()


def tr(ru, en):
    return en if LANG == "en" else ru

# HEADER
st.title(tr("🏡 AI-помощник по недвижимости США", "🏡 AI Real Estate Assistant USA"))
st.caption(tr("Подбор домов и квартир в США", "Find houses and apartments across the USA"))

st.info(
    "Демонстрационная версия. Объекты, цены и фотографии условные. "
    "Это не актуальные объявления о продаже."
)


# NATURAL LANGUAGE SEARCH
st.subheader(tr("🔎 Поиск на естественном языке", "🔎 Natural Language Search"))

natural_query = st.text_input(
    tr("Опишите, какую недвижимость вы ищете", "Describe the property you are looking for"),
    placeholder=tr("Например: Дом в Майами до 500 тысяч долларов с 3 спальнями", "Example: A house in Miami under $500,000 with 3 bedrooms"),
    key="natural_query"
)

if natural_query.strip():
    filtered, criteria = search_properties(properties, natural_query)
    recognized = describe_criteria(criteria)

    with st.expander(tr("Что понял поисковый помощник", "What the search assistant understood"), expanded=True):
        if recognized:
            for item in recognized:
                st.write(f"• {item}")
        else:
            st.write(tr("Параметры поиска не распознаны. Поиск по тексту.", "No search filters recognized. Searching by text."))

    if not recognized:
        query = natural_query.lower().strip()
        filtered = [
            p for p in properties
            if query in " ".join(str(v) for v in p.values()).lower()
        ]
else:
    filtered = properties.copy()


# SIDEBAR FILTERS
def reset_filters():
    st.session_state["filter_state"] = "Все штаты"
    st.session_state["filter_city"] = "Все города"
    st.session_state["filter_type"] = "Любой тип"
    st.session_state["filter_price_range"] = (min_price, max_price)
    st.session_state["filter_bedrooms"] = "Любое количество"
    st.session_state["filter_favorites_only"] = False


st.sidebar.header(tr("Дополнительные фильтры", "Additional Filters"))

states = sorted({p["state"] for p in properties})

min_price = min(p["price"] for p in properties)
max_price = max(p["price"] for p in properties)

def format_filter_option(value):
    translations = {
        "Все штаты": "All states",
        "Все города": "All cities",
        "Любой тип": "Any property type",
        "Дом": "House",
        "Квартира / Condo": "Apartment / Condo",
        "Любое количество": "Any number",
    }
    if LANG == "en":
        return translations.get(value, str(value))
    return str(value)


selected_state = st.sidebar.selectbox(
    tr("Штат", "State"),
    ["Все штаты"] + states,
    key="filter_state",
    format_func=format_filter_option
)

cities = sorted({
    p["city"] for p in properties
    if selected_state == "Все штаты" or p["state"] == selected_state
})

selected_city = st.sidebar.selectbox(
    tr("Город", "City"),
    ["Все города"] + cities,
    key="filter_city",
    format_func=format_filter_option
)

type_options = {
    "Дом": "house",
    "Квартира / Condo": "apartment"
}

selected_type = st.sidebar.selectbox(
    tr("Тип недвижимости", "Property type"),
    ["Любой тип"] + list(type_options.keys()),
    key="filter_type",
    format_func=format_filter_option
)

price_range = st.sidebar.slider(
    tr("Бюджет (USD)", "Budget (USD)"),
    min_value=min_price,
    max_value=max_price,
    value=(min_price, max_price),
    step=10000,
    format="$%d",
    key="filter_price_range"
)

bedroom_options = sorted({p["bedrooms"] for p in properties})

selected_bedrooms = st.sidebar.selectbox(
    tr("Спальни", "Bedrooms"),
    ["Любое количество"] + bedroom_options,
    key="filter_bedrooms",
    format_func=format_filter_option
)

st.sidebar.divider()

favorites_only = st.sidebar.checkbox(
    tr("❤️ Только избранное", "❤️ Favorites only"),
    key="filter_favorites_only"
)

st.sidebar.button(
    tr("Сбросить фильтры", "Reset filters"),
    use_container_width=True,
    on_click=reset_filters
)

def clear_favorites():
    st.session_state.favorites.clear()

st.sidebar.button(
    tr("Очистить избранное", "Clear favorites"),
    use_container_width=True,
    on_click=clear_favorites
)

# APPLY FILTERS
if selected_state != "Все штаты":
    filtered = [p for p in filtered if p["state"] == selected_state]

if selected_city != "Все города":
    filtered = [p for p in filtered if p["city"] == selected_city]

if selected_type != "Любой тип":
    filtered = [
        p for p in filtered
        if p["type"] == type_options[selected_type]
    ]

filtered = [
    p for p in filtered
    if price_range[0] <= p["price"] <= price_range[1]
]

if selected_bedrooms != "Любое количество":
    filtered = [
        p for p in filtered
        if p["bedrooms"] == selected_bedrooms
    ]

if favorites_only:
    filtered = [
        p for p in filtered
        if p["id"] in st.session_state.favorites
    ]


# SORTING
sort_order = st.selectbox(
    tr("Сортировка", "Sort by"),
    [tr("Сначала дешевле", "Lowest price first"), tr("Сначала дороже", "Highest price first"), tr("Больше площадь", "Largest area")]
)

if sort_order == tr("Сначала дешевле", "Lowest price first"):
    filtered.sort(key=lambda p: p["price"])
elif sort_order == tr("Сначала дороже", "Highest price first"):
    filtered.sort(key=lambda p: p["price"], reverse=True)
else:
    filtered.sort(key=lambda p: p["area_m2"], reverse=True)


# SUMMARY
st.divider()

col1, col2, col3, col4 = st.columns(4)

col1.metric(tr("Найдено объектов", "Properties found"), len(filtered))
col2.metric(tr("В избранном", "Favorites"), len(st.session_state.favorites))

if filtered:
    average_price = sum(p["price"] for p in filtered) // len(filtered)
    average_area = sum(p["area_m2"] for p in filtered) // len(filtered)

    col3.metric(tr("Средняя цена", "Average price"), f"${average_price:,}")
    col4.metric(tr("Средняя площадь", "Average area"), f"{average_area} m²" if LANG == "en" else f"{average_area} м²")
else:
    col3.metric(tr("Средняя цена", "Average price"), "—")
    col4.metric(tr("Средняя площадь", "Average area"), "—")


# PROPERTY CARDS
st.divider()
st.subheader(tr("🏘️ Результаты поиска", "🏘️ Search Results"))

if not filtered:
    st.warning(tr("По заданным параметрам ничего не найдено.", "No properties match the selected criteria."))

for p in filtered:
    property_id = p["id"]
    is_favorite = property_id in st.session_state.favorites

    property_type = (
        tr("Дом", "House") if p["type"] == "house"
        else tr("Квартира / Condo", "Apartment / Condo")
    )

    with st.container(border=True):
        image_col, info_col = st.columns([1.15, 2])

        with image_col:
            image_url = PROPERTY_IMAGES.get(property_id)

            if image_url:
                st.image(image_url, use_container_width=True)
            else:
                st.image(
                    "https://images.unsplash.com/photo-1600585154340-be6161a56a0c?w=1000",
                    use_container_width=True
                )

        with info_col:
            st.markdown(
                f'<div class="property-title">{property_type} | {property_id}</div>',
                unsafe_allow_html=True
            )

            st.markdown(
                f'<div class="property-location">📍 {p["city"]}, '
                f'{p["state_code"]} | {p["district"]}</div>',
                unsafe_allow_html=True
            )

            st.markdown(
                f'<div class="property-price">${p["price"]:,}</div>',
                unsafe_allow_html=True
            )

            metric1, metric2, metric3, metric4 = st.columns(4)

            metric1.metric(tr("Спальни", "Bedrooms"), p["bedrooms"])
            metric2.metric(tr("Ванные", "Bathrooms"), p["bathrooms"])
            metric3.metric(tr("Комнаты", "Rooms"), p["rooms"])
            metric4.metric(tr("Площадь", "Area"), f'{p["area_m2"]} {"m²" if LANG == "en" else "м²"}')

            st.write(p["description"])

            button_col, emily_col, details_col = st.columns(3)

            with button_col:
                favorite_label = (
                    tr("❤️ Убрать из избранного", "❤️ Remove from favorites")
                    if is_favorite
                    else tr("🤍 В избранное", "🤍 Add to favorites")
                )

                if st.button(
                    favorite_label,
                    key=f"favorite_{property_id}",
                    use_container_width=True
                ):
                    if is_favorite:
                        st.session_state.favorites.remove(property_id)
                    else:
                        st.session_state.favorites.add(property_id)

                    st.rerun()

            with emily_col:
                with st.popover(
                    tr("💬 Спросить Emily", "💬 Ask Emily"),
                    use_container_width=True
                ):
                    st.markdown("### " + tr("Emily о выбранном объекте", "Emily about this property"))
                    st.write(
                        f"Это {property_type.lower()} в городе "
                        f"{p['city']}, район {p['district']}."
                    )
                    st.write(
                        f"Цена объекта составляет ${p['price']:,}. "
                        f"Площадь — {p['area_m2']} м²."
                    )
                    st.write(
                        f"Количество спален: {p['bedrooms']}. "
                        f"Количество ванных комнат: {p['bathrooms']}. "
                        f"Всего комнат: {p['rooms']}."
                    )
                    st.write("**Что важно знать:**")
                    st.write(p["description"])
                    st.caption(
                        tr("Ответ сформирован по демонстрационным данным каталога.", "This response is based on demo catalogue data.")
                    )

            with details_col:
                with st.popover(
                    tr("Подробнее", "Details"),
                    use_container_width=True
                ):
                    st.subheader(f"{tr('Объект', 'Property')} {property_id}")
                    st.write(f"**{tr('Тип', 'Type')}:** {property_type}")
                    st.write(f'**{tr("Город", "City")}:** {p["city"]}, {p["state"]}')
                    st.write(f'**{tr("Район", "District")}:** {p["district"]}')
                    st.write(f'**{tr("Цена", "Price")}:** ${p["price"]:,}')
                    st.write(f'**{tr("Площадь", "Area")}:** {p["area_m2"]} {"m²" if LANG == "en" else "м²"}')
                    st.write(f'**{tr("Спальни", "Bedrooms")}:** {p["bedrooms"]}')
                    st.write(f'**{tr("Ванные комнаты", "Bathrooms")}:** {p["bathrooms"]}')
                    st.write(f'**{tr("Комнаты", "Rooms")}:** {p["rooms"]}')
                    st.write(p["description"])



# PROPERTY COMPARISON
st.divider()
st.subheader(tr("⚖️ Сравнение недвижимости", "⚖️ Property Comparison"))
st.write(tr("Выберите два объекта, чтобы Emily помогла оценить различия.", "Select two properties and let Emily compare them."))

property_options = {
    f"{p['id']} | {p['city']} | ${p['price']:,}": p
    for p in properties
}

option_labels = list(property_options.keys())

if len(option_labels) >= 2:
    compare_col1, compare_col2 = st.columns(2)

    with compare_col1:
        first_label = st.selectbox(
            tr("Первый объект", "First property"),
            option_labels,
            index=0,
            key="comparison_first"
        )

    with compare_col2:
        second_label = st.selectbox(
            tr("Второй объект", "Second property"),
            option_labels,
            index=1,
            key="comparison_second"
        )

    if first_label == second_label:
        st.warning(tr("Выберите два разных объекта для сравнения.", "Select two different properties to compare."))
    else:
        first = property_options[first_label]
        second = property_options[second_label]

        image_col1, image_col2 = st.columns(2)

        with image_col1:
            st.markdown(f"### {first['id']}")
            image_url = PROPERTY_IMAGES.get(first["id"])
            if image_url:
                st.image(image_url, use_container_width=True)
            st.markdown(f"**{first['city']}, {first['state_code']}**")
            st.markdown(f"## ${first['price']:,}")

        with image_col2:
            st.markdown(f"### {second['id']}")
            image_url = PROPERTY_IMAGES.get(second["id"])
            if image_url:
                st.image(image_url, use_container_width=True)
            st.markdown(f"**{second['city']}, {second['state_code']}**")
            st.markdown(f"## ${second['price']:,}")

        st.markdown("### " + tr("Характеристики объектов", "Property Features"))

        comparison_rows = [
            (tr("Тип недвижимости", "Property type"),
             tr("Дом", "House") if first["type"] == "house" else tr("Квартира / Condo", "Apartment / Condo"),
             tr("Дом", "House") if second["type"] == "house" else tr("Квартира / Condo", "Apartment / Condo")),
            (tr("Район", "District"), first["district"], second["district"]),
            (tr("Цена", "Price"), f"${first['price']:,}", f"${second['price']:,}"),
            (tr("Площадь", "Area"), f"{first['area_m2']} {"m²" if LANG == "en" else "м²"}", f"{second['area_m2']} {"m²" if LANG == "en" else "м²"}"),
            (tr("Спальни", "Bedrooms"), str(first["bedrooms"]), str(second["bedrooms"])),
            (tr("Ванные комнаты", "Bathrooms"), str(first["bathrooms"]), str(second["bathrooms"])),
            (tr("Всего комнат", "Total rooms"), str(first["rooms"]), str(second["rooms"])),
        ]

        comparison_table = {
            tr("Параметр", "Feature"): [row[0] for row in comparison_rows],
            first["id"]: [row[1] for row in comparison_rows],
            second["id"]: [row[2] for row in comparison_rows],
        }

        comparison_display = [
            {
                "Параметр": row[0],
                first["id"]: row[1],
                second["id"]: row[2],
            }
            for row in comparison_rows
        ]

        st.table(comparison_display)

        if st.button(
            tr("💬 Попросить Emily сравнить", "💬 Ask Emily to compare"),
            use_container_width=True,
            type="primary",
            key="run_property_comparison"
        ):
            price_difference = abs(first["price"] - second["price"])
            area_difference = abs(first["area_m2"] - second["area_m2"])
            bedroom_difference = abs(first["bedrooms"] - second["bedrooms"])

            st.markdown("### " + tr("💬 Анализ Emily", "💬 Emily’s Analysis"))

            if first["price"] == second["price"]:
                st.write(tr("Стоимость обоих объектов одинаковая.", "Both properties have the same price."))
            else:
                cheaper = first if first["price"] < second["price"] else second
                st.write(
                    f"**{tr('По цене', 'Price')}:** {cheaper['id']} {tr('дешевле на', 'is cheaper by')} "
                    f"${price_difference:,}."
                )

            if first["area_m2"] == second["area_m2"]:
                st.write(tr("Площадь объектов одинаковая.", "Both properties have the same area."))
            else:
                larger = first if first["area_m2"] > second["area_m2"] else second
                st.write(
                    f"**{tr('По площади', 'Area')}:** {larger['id']} {tr('просторнее на', 'is larger by')} "
                    f"{area_difference} м²."
                )

            if first["bedrooms"] == second["bedrooms"]:
                st.write(tr("Количество спален одинаковое.", "Both properties have the same number of bedrooms."))
            else:
                more_bedrooms = (
                    first if first["bedrooms"] > second["bedrooms"] else second
                )
                st.write(
                    f"**{tr('По количеству спален', 'Bedrooms')}:** {more_bedrooms['id']} {tr('на', 'has')} "
                    f"{bedroom_difference} {tr('больше', 'more')}."
                )

            st.markdown("#### " + tr("Кому может подойти каждый вариант", "Who might prefer each option"))

            st.write(
                f"**{first['id']}:** {first['city']}, {tr('район', 'district')} {first['district']}. "
                f"Цена ${first['price']:,}, площадь {first['area_m2']} м², "
                f"{tr('спален', 'bedrooms')}: {first['bedrooms']}."
            )

            st.write(
                f"**{second['id']}:** {second['city']}, {tr('район', 'district')} {second['district']}. "
                f"Цена ${second['price']:,}, площадь {second['area_m2']} м², "
                f"{tr('спален', 'bedrooms')}: {second['bedrooms']}."
            )

            st.info(
                tr("Выбор зависит от бюджета и необходимого пространства. ", "The choice depends on your budget and space requirements. ") +
                tr("По имеющимся данным нельзя достоверно оценить состояние ", "The available data is not sufficient to reliably assess the condition, ") +
                tr("недвижимости, качество района или инвестиционную доходность.", "neighborhood quality, or investment potential.")
            )

            st.caption(
                tr("Анализ Emily основан на демонстрационных данных каталога. ", "Emily’s analysis is based on demo catalogue data. ") +
                tr("Цены и фотографии условные.", "Prices and photos are illustrative.")
            )
else:
    st.info(tr("Для сравнения необходимо минимум два объекта.", "At least two properties are required for comparison."))

# FOOTER
st.divider()
st.caption(
    tr("AI Real Estate Assistant | USA | Portfolio Demo | Illustrative Data", "AI Real Estate Assistant | USA | Portfolio Demo | Illustrative Data")
)
