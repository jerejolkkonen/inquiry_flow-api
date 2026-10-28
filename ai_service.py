from dotenv import load_dotenv
from google import genai

from models import GigInquiry

load_dotenv()

client = genai.Client()

def analyze_message(message):
    prompt = f"""
Päätä, onko viesti keikkakysely. Keikkakysely tiedustelee bändin varaamista tai saatavuutta tapahtumaan.

Jos viesti ei ole keikkakysely, aseta is_gig_inquiry arvoon false ja kaikki muut kentät arvoon null.

Jos viesti on keikkakysely, aseta is_gig_inquiry arvoon true.
Valitse event_type täsmälleen yhdestä arvosta: Häät, Syntymäpäivät, Yritysjuhlat, Valmistujaiset, Muut.
Yritysjuhlat on työn, oppilaitoksen tai muun organisaation juhla, vaikka viestissä ei olisi sanaa yritysjuhlat. Esimerkkejä ovat firman juhlat, pikkujoulut ja kurssijuhlat.
Jos mikään muu arvo ei sovi, valitse Muut.

Täytä event_date, event_city ja customer_name ja guest_count vain tiedolla, jonka viesti sanoo suoraan. guest_count on yksi luku tai väli, esimerkiksi 80 tai 50-100.
Jos tieto puuttuu tai on epäselvä, käytä null. Älä keksi puuttuvaa arvoa.

Viesti:
{message}
"""

    response = client.interactions.create(
        model="gemini-3.1-flash-lite",
        input=prompt,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": GigInquiry.model_json_schema(),
        },
    )

    return GigInquiry.model_validate_json(response.output_text)