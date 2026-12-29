import re
import secrets
from typing import Any, Dict, List, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import hash_token_value
from app.models.user import User
from app.repositories.center_repository import CenterRepository
from app.repositories.chat_repository import ChatRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.service_repository import ServiceRepository
from app.schemas.center import CenterResponse
from app.schemas.chatbot import (
    ChatConversationDetail,
    ChatMessageItem,
    ChatbotMessageRequest,
    ChatbotMessageResponse,
    SuggestedAction,
)
from app.services.ai_provider_manager import (
    AIAllProvidersFailedError,
    AICompletionResult,
    AINonRetryableRequestError,
    ai_provider_manager,
)
from app.services.center_service import CenterService

# Verified offline civic reference snippets keyed by service topic & language
VERIFIED_KNOWLEDGE_BASE: Dict[str, Dict[str, Dict[str, Any]]] = {
    "pan": {
        "en": {
            "answer": """### Documents Required for PAN Card (Form 49A)

To apply for a fresh PAN Card online or offline, you need:

1. **Proof of Identity (POI)**:
   - Aadhaar Card (recommended for instant paperless e-KYC)
   - Passport, Voter ID Card, or Driving License

2. **Proof of Address (POA)**:
   - Electricity / Water / Piped Gas bill (less than 3 months old)
   - Bank Account statement / Passbook
   - Rent Agreement or Aadhaar

3. **Proof of Date of Birth (DOB)**:
   - Birth Certificate or 10th / Matriculation Marksheet
   - Passport or Aadhaar

4. **Photographs**: 2 recent color passport-size photos (for physical application).

*Tip: If your Aadhaar is linked with an active mobile number, you can generate an instant e-PAN free of cost.*""",
            "source": "Income Tax Department (Protean NSDL / UTIITSL)",
            "portal_url": "https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html",
            "suggested_actions": [
                {"label": "View PAN Card Guide", "action": "/services/pan-card"},
                {"label": "NSDL Official Portal", "link": "https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html"},
            ],
        },
        "ta": {
            "answer": """### பான் கார்டுக்கு (PAN Card) தேவையான ஆவணங்கள்

புதிய பான் கார்டுக்கு விண்ணப்பிக்க தேவையான முதன்மை ஆவணங்கள்:

1. **அடையாளச் சான்று**:
   - ஆதார் அட்டை (உடனடி சரிபார்ப்பிற்கு சிறந்தது)
   - பாஸ்போர்ட், வாக்காளர் அட்டை அல்லது ஓட்டுநர் உரிமம்

2. **முகவரிச் சான்று**:
   - மின்சாரக் கட்டண ரசீது அல்லது குடிநீர் கட்டண ரசீது (3 மாதங்களுக்குள்)
   - வங்கி கணக்கு புத்தகம் / அறிக்கை

3. **பிறந்த தேதி சான்று**:
   - பிறப்புச் சான்றிதழ் அல்லது 10-ஆம் வகுப்பு மதிப்பெண் பட்டியல்""",
            "source": "வருமான வரித்துறை (NSDL / UTIITSL)",
            "portal_url": "https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html",
            "suggested_actions": [
                {"label": "பான் கார்டு வழிகாட்டி", "action": "/services/pan-card"},
                {"label": "அதிகாரப்பூர்வ தளம்", "link": "https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html"},
            ],
        },
        "te": {
            "answer": """### పాన్ కార్డ్ కోసం అవసరమైన పత్రాలు

కొత్త పాన్ కార్డ్ దరఖాస్తుకు అవసరమైన పత్రాలు:

1. **గుర్తింపు రుజువు (POI)**: ఆధార్ కార్డ్, పాస్‌పోర్ట్, ఓటరు కార్డు లేదా డ్రైవింగ్ లైసెన్స్.
2. **చిరునామా రుజువు (POA)**: 3 నెలల లోపు విద్యుత్/నీటి బిల్లు, బ్యాంక్ పాస్‌బుక్ లేదా ఆధార్.
3. **పుట్టిన తేదీ రుజువు (DOB)**: జనన ధృవీకరణ పత్రం లేదా 10వ తరగతి మార్కుల జాబితా.""",
            "source": "ఆదాయపు పన్ను శాఖ (NSDL)",
            "portal_url": "https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html",
            "suggested_actions": [
                {"label": "పాన్ కార్డ్ వివరాలు", "action": "/services/pan-card"},
            ],
        },
        "hi": {
            "answer": """### पैन कार्ड (PAN Card) हेतु आवश्यक दस्तावेज़

नए पैन कार्ड के आवेदन के लिए निम्नलिखित दस्तावेजों की आवश्यकता होती है:

1. **पहचान का प्रमाण**: आधार कार्ड, पासपोर्ट, मतदाता पहचान पत्र या ड्राइविंग लाइसेंस।
2. **पते का प्रमाण**: बिजली या पानी का बिल (3 माह से अधिक पुराना न हो), बैंक पासबुक या आधार।
3. **जन्म तिथि का प्रमाण**: जन्म प्रमाण पत्र या 10वीं की अंकतालिका।""",
            "source": "आयकर विभाग (NSDL/UTIITSL)",
            "portal_url": "https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html",
            "suggested_actions": [
                {"label": "पैन कार्ड गाइड देखें", "action": "/services/pan-card"},
                {"label": "आधिकारिक पोर्टल", "link": "https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html"},
            ],
        },
    },
    "aadhaar": {
        "en": {
            "answer": """### How to Update Aadhaar Card Address & Details

1. **Online Address Update**:
   - Visit **myAadhaar.uidai.gov.in** and log in via Aadhaar OTP.
   - Select **Update Address in Aadhaar** and upload valid address proof.
   - Pay the statutory fee of **₹50** and note down the **URN**.

2. **Mobile Number / Biometric Update**:
   - Requires an in-person visit to an authorized **Aadhaar Seva Kendra (ASK)**.""",
            "source": "Unique Identification Authority of India (UIDAI)",
            "portal_url": "https://myaadhaar.uidai.gov.in/",
            "suggested_actions": [
                {"label": "Aadhaar Details Guide", "action": "/services/aadhaar-update"},
                {"label": "Find Nearby Aadhaar Centers", "action": "/centers"},
                {"label": "myAadhaar Official Portal", "link": "https://myaadhaar.uidai.gov.in/"},
            ],
        },
        "ta": {
            "answer": """### ஆதார் முகவரி மற்றும் விவரங்களை எவ்வாறு மாற்றுவது?

1. **இணையவழி முகவரி மாற்றம்**: **myAadhaar.uidai.gov.in** தளத்தில் OTP மூலம் உள்நுழைந்து முகவரி சான்றைப் பதிவேற்றி ₹50 கட்டணம் செலுத்தவும்.
2. **மொபைல் எண் / கைரேகை மாற்றம்**: அருகிலுள்ள **ஆதார் சேவை மையத்திற்கு (ASK)** நேரில் செல்ல வேண்டும்.""",
            "source": "UIDAI",
            "portal_url": "https://myaadhaar.uidai.gov.in/",
            "suggested_actions": [
                {"label": "ஆதார் வழிகாட்டி", "action": "/services/aadhaar-update"},
                {"label": "அருகிலுள்ள மையம்", "action": "/centers"},
            ],
        },
        "te": {
            "answer": """### ఆధార్ చిరునామా & వివరాలను ఎలా అప్‌డేట్ చేయాలి?

1. **ఆన్‌లైన్ చిరునామా అప్‌డేట్**: **myAadhaar.uidai.gov.in** లో OTP ద్వారా లాగిన్ అయి ₹50 చెల్లించండి.
2. **మొబైల్ నంబర్ / బయోమెట్రిక్ మార్పు**: సమీపంలోని ఆధార్ సేవా కేంద్రానికి వ్యక్తిగతంగా వెళ్లాలి.""",
            "source": "UIDAI",
            "portal_url": "https://myaadhaar.uidai.gov.in/",
            "suggested_actions": [{"label": "ఆధార్ సేవా కేంద్రాలు", "action": "/centers"}],
        },
        "hi": {
            "answer": """### आधार कार्ड में पता और विवरण कैसे अपडेट करें?

1. **ऑनलाइन पता सुधार**: **myAadhaar.uidai.gov.in** पर OTP से लॉगिन कर वैध पता प्रमाण अपलोड करें और ₹50 शुल्क जमा करें।
2. **मोबाइल नंबर एवं बायोमेट्रिक बदलाव**: निकटतम **आधार सेवा केंद्र (ASK)** पर व्यक्तिगत रूप से जाना अनिवार्य है।""",
            "source": "UIDAI",
            "portal_url": "https://myaadhaar.uidai.gov.in/",
            "suggested_actions": [
                {"label": "आधार विवरण देखें", "action": "/services/aadhaar-update"},
                {"label": "नजदीकी आधार केंद्र खोजें", "action": "/centers"},
            ],
        },
    },
    "voter": {
        "en": {
            "answer": """### How to Apply for Voter ID (EPIC)

1. Visit **voters.eci.gov.in** and submit **Form 6** (new enrolment) or **Form 8** (correction/transfer).
2. Upload passport photo, proof of age, and proof of ordinary residence.
3. Fee: **100% Free of charge**.""",
            "source": "Election Commission of India (ECI)",
            "portal_url": "https://voters.eci.gov.in/",
            "suggested_actions": [
                {"label": "View Voter ID Guide", "action": "/services/voter-id"},
                {"label": "ECI Voters Portal", "link": "https://voters.eci.gov.in/"},
            ],
        },
        "ta": {
            "answer": """### வாக்காளர் அடையாள அட்டைக்கு (Voter ID) எவ்வாறு விண்ணப்பிப்பது?

**voters.eci.gov.in** தளத்தில் **படிவம் 6 (Form 6)** பூர்த்தி செய்து வயது மற்றும் முகவரி சான்றுகளைப் பதிவேற்றவும். கட்டணம் முற்றிலும் இலவசம்.""",
            "source": "இந்திய தேர்தல் ஆணையம் (ECI)",
            "portal_url": "https://voters.eci.gov.in/",
            "suggested_actions": [{"label": "வாக்காளர் சேவை வழிகாட்டி", "action": "/services/voter-id"}],
        },
        "te": {
            "answer": """### ఓటరు గుర్తింపు కార్డు (Voter ID) దరఖాస్తు విధానం

**voters.eci.gov.in** పోర్టల్ ద్వారా **Form 6** పూరించి ఫోటో, వయసు మరియు నివాస పత్రాలను అప్‌లోడ్ చేయండి. ఇది పూర్తిగా ఉచితం.""",
            "source": "భారత ఎన్నికల సంఘం (ECI)",
            "portal_url": "https://voters.eci.gov.in/",
            "suggested_actions": [{"label": "ఓటర్ ఐడి వివరాలు", "action": "/services/voter-id"}],
        },
        "hi": {
            "answer": """### मतदाता पहचान पत्र (Voter ID) हेतु आवेदन कैसे करें?

**voters.eci.gov.in** पर जाकर **प्रारूप 6 (Form 6)** भरें तथा आयु व निवास प्रमाण अपलोड करें। यह सेवा पूर्णतः निःशुल्क है।""",
            "source": "भारत निर्वाचन आयोग (ECI)",
            "portal_url": "https://voters.eci.gov.in/",
            "suggested_actions": [
                {"label": "वोटर आईडी गाइड", "action": "/services/voter-id"},
                {"label": "ECI पोर्टल", "link": "https://voters.eci.gov.in/"},
            ],
        },
    },
    "passport": {
        "en": {
            "answer": """### Indian Passport Application Procedure & Fees

1. Register and fill the online application on **passportindia.gov.in**.
2. Statutory fees: Normal 36-page **₹1,500**, 60-page **₹2,000**, Tatkaal **+₹2,000**.
3. Book a slot and bring original address, DOB, and Non-ECR proofs to your **Passport Seva Kendra (PSK)**.""",
            "source": "Ministry of External Affairs (Passport Seva)",
            "portal_url": "https://www.passportindia.gov.in/",
            "suggested_actions": [
                {"label": "View Passport Guide", "action": "/services/passport"},
                {"label": "Passport Seva Portal", "link": "https://www.passportindia.gov.in/"},
            ],
        },
        "ta": {
            "answer": """### இந்திய பாஸ்போர்ட் விண்ணப்பம் மற்றும் கட்டணம்

**passportindia.gov.in** தளத்தில் விண்ணப்பிக்கவும். சாதாரண பாஸ்போர்ட் கட்டணம் **₹1,500** (தட்கல் கூடுதல் ₹2,000). அசல் ஆவணங்களுடன் PSK மையத்திற்குச் செல்ல வேண்டும்.""",
            "source": "வெளியுறவு அமைச்சகம்",
            "portal_url": "https://www.passportindia.gov.in/",
            "suggested_actions": [{"label": "பாஸ்போர்ட் வழிகாட்டி", "action": "/services/passport"}],
        },
        "te": {
            "answer": """### భారత పాస్‌పోర్ట్ దరఖాస్తు & ఫీజు వివరాలు

**passportindia.gov.in** లో దరఖాస్తు చేసి స్లాట్ బుక్ చేసుకోండి. సాధారణ పాస్‌పోర్ట్ ఫీజు **₹1,500**. ఒరిజినల్ పత్రాలతో PSK ను సందర్శించండి.""",
            "source": "విదేశీ వ్యవహారాల మంత్రిత్వ శాఖ",
            "portal_url": "https://www.passportindia.gov.in/",
            "suggested_actions": [{"label": "పాస్‌పోర్ట్ వివరాలు", "action": "/services/passport"}],
        },
        "hi": {
            "answer": """### भारतीय पासपोर्ट आवेदन प्रक्रिया एवं शुल्क

**passportindia.gov.in** पर ऑनलाइन फॉर्म भरें। सामान्य शुल्क **₹1,500** (तत्काल अतिरिक्त ₹2,000) है। मूल दस्तावेजों के साथ नजदीकी **पासपोर्ट सेवा केंद्र (PSK)** जाएं।""",
            "source": "विदेश मंत्रालय",
            "portal_url": "https://www.passportindia.gov.in/",
            "suggested_actions": [
                {"label": "पासपोर्ट गाइड देखें", "action": "/services/passport"},
                {"label": "पासपोर्ट सेवा पोर्टल", "link": "https://www.passportindia.gov.in/"},
            ],
        },
    },
    "centers": {
        "en": {
            "answer": """### Finding Nearby Government Service Centers

Use the interactive **Find Centers** locator to view addresses, hours, contact details, and directions for **Common Service Centres (CSC)**, **Aadhaar Seva Kendras (ASK)**, **Passport Seva Kendras (PSK)**, and **e-Sevai / Meeseva** kiosks.""",
            "source": "Digital India & State e-Governance Missions",
            "portal_url": "https://services.india.gov.in",
            "suggested_actions": [{"label": "Open Interactive Centers Map", "action": "/centers"}],
        },
        "ta": {
            "answer": """### அருகிலுள்ள அரசு சேவை மையங்கள்

இ-சேவை மையங்கள் (e-Sevai), ஆதார் சேவை மையங்கள் (ASK), மற்றும் பாஸ்போர்ட் மையங்களின் முகவரி மற்றும் தொலைபேசி எண்களைக் காண எங்கள் **Find Centers** பக்கத்தைப் பார்க்கவும்.""",
            "source": "TNeGA / Digital India",
            "portal_url": "https://services.india.gov.in",
            "suggested_actions": [{"label": "வரைபடத்தைக் காண்க", "action": "/centers"}],
        },
        "te": {
            "answer": """### సమీప ప్రభుత్వ సేవా కేంద్రాలు

మీసేవ (Meeseva), ఆధార్ సేవా కేంద్రాలు మరియు CSC కేంద్రాల వివరాల కోసం **Find Centers** మ్యాప్ ఉపయోగించండి.""",
            "source": "Digital India",
            "portal_url": "https://services.india.gov.in",
            "suggested_actions": [{"label": "కేంద్రాల మ్యాప్ చూడండి", "action": "/centers"}],
        },
        "hi": {
            "answer": """### नजदीकी सरकारी सेवा केंद्र खोजें

CSC, आधार सेवा केंद्र (ASK) और राज्य ई-डिस्ट्रिक्ट केंद्रों के पते व समय देखने के लिए **Find Centers** मानचित्र का उपयोग करें।""",
            "source": "Digital India",
            "portal_url": "https://services.india.gov.in",
            "suggested_actions": [{"label": "मानचित्र पर केंद्र खोजें", "action": "/centers"}],
        },
    },
}

UNMATCHED_RESPONSES: Dict[str, str] = {
    "en": (
        "I could not find an exact match in the verified civic knowledge base for that query. "
        "Please browse the **Services Directory** or search by service name (e.g., PAN Card, Aadhaar, Passport, Birth Certificate, Income Certificate, Driving License, Ration Card, PM-JAY)."
    ),
    "ta": (
        "உங்கள் கேள்விக்கு பொருத்தமான பதிவு உடனடியாகக் கிடைக்கவில்லை. "
        "**Services Directory** பக்கத்தில் சேவை பெயரைத் தேடவும் (PAN, Aadhaar, Passport, Birth Certificate, Income Certificate)."
    ),
    "te": (
        "మీ ప్రశ్నకు సరిపోయే ఖచ్చితమైన సమాచారం దొరకలేదు. "
        "దయచేసి **Services Directory** లో సేవ పేరు ద్వారా శోధించండి."
    ),
    "hi": (
        "इस प्रश्न के लिए सत्यापित डेटाबेस में सटीक मिलान नहीं मिला। "
        "कृपया **Services Directory** में सेवा के नाम से खोजें (जैसे PAN Card, Aadhaar, Passport, Birth Certificate, Income Certificate)।"
    ),
}

LANGUAGE_DISCLAIMERS = {
    "en": "Verify current requirements on the official government portal. AI responses provide guidance and are not legally authoritative.",
    "ta": "அதிகாரப்பூர்வ அரசு இணையதளத்தில் தற்போதைய தேவைகளைச் சரிபார்க்கவும். இந்த வழிகாட்டுதல் உதவிக்கு மட்டுமே, சட்டபூர்வமானது அல்ல.",
    "te": "అధికారిక ప్రభుత్వ పోర్టల్‌లో ప్రస్తుత నిబంధనలను ధృవీకరించుకోండి. AI సమాచారం సహాయం కోసం మాత్రమే, చట్టబద్ధమైనది కాదు.",
    "hi": "कृपया आधिकारिक सरकारी पोर्टल पर वर्तमान आवश्यकताओं का सत्यापन करें। यह एआई मार्गदर्शन केवल सहायता हेतु है, कानूनी रूप से बाध्यकारी नहीं।",
}

_STOPWORDS = {
    "the", "for", "and", "how", "what", "are", "can", "you", "need", "needed",
    "required", "with", "from", "this", "that", "where", "apply", "get",
}

_GENERIC_LOCATION_WORDS = {
    "me", "here", "my", "location", "gps", "nearby", "nearest", "closest", "around",
    "government", "govt", "service", "services", "center", "centers", "centre", "centres",
    "csc", "esevai", "eseva", "meeseva", "kendra", "kendras", "office", "offices",
    "aadhaar", "aadhar", "passport", "india", "find", "locate", "show", "search", "please",
}

_CENTER_PHRASES = (
    "service center",
    "service centre",
    "service centers",
    "service centres",
    "nearby center",
    "nearby centre",
    "nearby centers",
    "nearby centres",
    "nearest center",
    "nearest centre",
    "closest center",
    "closest centre",
    "find nearby",
    "near me",
    "csc",
    "common service",
    "aadhaar seva kendra",
    "aadhaar center",
    "aadhaar centre",
    "passport seva kendra",
    "passport center",
    "passport centre",
    "eseva",
    "esevai",
    "e-seva",
    "e-sevai",
    "meeseva",
    "taluk office",
    "kendra",
    "மையம்",
    "சேவை மையம்",
    "కేంద్రం",
    "సేవా కేంద్రం",
    "सेवा केंद्र",
    "नजदीकी",
)


class AIService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.chat_repo = ChatRepository(db)
        self.service_repo = ServiceRepository(db)
        self.doc_repo = DocumentRepository(db)
        self.center_repo = CenterRepository(db)
        self.center_service = CenterService(db)

    def _detect_topic(self, text: str) -> Optional[str]:
        lower = text.lower()
        is_center, _ = self._extract_center_intent(text)
        if is_center:
            return "centers"
        if any(w in lower for w in ["pan", "பான்", "పాన్", "पैन", "form 49a", "income tax"]):
            return "pan"
        if any(w in lower for w in ["aadhaar", "aadhar", "uidai", "ஆதார்", "ఆధార్", "आधार", "biometric"]):
            return "aadhaar"
        if any(w in lower for w in ["voter", "epic", "election", "வாக்காளர்", "ఓటర్", "मतदाता", "वोटर"]):
            return "voter"
        if any(w in lower for w in ["passport", "psk", "tatkaal", "பாஸ்போர்ட்", "పాస్‌పోర్ట్", "पासपोर्ट"]):
            return "passport"
        return None

    @staticmethod
    def _extract_center_intent(text: str) -> Tuple[bool, Optional[str]]:
        lower = (text or "").lower().strip()
        is_center = any(phrase in lower for phrase in _CENTER_PHRASES) or (
            any(tok in lower for tok in ("nearby", "nearest", "closest", "near me", "near ", "find ", "locate "))
            and any(tok in lower for tok in ("center", "centre", "kendra", "office", "kiosk", "csc"))
        )
        if not is_center:
            return False, None

        if any(k in lower for k in ("aadhaar", "aadhar", "uidai")):
            return True, "aadhaar"
        if any(k in lower for k in ("passport", "psk", "popsk")):
            return True, "passport"
        if any(k in lower for k in ("esevai", "e-sevai", "eseva", "e-seva", "meeseva")):
            return True, "eseva"
        if any(k in lower for k in ("csc", "common service")):
            return True, "csc"
        if "taluk" in lower:
            return True, "taluk"
        return True, None

    @staticmethod
    def _extract_location_hint(text: str) -> Optional[str]:
        pin_match = re.search(r"\b([1-9]\d{5})\b", text or "")
        if pin_match:
            return pin_match.group(1)

        prep_match = re.search(
            r"\b(?:in|at|near|around|for)\s+([A-Za-z0-9][A-Za-z0-9\s,\-]{1,50})",
            text or "",
            re.IGNORECASE,
        )
        if prep_match:
            candidate = prep_match.group(1).strip(" .?!,")
            filtered_tokens = [
                tok
                for tok in re.split(r"[\s,]+", candidate)
                if tok and tok.lower() not in _GENERIC_LOCATION_WORDS
            ]
            if filtered_tokens:
                return " ".join(filtered_tokens[:4])
        return None

    async def _query_database_context(
        self,
        user_query: str,
        resolved_centers: Optional[List[CenterResponse]] = None,
        skip_center_lookup: bool = False,
    ) -> Dict[str, Any]:
        """Retrieve relevant services, documents, and verified centers for grounding."""
        raw_tokens = [
            t for t in re.split(r"\W+", user_query.lower())
            if len(t) > 2 and t not in _STOPWORDS
        ]
        # Also run full phrase if short or non-ASCII script
        search_terms = raw_tokens[:6]
        if not search_terms and user_query.strip():
            search_terms = [user_query.strip()[:64].lower()]

        if not search_terms and not resolved_centers:
            return {"services": [], "documents": [], "centers": []}

        services = await self.service_repo.search(queries=search_terms, limit=20) if search_terms else []
        docs = await self.doc_repo.get_all(queries=search_terms, limit=20) if search_terms else []

        def _score_text(primary: str, secondary: str = "") -> int:
            p = primary.lower()
            s = secondary.lower()
            return sum((2 if term in p else 0) + (1 if term in s else 0) for term in search_terms)

        ranked_services = sorted(
            services,
            key=lambda s: _score_text(
                s.title, f"{s.code} {s.short_description} {s.full_description}"
            ),
            reverse=True,
        )[:5]

        ranked_docs = sorted(
            docs,
            key=lambda d: _score_text(d.name, f"{d.description} {d.instructions}"),
            reverse=True,
        )[:5]

        centers_payload: List[Dict[str, Any]] = []
        if resolved_centers is not None:
            for c in resolved_centers[:6]:
                centers_payload.append(
                    {
                        "id": c.id,
                        "name": c.name,
                        "type": c.type,
                        "address": c.address,
                        "city": c.city,
                        "state": c.state,
                        "pincode": c.pincode,
                        "distance_km": c.distance_km,
                        "opening_hours": c.opening_hours,
                        "working_days": c.working_days,
                        "phone": c.phone,
                        "email": c.email,
                        "services_offered": c.services_offered or [],
                    }
                )
        elif not skip_center_lookup:
            specific_terms = [t for t in search_terms if t not in _GENERIC_LOCATION_WORDS]
            if specific_terms:
                centers = await self.center_repo.get_all(queries=specific_terms, limit=10)
                for c in centers[:4]:
                    geo_text = f"{c.city} {c.state} {c.address} {c.pincode} {c.name}".lower()
                    if any(t in geo_text for t in specific_terms):
                        centers_payload.append(
                            {
                                "id": c.id,
                                "name": c.name,
                                "type": c.type,
                                "address": c.address,
                                "city": c.city,
                                "state": c.state,
                                "pincode": c.pincode,
                                "distance_km": None,
                                "opening_hours": c.opening_hours,
                                "working_days": c.working_days,
                                "phone": c.phone,
                                "email": c.email,
                                "services_offered": c.services_offered or [],
                            }
                        )

        return {
            "services": [
                {
                    "id": s.id,
                    "title": s.title,
                    "category": s.category,
                    "eligibility": s.eligibility or [],
                    "required_documents": s.required_documents or [],
                    "steps": [f"{st.step_number}. {st.title}: {st.description}" for st in (s.steps or [])],
                    "fee": s.fee,
                    "processing_time": s.processing_time,
                    "portal": s.official_portal_url,
                    "portal_name": s.official_portal_name,
                }
                for s in ranked_services
            ],
            "documents": [
                {
                    "id": d.id,
                    "name": d.name,
                    "category": d.category,
                    "acceptable_proofs": d.acceptable_proofs or [],
                    "instructions": d.instructions,
                }
                for d in ranked_docs
            ],
            "centers": centers_payload,
        }

    def _build_grounded_system_prompt(self, language: str, db_context: Dict[str, Any]) -> str:
        system_prompt = (
            "You are the official AI Civic Assistant for the Indian e-Governance Assistance System.\n"
            f"Respond strictly in language '{language}' (en=English, ta=Tamil, te=Telugu, hi=Hindi).\n"
            "Ground your answer strictly in the VERIFIED DATABASE INFORMATION provided below. "
            "Do not invent government schemes, eligibility rules, statutory fees, processing times, service centers, distances, operating hours, phone numbers, or unofficial URLs. "
            "When service centers are listed, present ONLY those verified centers in their exact sorted order and clearly preserve their address, city/state, distance (when computed), operating hours (only if verified), available services, and contact details (only if available). "
            "When putting multiple links in Markdown, place each link on its own bullet or line so links never concatenate. "
            "If the verified database context does not contain reliable information to answer the user's request, "
            "state that clearly and advise checking https://services.india.gov.in or the official Services Directory."
        )

        sections = ["VERIFIED DATABASE INFORMATION:"]
        if not db_context["services"] and not db_context["documents"] and not db_context["centers"]:
            sections.append("No matching service, document, or center records were retrieved for this query.")

        for idx, svc in enumerate(db_context["services"], 1):
            sections.append(
                f"{idx}. Service: {svc['title']} ({svc['category']})\n"
                f"   Portal: {svc['portal_name']} ({svc['portal']})\n"
                f"   Fee: {svc['fee']} | Processing: {svc['processing_time']}\n"
                f"   Eligibility: {'; '.join(svc['eligibility'])}\n"
                f"   Required Docs: {', '.join(svc['required_documents'])}\n"
                f"   Steps: {' | '.join(svc['steps'][:5])}"
            )
        for doc in db_context["documents"]:
            sections.append(
                f"Document: {doc['name']} ({doc['category']}) — Proofs: {', '.join(doc['acceptable_proofs'])} "
                f"| Instructions: {doc['instructions']}"
            )
        for ctr in db_context["centers"]:
            dist_part = f"Distance: {ctr['distance_km']} km | " if ctr.get("distance_km") is not None else ""
            hours_part = (
                f"Hours: {ctr['opening_hours']}"
                + (f" ({ctr['working_days']})" if ctr.get("working_days") else "")
                if ctr.get("opening_hours")
                else "Hours: Not verified"
            )
            contact_parts = []
            if ctr.get("phone"):
                contact_parts.append(f"Phone: {ctr['phone']}")
            if ctr.get("email"):
                contact_parts.append(f"Email: {ctr['email']}")
            contact_str = " | ".join(contact_parts) if contact_parts else "Contact: Not listed"
            services_str = ", ".join(ctr.get("services_offered") or []) or "See counter"
            sections.append(
                f"Center: {ctr['name']} ({ctr['type'].upper()}) — {dist_part}"
                f"Address: {ctr.get('address')}, {ctr['city']}, {ctr['state']} - {ctr.get('pincode')} | "
                f"{hours_part} | {contact_str} | Services: {services_str}"
            )

        return system_prompt + "\n\n" + "\n".join(sections)

    @staticmethod
    def _format_centers_answer(
        centers: List[CenterResponse],
        language: str,
        *,
        location_status: str,
        radius_km: float,
        location_query: Optional[str] = None,
    ) -> str:
        if location_status == "location_required":
            return (
                "### Share Your Location to Find Nearby Service Centers\n\n"
                "To show verified government service centers closest to you, please grant browser location permission "
                "or enter your **city, district, or 6-digit PIN code** below (for example: *Chennai*, *Tiruvarur*, *600017*, *Hyderabad*, or *Bengaluru*)."
            )

        if location_status == "coordinates_no_nearby":
            return (
                f"### No Verified Service Centers Found Within {int(radius_km)} km\n\n"
                "There are currently no verified government service centers recorded in the database within this radius of your coordinates. "
                "Try entering your city, district, or PIN code below, or open the interactive **Find Centers** directory."
            )

        if location_status == "manual_query_no_match":
            target = location_query or "that location"
            return (
                f"### No Verified Service Centers Found for \"{target}\"\n\n"
                "No active verified government service centers matched that city, district, or PIN code in our database. "
                "Please check the spelling, try a nearby major town/district, or open the **Find Centers** map."
            )

        lines = ["### Verified Nearest Government Service Centers\n"]
        for idx, ctr in enumerate(centers[:6], 1):
            dist_badge = f" — **{ctr.distance_km} km away**" if ctr.distance_km is not None else ""
            lines.append(f"{idx}. **{ctr.name}** (`{ctr.type.upper()}`){dist_badge}")
            lines.append(f"   - **Address**: {ctr.address}, {ctr.city}, {ctr.state} - {ctr.pincode}")
            if ctr.opening_hours:
                days = f" ({ctr.working_days})" if ctr.working_days else ""
                lines.append(f"   - **Operating Hours**: {ctr.opening_hours}{days}")
            else:
                lines.append("   - **Operating Hours**: Not verified in database")
            if ctr.services_offered:
                lines.append(f"   - **Services**: {', '.join(ctr.services_offered)}")
            contact_bits = [bit for bit in (ctr.phone, ctr.email) if bit]
            if contact_bits:
                lines.append(f"   - **Contact**: {' | '.join(contact_bits)}")
            lines.append("")

        return "\n".join(lines).strip()

    def _format_db_fallback_answer(self, db_context: Dict[str, Any], language: str) -> Optional[Dict[str, Any]]:
        services = db_context.get("services") or []
        if not services:
            return None
        svc = services[0]
        docs_list = "\n".join(f"- {d}" for d in svc["required_documents"]) or "- Refer to official portal"
        steps_list = "\n".join(svc["steps"][:5]) or "1. Visit the official government portal."
        answer = (
            f"### {svc['title']}\n\n"
            f"- **Official Portal**: {svc['portal_name']} ({svc['portal']})\n"
            f"- **Statutory Fee**: {svc['fee']}\n"
            f"- **Processing Time**: {svc['processing_time']}\n\n"
            f"**Required Documents:**\n{docs_list}\n\n"
            f"**Application Steps:**\n{steps_list}"
        )
        return {
            "answer": answer,
            "source": svc["portal_name"],
            "sources": [{"title": svc["title"], "url": svc["portal"], "portal": svc["portal_name"]}],
            "suggested_actions": [
                SuggestedAction(label=f"View {svc['title']}", action=f"/services/{svc['id']}"),
                SuggestedAction(label="Official Portal", link=svc["portal"]),
            ],
        }

    async def process_chat(
        self,
        request: ChatbotMessageRequest,
        current_user: Optional[User] = None,
        header_session_id: Optional[str] = None,
    ) -> ChatbotMessageResponse:
        user_text = (request.message or request.query or "").strip()
        language = request.language or "en"
        disclaimer = LANGUAGE_DISCLAIMERS.get(language, LANGUAGE_DISCLAIMERS["en"])

        raw_session_id = request.session_id or header_session_id
        if current_user is None and not raw_session_id and not request.conversation_id:
            raw_session_id = f"sess_{secrets.token_urlsafe(24)}"
        guest_session_hash = hash_token_value(raw_session_id) if (current_user is None and raw_session_id) else None

        conv = await self.chat_repo.get_or_create_conversation(
            conversation_id=request.conversation_id,
            user_id=current_user.id if current_user else None,
            guest_session_hash=guest_session_hash,
            language=language,
        )

        # Fetch prior history BEFORE adding current user turn to avoid duplicating prompt in LLM call
        prior_history = await self.chat_repo.get_conversation_messages(conv.id, limit=6)

        await self.chat_repo.add_message(
            conversation_id=conv.id,
            sender="user",
            content=user_text,
            language=language,
        )

        is_center_query, requested_center_type = self._extract_center_intent(user_text)
        has_coords = request.latitude is not None and request.longitude is not None
        explicit_location = (request.location_query or "").strip() or (
            self._extract_location_hint(user_text) if is_center_query else None
        )

        nearby_centers: List[CenterResponse] = []
        location_status: Optional[str] = None

        if has_coords:
            nearby_centers = await self.center_service.get_nearby_centers(
                latitude=float(request.latitude),
                longitude=float(request.longitude),
                radius_km=float(request.radius_km),
                center_type=requested_center_type,
            )
            location_status = (
                "coordinates_matched" if nearby_centers else "coordinates_no_nearby"
            )
        elif explicit_location and (is_center_query or bool(request.location_query)):
            nearby_centers = await self.center_service.search_by_location_text(
                explicit_location, center_type=requested_center_type, limit=8
            )
            location_status = (
                "manual_query_matched" if nearby_centers else "manual_query_no_match"
            )
        elif is_center_query:
            location_status = "location_required"

        db_context = await self._query_database_context(
            user_text,
            resolved_centers=nearby_centers if (has_coords or is_center_query) else None,
            skip_center_lookup=not (has_coords or is_center_query),
        )

        answer: str
        sources: List[Any] = []
        suggested_actions: List[SuggestedAction] = []
        source_label: Optional[str] = None
        provider_used: Optional[str] = None
        key_slot_used: Optional[str] = None
        model_used: Optional[str] = None
        fallback_used = False

        if location_status in ("location_required", "coordinates_no_nearby", "manual_query_no_match"):
            provider_used = "verified_center_locator"
            answer = self._format_centers_answer(
                [],
                language,
                location_status=location_status,
                radius_km=float(request.radius_km),
                location_query=explicit_location,
            )
            source_label = "Digital India Service Center Registry"
            sources = [{"title": source_label, "url": "https://services.india.gov.in"}]
            suggested_actions = [
                SuggestedAction(label="Open Interactive Centers Map", action="/centers"),
            ]
        elif ai_provider_manager.has_configured_provider():
            system_prompt = self._build_grounded_system_prompt(language, db_context)
            try:
                ai_result: AICompletionResult = await ai_provider_manager.generate_grounded_reply(
                    system_prompt=system_prompt,
                    prior_history=prior_history,
                    user_query=user_text,
                )
            except AINonRetryableRequestError as exc:
                await self.db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="AI guidance request could not be processed. Please rephrase your question cleanly.",
                ) from exc
            except AIAllProvidersFailedError as exc:
                await self.db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=(
                        "AI assistance service (Gemini API keys) is temporarily unavailable. "
                        "Please browse the verified Services Directory or try again shortly."
                    ),
                ) from exc

            answer = ai_result.content
            provider_used = ai_result.provider
            key_slot_used = ai_result.key_slot
            model_used = ai_result.model
            fallback_used = ai_result.fallback_used

            for item in db_context["services"]:
                sources.append({
                    "title": item["title"],
                    "url": item["portal"],
                    "portal": item["portal_name"],
                })
                suggested_actions.append(
                    SuggestedAction(label=f"View {item['title']}", action=f"/services/{item['id']}")
                )
            if nearby_centers:
                suggested_actions.append(
                    SuggestedAction(label="Open Interactive Centers Map", action="/centers")
                )
                for ctr in nearby_centers[:3]:
                    sources.append(
                        {
                            "title": ctr.name,
                            "url": f"https://www.google.com/maps/dir/?api=1&destination={ctr.lat},{ctr.lng}",
                            "portal": f"{ctr.city}, {ctr.state}",
                        }
                    )
            if not sources:
                sources = [{"title": "Digital India Services Directory", "url": "https://services.india.gov.in"}]
                suggested_actions = [
                    SuggestedAction(label="Browse Services Directory", action="/services"),
                ]
            source_label = (
                db_context["services"][0]["portal_name"]
                if db_context["services"]
                else (
                    nearby_centers[0].name
                    if nearby_centers
                    else "Digital India e-Gov Portal"
                )
            )
        elif location_status in ("coordinates_matched", "manual_query_matched") and nearby_centers:
            provider_used = "verified_center_locator"
            answer = self._format_centers_answer(
                nearby_centers,
                language,
                location_status=location_status,
                radius_km=float(request.radius_km),
                location_query=explicit_location,
            )
            source_label = "Digital India Service Center Registry"
            sources = [
                {
                    "title": ctr.name,
                    "url": f"https://www.google.com/maps/dir/?api=1&destination={ctr.lat},{ctr.lng}",
                    "portal": f"{ctr.city}, {ctr.state}",
                }
                for ctr in nearby_centers[:4]
            ]
            suggested_actions = [
                SuggestedAction(label="Open Interactive Centers Map", action="/centers"),
            ]
        else:
            provider_used = "verified_knowledge_base"
            topic_key = self._detect_topic(user_text)
            if topic_key and topic_key in VERIFIED_KNOWLEDGE_BASE:
                lang_data = VERIFIED_KNOWLEDGE_BASE[topic_key].get(
                    language, VERIFIED_KNOWLEDGE_BASE[topic_key]["en"]
                )
                answer = lang_data["answer"]
                source_label = lang_data["source"]
                sources = [{"title": source_label, "url": lang_data.get("portal_url", "https://services.india.gov.in")}]
                suggested_actions = [
                    SuggestedAction(label=sa["label"], link=sa.get("link"), action=sa.get("action"))
                    for sa in lang_data.get("suggested_actions", [])
                ]
            else:
                db_match = self._format_db_fallback_answer(db_context, language)
                if db_match:
                    answer = db_match["answer"]
                    source_label = db_match["source"]
                    sources = db_match["sources"]
                    suggested_actions = db_match["suggested_actions"]
                else:
                    answer = UNMATCHED_RESPONSES.get(language, UNMATCHED_RESPONSES["en"])
                    source_label = "Digital India Services Directory"
                    sources = [{"title": source_label, "url": "https://services.india.gov.in"}]
                    suggested_actions = [
                        SuggestedAction(label="Browse Services Directory", action="/services"),
                        SuggestedAction(label="Find Nearby Centers", action="/centers"),
                    ]

        await self.chat_repo.add_message(
            conversation_id=conv.id,
            sender="assistant",
            content=answer,
            language=language,
            sources=sources,
            suggested_actions=[sa.model_dump() for sa in suggested_actions],
            disclaimer=disclaimer,
        )
        await self.db.commit()

        return ChatbotMessageResponse(
            answer=answer,
            language=language,
            sources=sources,
            disclaimer=disclaimer,
            conversation_id=conv.id,
            session_id=raw_session_id if current_user is None else None,
            suggested_actions=suggested_actions,
            nearby_centers=nearby_centers,
            location_status=location_status,
            source=source_label,
            provider_used=provider_used,
            key_slot_used=key_slot_used,
            model_used=model_used,
            fallback_used=fallback_used,
        )

    async def list_conversations(self, current_user: User) -> List[ChatConversationDetail]:
        convs = await self.chat_repo.list_user_conversations(current_user.id)
        return [
            ChatConversationDetail(
                id=c.id,
                language=c.language,
                created_at=c.created_at,
                updated_at=c.updated_at,
                messages=[
                    ChatMessageItem(
                        id=m.id,
                        sender=m.sender,
                        content=m.content,
                        language=m.language,
                        sources=m.sources or [],
                        suggested_actions=[SuggestedAction(**sa) for sa in (m.suggested_actions or [])],
                        disclaimer=m.disclaimer,
                        created_at=m.created_at,
                    )
                    for m in (c.messages or [])
                ],
            )
            for c in convs
        ]

    async def get_conversation(
        self,
        conversation_id: str,
        current_user: Optional[User] = None,
        raw_session_id: Optional[str] = None,
    ) -> ChatConversationDetail:
        guest_hash = hash_token_value(raw_session_id) if (current_user is None and raw_session_id) else None
        conv = await self.chat_repo.get_conversation_for_owner(
            conversation_id=conversation_id,
            user_id=current_user.id if current_user else None,
            guest_session_hash=guest_hash,
        )
        return ChatConversationDetail(
            id=conv.id,
            language=conv.language,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            messages=[
                ChatMessageItem(
                    id=m.id,
                    sender=m.sender,
                    content=m.content,
                    language=m.language,
                    sources=m.sources or [],
                    suggested_actions=[SuggestedAction(**sa) for sa in (m.suggested_actions or [])],
                    disclaimer=m.disclaimer,
                    created_at=m.created_at,
                )
                for m in (conv.messages or [])
            ],
        )

    async def delete_conversation(
        self,
        conversation_id: str,
        current_user: Optional[User] = None,
        raw_session_id: Optional[str] = None,
    ) -> None:
        guest_hash = hash_token_value(raw_session_id) if (current_user is None and raw_session_id) else None
        conv = await self.chat_repo.get_conversation_for_owner(
            conversation_id=conversation_id,
            user_id=current_user.id if current_user else None,
            guest_session_hash=guest_hash,
        )
        await self.chat_repo.delete_conversation(conv)
        await self.db.commit()
