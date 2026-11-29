import os
import re
import json
import time
import requests

from bs4 import BeautifulSoup


# ============================================================
# CONFIG
# ============================================================

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
CHAT_ID = "1924391113"

STATE_FILE = "state.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/158.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fi-FI,fi;q=0.9,en-US;q=0.8,en;q=0.7",
}


PRODUCTS = [

    # VERKKOKAUPPA
    {
        "store": "Verkkokauppa",
        "name": "Sony DualSense GTA VI Limited Edition - Black",
        "url": "https://www.verkkokauppa.com/en/product/1073438/Sony-Dualsense-GTA-VI-Limited-Edition-game-controller-black",
        "checker": "verkkokauppa",
    },
    {
        "store": "Verkkokauppa",
        "name": "Sony DualSense GTA VI Limited Edition - White",
        "url": "https://www.verkkokauppa.com/en/product/1073441/Sony-Dualsense-GTA-VI-Limited-Edition-game-controller-white",
        "checker": "verkkokauppa",
    },

    # POWER
    {
        "store": "Power",
        "name": "Sony DualSense GTA VI Limited Edition - Black",
        "url": "https://www.power.fi/pelaaminen/playstation/playstation-ohjaimet/playstation-5-dualsense-gta-vi-limited-edition-langaton-peliohjain-musta/p-4530920/",
        "checker": "power",
    },
    {
        "store": "Power",
        "name": "Sony DualSense GTA VI Limited Edition - White",
        "url": "https://www.power.fi/pelaaminen/playstation/playstation-ohjaimet/playstation-5-dualsense-gta-vi-limited-edition-langaton-peliohjain-valkoinen/p-4530922/",
        "checker": "power",
    },

    # TELIA
    {
        "store": "Telia",
        "name": "Sony DualSense GTA VI - Black",
        "url": "https://www.telia.fi/kauppa/tuote/sony-ps5-dualsense-gta-vi",
        "checker": "telia",
    },

    # PRISMA
    {
        "store": "Prisma",
        "name": "PlayStation 5 DualSense GTA6 Limited Edition - Black",
        "url": "https://www.prisma.fi/tuotteet/111403407/playstation-5-dualsense-gta6-limited-edition-black-peliohjain-111403407",
        "checker": "prisma",
    },
    {
        "store": "Prisma",
        "name": "PlayStation 5 DualSense GTA6 Limited Edition - White",
        "url": "https://www.prisma.fi/tuotteet/111403408/playstation-5-dualsense-gta6-limited-edition-white-peliohjain-111403408",
        "checker": "prisma",
    },

    # GIGANTTI
    {
        "store": "Gigantti",
        "name": "PlayStation 5 DualSense GTA VI - Black",
        "url": "https://www.gigantti.fi/product/gaming/pelikonsolit-ja-tarvikkeet/playstation/playstation-tarvikkeet/playstation-5-dualsense-gta-vi-langaton-ohjain-musta-le/1140052",
        "checker": "gigantti",
    },
]


# ============================================================
# TELEGRAM
# ============================================================

def send_telegram(message):
    if not BOT_TOKEN:
        print("⚠️ TELEGRAM_BOT_TOKEN is not set")
        return

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    data = {
        "chat_id": CHAT_ID,
        "text": message,
    }

    try:
        response = requests.post(
            url,
            data=data,
            timeout=20
        )
        response.raise_for_status()
    except Exception as e:
        print(f"❌ Telegram error: {e}")


# ============================================================
# STATE
# ============================================================

def load_state():

    if not os.path.exists(STATE_FILE):
        return {}

    try:
        with open(
            STATE_FILE,
            "r",
            encoding="utf-8"
        ) as f:
            return json.load(f)

    except Exception:
        return {}


def save_state(state):

    with open(
        STATE_FILE,
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(
            state,
            f,
            indent=2,
            ensure_ascii=False
        )


# ============================================================
# VERKKOKAUPPA
# ============================================================

def check_verkkokauppa(url):

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    text = BeautifulSoup(
        response.text,
        "html.parser"
    ).get_text(
        " ",
        strip=True
    )

    match = re.search(
        r"Delivered\s+(Not available|Available)",
        text,
        re.IGNORECASE
    )

    if match:
        return match.group(1).lower() == "available"

    match = re.search(
        r"Ready to ship\s+(\d+)\s+pcs",
        text,
        re.IGNORECASE
    )

    if match:
        return int(match.group(1)) > 0

    return False


# ============================================================
# POWER
# ============================================================

def check_power(url):

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    html = response.text

    soup = BeautifulSoup(
        html,
        "html.parser"
    )

    print(f"   Power HTML: {len(html)} characters")

    for script in soup.find_all(
        "script",
        type="application/ld+json"
    ):

        try:

            data = json.loads(
                script.string or script.get_text()
            )

            items = (
                data
                if isinstance(data, list)
                else [data]
            )

            for item in items:

                if not isinstance(item, dict):
                    continue

                offers = item.get("offers", {})

                if not isinstance(offers, dict):
                    continue

                availability = offers.get(
                    "availability"
                )

                if availability:

                    print(
                        "   Power availability:",
                        availability.split("/")[-1]
                    )

                    if "InStock" in availability:
                        return True

                    if "OutOfStock" in availability:
                        return False

        except Exception:
            pass

    lower_html = html.lower()

    if "outofstock" in lower_html:
        return False

    if "instock" in lower_html:
        return True

    return False


# ============================================================
# TELIA BLACK
# ============================================================

def check_telia(url):

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    html = response.text

    print(f"   Telia HTML: {len(html)} characters")

    soup = BeautifulSoup(
        html,
        "html.parser"
    )

    text = soup.get_text(
        " ",
        strip=True
    )

    lower_text = text.lower()

    # Current Telia page explicitly contains this
    # when the controller is unavailable.

    if "loppuunmyyty" in lower_text:
        return False

    if "tilapäisesti loppu" in lower_text:
        return False

    if "ei saatavilla" in lower_text:
        return False

    # Possible available states
    available_phrases = [
        "lisää ostoskoriin",
        "osta nyt",
        "tilaa nyt",
        "add to cart",
        "buy now",
    ]

    for phrase in available_phrases:

        if phrase in lower_text:
            return True

    return False


# ============================================================
# PRISMA
# ============================================================

def check_prisma(url):

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    text = BeautifulSoup(
        response.text,
        "html.parser"
    ).get_text(
        " ",
        strip=True
    )

    lower_text = text.lower()

    sold_out = [
        "ei saatavilla",
        "loppuunmyyty",
        "tilapäisesti loppu",
    ]

    for phrase in sold_out:

        if phrase in lower_text:
            return False

    available = [
        "lisää ostoskoriin",
        "osta",
        "tilaa",
    ]

    for phrase in available:

        if phrase in lower_text:
            return True

    return False


# ============================================================
# GIGANTTI
# ============================================================

def check_gigantti(url):

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    text = BeautifulSoup(
        response.text,
        "html.parser"
    ).get_text(
        " ",
        strip=True
    )

    lower_text = text.lower()

    sold_out = [
        "tätä tuotetta ei ole saatavilla",
        "ei saatavilla",
        "loppuunmyyty",
        "out of stock",
    ]

    for phrase in sold_out:

        if phrase in lower_text:
            return False

    available = [
        "lisää ostoskoriin",
        "osta nyt",
        "add to cart",
        "buy now",
    ]

    for phrase in available:

        if phrase in lower_text:
            return True

    return False


# ============================================================
# SELECT CHECKER
# ============================================================

def check_product(product):

    checker = product["checker"]

    if checker == "verkkokauppa":
        return check_verkkokauppa(
            product["url"]
        )

    if checker == "power":
        return check_power(
            product["url"]
        )

    if checker == "telia":
        return check_telia(
            product["url"]
        )

    if checker == "prisma":
        return check_prisma(
            product["url"]
        )

    if checker == "gigantti":
        return check_gigantti(
            product["url"]
        )

    return False


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("STOCK MONITOR")
    print(time.strftime("%Y-%m-%d %H:%M:%S"))
    print("=" * 70)

    state = load_state()

    new_state = {}

    for product in PRODUCTS:

        key = (
            product["store"]
            + "|"
            + product["name"]
        )

        try:

            available = check_product(
                product
            )

        except Exception as e:

            print(
                f"❌ ERROR | "
                f"{product['store']} | "
                f"{product['name']}"
            )

            print(
                f"   {type(e).__name__}: {e}"
            )

            # Keep old state if request failed
            new_state[key] = state.get(
                key,
                False
            )

            continue

        new_state[key] = available

        if available:

            print(
                f"🟢 AVAILABLE | "
                f"{product['store']} | "
                f"{product['name']}"
            )

        else:

            print(
                f"🔴 OUT OF STOCK | "
                f"{product['store']} | "
                f"{product['name']}"
            )

        previous = state.get(
            key,
            False
        )

        # Notify only when:
        # FALSE -> TRUE

        if available and not previous:

            message = (
                "🚨 STOCK AVAILABLE!\n\n"
                f"🏪 {product['store']}\n"
                f"🎮 {product['name']}\n\n"
                f"🔗 {product['url']}"
            )

            send_telegram(message)

            print(
                "   📲 Telegram notification sent!"
            )

    save_state(new_state)

    print("=" * 70)


if __name__ == "__main__":
    main()