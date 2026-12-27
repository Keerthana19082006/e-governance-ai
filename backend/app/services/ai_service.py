import re
from typing import Any, Dict, List, Optional
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.logging import logger
from app.models.user import User
from app.repositories.chat_repository import ChatRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.service_repository import ServiceRepository
from app.schemas.chatbot import (
    ChatbotMessageRequest,
    ChatbotMessageResponse,
    SuggestedAction,
)

VERIFIED_KNOWLEDGE_BASE: Dict[str, Dict[str, Dict[str, Any]]] = {
    "pan": {
        "en": {
            "answer": """### 📄 Documents Required for PAN Card (Form 49A)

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

💡 *Tip: If you have an Aadhaar linked with your active mobile number, you can generate an instant e-PAN completely free within 10 minutes!*""",
            "source": "Income Tax Department (Protean NSDL / UTIITSL)",
            "suggested_actions": [
                {"label": "View PAN Card Guide", "action": "/services/pan-card"},
                {"label": "NSDL Official Portal", "link": "https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html"},
            ],
        },
        "ta": {
            "answer": """### 📄 பான் கார்டுக்கு (PAN Card) தேவையான ஆவணங்கள்

புதிய பான் கார்டுக்கு விண்ணப்பிக்க தேவையான முதன்மை ஆவணங்கள்:

1. **அடையாளச் சான்று**:
   - ஆதார் அட்டை (உடனடி சரிபார்ப்பிற்கு சிறந்தது)
   - பாஸ்போர்ட், வாக்காளர் அட்டை அல்லது ஓட்டுநர் உரிமம்

2. **முகவரிச் சான்று**:
   - மின்சாரக் கட்டண ரசீது அல்லது குடிநீர் கட்டண ரசீது (3 மாதங்களுக்குள்)
   - வங்கி கணக்கு புத்தகம் / அறிக்கை
   - ஆதார் அட்டை

3. **பிறந்த தேதி சான்று**:
   - பிறப்புச் சான்றிதழ் அல்லது 10-ஆம் வகுப்பு மதிப்பெண் பட்டியல்

💡 *குறிப்பு: உங்கள் ஆதாருடன் மொபைல் எண் இணைக்கப்பட்டிருந்தால், 10 நிமிடங்களில் இலவச e-PAN பெறலாம்!*""",
            "source": "வருமான வரித்துறை (NSDL / UTIITSL)",
            "suggested_actions": [
                {"label": "பான் கார்டு வழிகாட்டி", "action": "/services/pan-card"},
                {"label": "அதிகாரப்பூர்வ தளம்", "link": "https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html"},
            ],
        },
        "te": {
            "answer": """### 📄 పాన్ కార్డ్ కోసం అవసరమైన పత్రాలు

కొత్త పాన్ కార్డ్ దరఖాస్తుకు అవసరమైన పత్రాలు:

1. **గుర్తింపు రుజువు (POI)**:
   - ఆధార్ కార్డ్ (తక్షణ e-KYC కోసం ఉత్తమం)
   - పాస్‌పోర్ట్, ఓటరు గుర్తింపు కార్డు లేదా డ్రైవింగ్ లైసెన్స్

2. **చిరునామా రుజువు (POA)**:
   - విద్యుత్ బిల్లు లేదా నీటి బిల్లు (3 నెలల లోపు)
   - బ్యాంక్ పాస్‌బుక్ / స్టేట్‌మెంట్
   - ఆధార్ కార్డ్

3. **పుట్టిన తేదీ రుజువు (DOB)**:
   - జనన ధృవీకరణ పత్రం లేదా 10వ తరగతి మార్కుల జాబితా

💡 *చిట్కా: మీ మొబైల్ నంబర్ ఆధార్‌తో లింక్ అయి ఉంటే, మీరు 10 నిమిషాల్లో ఉచితంగా e-PAN పొందవచ్చు!*""",
            "source": "ఆదాయపు పన్ను శాఖ (NSDL)",
            "suggested_actions": [
                {"label": "పాన్ కార్డ్ వివరాలు", "action": "/services/pan-card"},
            ],
        },
        "hi": {
            "answer": """### 📄 पैन कार्ड (PAN Card) हेतु आवश्यक दस्तावेज़

नए पैन कार्ड के आवेदन के लिए निम्नलिखित दस्तावेजों की आवश्यकता होती है:

1. **पहचान का प्रमाण**:
   - आधार कार्ड (त्वरित पेपरलेस ई-केवाईसी हेतु सर्वोत्तम)
   - पासपोर्ट, मतदाता पहचान पत्र या ड्राइविंग लाइसेंस

2. **पते का प्रमाण**:
   - बिजली या पानी का बिल (3 माह से अधिक पुराना न हो)
   - बैंक पासबुक या बैंक स्टेटमेंट
   - आधार कार्ड

3. **जन्म तिथि का प्रमाण**:
   - जन्म प्रमाण पत्र या 10वीं की अंकतालिका (मार्कशीट)

💡 *सलाह: यदि आपका मोबाइल नंबर आधार से लिंक है, तो आप 10 मिनट में तत्काल निःशुल्क e-PAN प्राप्त कर सकते हैं!*""",
            "source": "आयकर विभाग (NSDL/UTIITSL)",
            "suggested_actions": [
                {"label": "पैन कार्ड गाइड देखें", "action": "/services/pan-card"},
                {"label": "आधिकारिक पोर्टल", "link": "https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html"},
            ],
        },
    },
    "aadhaar": {
        "en": {
            "answer": """### 🆔 How to Update Aadhaar Card Address & Details

You can update your Aadhaar address online, while mobile number and biometrics require an in-person visit:

1. **Online Address Update**:
   - Visit **myAadhaar.uidai.gov.in** and log in via Aadhaar OTP.
   - Select **'Update Address in Aadhaar'**.
   - Upload any valid address proof (Utility bill, Bank statement, Rent agreement, or Passport).
   - Pay the statutory fee of **₹50**. Note down the **URN** (Update Request Number).
   - Processing time: 5 to 15 days.

2. **Mobile Number / Biometric Update**:
   - Mandatory in-person visit to an authorized **Aadhaar Seva Kendra (ASK)**.
   - No documents needed for mobile update, only biometric fingerprint/iris scan!
   - Statutory fee: ₹50 for demographic, ₹100 for biometric.""",
            "source": "Unique Identification Authority of India (UIDAI)",
            "suggested_actions": [
                {"label": "Aadhaar Details Guide", "action": "/services/aadhaar-update"},
                {"label": "Find Nearby Aadhaar Centers", "action": "/centers"},
                {"label": "myAadhaar Official Portal", "link": "https://myaadhaar.uidai.gov.in/"},
            ],
        },
        "ta": {
            "answer": """### 🆔 ஆதார் முகவரி மற்றும் விவரங்களை எவ்வாறு மாற்றுவது?

1. **இணையவழி முகவரி மாற்றம்**:
   - **myAadhaar.uidai.gov.in** தளத்திற்கு சென்று OTP மூலம் உள்நுழையவும்.
   - 'Update Address' என்பதைத் தேர்ந்தெடுத்து புதிய முகவரியை உள்ளிடவும்.
   - மின் கட்டணம், வங்கி புத்தகம் அல்லது வாடகை ஒப்பந்தத்தை பதிவேற்றவும்.
   - அரசு கட்டணம் ₹50 செலுத்தவும். URN எண்ணை குறித்துக் கொள்ளவும்.

2. **மொபைல் எண் / கைரேகை மாற்றம்**:
   - இதற்கு அருகிலுள்ள **ஆதார் சேவை மையத்திற்கு** நேரில் செல்ல வேண்டும்.
   - மொபைல் எண் மாற்ற எந்த ஆவணமும் தேவையில்லை; கைரேகை பதிவு போதுமானது!""",
            "source": "இந்திய தனித்துவ அடையாள ஆணையம் (UIDAI)",
            "suggested_actions": [
                {"label": "ஆதார் வழிகாட்டி", "action": "/services/aadhaar-update"},
                {"label": "அருகிலுள்ள மையம்", "action": "/centers"},
            ],
        },
        "te": {
            "answer": """### 🆔 ఆధార్ చిరునామా & వివరాలను ఎలా అప్‌డేట్ చేయాలి?

1. **ఆన్‌లైన్ చిరునామా అప్‌డేట్**:
   - **myAadhaar.uidai.gov.in** వెబ్‌సైట్‌ను సందర్శించి OTP ద్వారా లాగిన్ అవ్వండి.
   - 'Update Address' ఎంచుకుని అవసరమైన పత్రాన్ని (విద్యుత్ బిల్లు లేదా బ్యాంక్ పాస్‌బుక్) అప్‌లోడ్ చేయండి.
   - ₹50 ఫీజు చెల్లించండి. URN నంబర్ ద్వారా స్టేటస్ ట్రాక్ చేయవచ్చు.

2. **మొబైల్ నంబర్ మరియు బయోమెట్రిక్ మార్పు**:
   - సమీపంలోని ఆధార్ సేవా కేంద్రానికి వ్యక్తిగతంగా వెళ్లాలి. ఎలాంటి పత్రాలు అవసరం లేదు.""",
            "source": "UIDAI అధికారిక పోర్టల్",
            "suggested_actions": [
                {"label": "ఆధార్ సేవా కేంద్రాలు", "action": "/centers"},
            ],
        },
        "hi": {
            "answer": """### 🆔 आधार कार्ड में पता और विवरण कैसे अपडेट करें?

1. **ऑनलाइन पता सुधार**:
   - **myAadhaar.uidai.gov.in** पर जाएं और आधार OTP से लॉगिन करें।
   - **'Update Address'** विकल्प चुनें और वैध निवास प्रमाण पत्र अपलोड करें।
   - ₹50 का शुल्क भुगतान करें और **URN** नोट करें।
   - 5 से 15 दिनों में पता अपडेट हो जाता है।

2. **मोबाइल नंबर एवं बायोमेट्रिक बदलाव**:
   - इसके लिए निकटतम **आधार सेवा केंद्र (ASK)** पर व्यक्तिगत रूप से जाना अनिवार्य है। मोबाइल नंबर अपडेट के लिए किसी दस्तावेज़ की आवश्यकता नहीं है।""",
            "source": "भारतीय विशिष्ट पहचान प्राधिकरण (UIDAI)",
            "suggested_actions": [
                {"label": "आधार विवरण देखें", "action": "/services/aadhaar-update"},
                {"label": "नजदीकी आधार केंद्र खोजें", "action": "/centers"},
            ],
        },
    },
    "voter": {
        "en": {
            "answer": """### 🗳️ How to Apply for Voter ID (EPIC)

Any Indian citizen aged 18 or above can register on the National Voters' Service Portal:

1. **Portal**: Visit **voters.eci.gov.in** or use the *Voter Helpline App*.
2. **Form**: Fill **Form 6** for a new voter registration (or **Form 8** for shifting/corrections).
3. **Required Uploads**:
   - Recent passport-size photograph.
   - Proof of Age (Aadhaar, Birth Certificate, 10th marksheet).
   - Proof of Residence (Utility bill, Ration card, Bank passbook).
4. **Verification**: A local Booth Level Officer (BLO) will physically inspect your residence.
5. **Card Delivery**: Once approved, your personalized PVC Voter ID is sent via Speed Post, and you can download digital e-EPIC immediately.
6. **Fee**: 100% Free of charge!""",
            "source": "Election Commission of India (ECI)",
            "suggested_actions": [
                {"label": "View Voter ID Guide", "action": "/services/voter-id"},
                {"label": "ECI Voters Portal", "link": "https://voters.eci.gov.in/"},
            ],
        },
        "ta": {
            "answer": """### 🗳️ வாக்காளர் அடையாள அட்டைக்கு (Voter ID) எவ்வாறு விண்ணப்பிப்பது?

18 வயது நிரம்பிய எந்தவொரு இந்தியக் குடிமகனும் இலவசமாக விண்ணப்பிக்கலாம்:

1. **இணையதளம்**: **voters.eci.gov.in** தளத்திற்குச் செல்லவும்.
2. **படிவம் 6 (Form 6)** பூர்த்தி செய்து புகைப்படத்தை பதிவேற்றவும்.
3. **தேவையான ஆவணங்கள்**: வயது சான்று (ஆதார் / பிறப்புச் சான்றிதழ்) மற்றும் முகவரி சான்று.
4. கிராம/நகர நிலை அதிகாரி (BLO) சரிபார்த்த பின் உங்கள் வீட்டிற்கே புதிய வாக்காளர் அட்டை தபாலில் வரும்.
5. **கட்டணம்**: முற்றிலும் இலவசம்!""",
            "source": "இந்திய தேர்தல் ஆணையம் (ECI)",
            "suggested_actions": [
                {"label": "வாக்காளர் சேவை வழிகாட்டி", "action": "/services/voter-id"},
            ],
        },
        "te": {
            "answer": """### 🗳️ ఓటరు గుర్తింపు కార్డు (Voter ID) దరఖాస్తు విధానం

18 సంవత్సరాలు నిండిన ప్రతి పౌరుడు ఉచితంగా దరఖాస్తు చేసుకోవచ్చు:
1. **voters.eci.gov.in** పోర్టల్ ద్వారా **Form 6** పూరించండి.
2. ఫోటో, పుట్టిన తేదీ మరియు నివాస ధృవీకరణ పత్రాలను జతచేయండి.
3. BLO క్షేత్రస్థాయి విచారణ అనంతరం స్పీడ్ పోస్ట్ ద్వారా ఉచితంగా PVC ఓటరు కార్డ్ వస్తుంది.""",
            "source": "భారత ఎన్నికల సంఘం (ECI)",
            "suggested_actions": [{"label": "ఓటర్ ఐడి వివరాలు", "action": "/services/voter-id"}],
        },
        "hi": {
            "answer": """### 🗳️ मतदाता पहचान पत्र (Voter ID) हेतु आवेदन कैसे करें?

18 वर्ष या उससे अधिक आयु का कोई भी भारतीय नागरिक निशुल्क आवेदन कर सकता है:
1. **पोर्टल**: **voters.eci.gov.in** पर जाएं।
2. नए मतदाता हेतु **प्रारूप 6 (Form 6)** भरें।
3. रंगीन फोटो, आयु प्रमाण (आधार/जन्म प्रमाण पत्र) और निवास प्रमाण अपलोड करें।
4. बीएलओ (BLO) द्वारा सत्यापन के पश्चात स्पीड पोस्ट से निशुल्क वोटर कार्ड घर भेजा जाता है।""",
            "source": "भारत निर्वाचन आयोग (ECI)",
            "suggested_actions": [
                {"label": "वोटर आईडी गाइड", "action": "/services/voter-id"},
                {"label": "ECI पोर्टल", "link": "https://voters.eci.gov.in/"},
            ],
        },
    },
    "passport": {
        "en": {
            "answer": """### 🛂 Indian Passport Application Procedure & Fees

Passports are processed under the Ministry of External Affairs:

1. **Online Form**: Register on **passportindia.gov.in** and fill the online application.
2. **Standard Fees**:
   - Fresh 36-page booklet (10-year validity): **₹1,500**
   - 60-page jumbo booklet: **₹2,000**
   - Tatkaal fast-track scheme: Additional **₹2,000**
3. **Appointment**: Pay fee online and schedule slot at your nearest **Passport Seva Kendra (PSK)** or Post Office PSK.
4. **Mandatory Documents**:
   - Proof of Present Address (Aadhaar, Bank Passbook, or Utility bill).
   - Proof of Date of Birth (Birth certificate, 10th marksheet, or Aadhaar).
   - Non-ECR proof (Matriculation certificate / Degree) for hassle-free international travel.
5. **Physical Visit**: Bring original documents for biometric capture & photo at the PSK.""",
            "source": "Ministry of External Affairs (Passport Seva)",
            "suggested_actions": [
                {"label": "View Passport Guide", "action": "/services/passport"},
                {"label": "Passport Seva Portal", "link": "https://www.passportindia.gov.in/"},
            ],
        },
        "ta": {
            "answer": """### 🛂 இந்திய பாஸ்போர்ட் விண்ணப்பம் மற்றும் கட்டண விவரங்கள்

1. **இணையதள பதிவு**: **passportindia.gov.in** தளத்தில் பதிவு செய்து விண்ணப்பத்தை நிரப்பவும்.
2. **கட்டணம்**: சாதாரண பாஸ்போர்ட் (36 பக்கங்கள்): **₹1,500** | தட்கல்: கூடுதல் **₹2,000**.
3. **தேவையான ஆவணங்கள்**: ஆதார் அட்டை, 10-ஆம் வகுப்பு சான்றிதழ் (Non-ECR), முகவரி சான்று.
4. அருகிலுள்ள **பாஸ்போர்ட் சேவை கேந்திராவில் (PSK)** அசல் ஆவணங்களுடன் நேரில் சென்று கைரேகை பதிவு செய்ய வேண்டும்.""",
            "source": "வெளியுறவு அமைச்சகம் (பாஸ்போர்ட் சேவா)",
            "suggested_actions": [{"label": "பாஸ்போர்ட் வழிகாட்டி", "action": "/services/passport"}],
        },
        "te": {
            "answer": """### 🛂 భారత పాస్‌పోర్ట్ దరఖాస్తు & ఫీజు వివరాలు

1. **passportindia.gov.in** లో దరఖాస్తు పూరించి ఆన్‌లైన్‌లో స్లాట్ బుక్ చేసుకోండి.
2. సాధారణ పాస్‌పోర్ట్ ఫీజు: **₹1,500** (36 పేజీలు).
3. అవసరమైన పత్రాలు: ఆధార్ కార్డ్, 10వ తరగతి సర్టిఫికెట్, అడ్రస్ ప్రూఫ్.
4. ఒరిజినల్ పత్రాలతో పాస్‌పోర్ట్ సేవా కేంద్రం (PSK) ను సందర్శించండి.""",
            "source": "విదేశీ వ్యవహారాల మంత్రిత్వ శాఖ",
            "suggested_actions": [{"label": "పాస్‌పోర్ట్ వివరాలు", "action": "/services/passport"}],
        },
        "hi": {
            "answer": """### 🛂 भारतीय पासपोर्ट आवेदन प्रक्रिया एवं शुल्क

1. **आवेदन**: **passportindia.gov.in** पर पंजीकरण कर ऑनलाइन फॉर्म भरें।
2. **शुल्क**: सामान्य पासपोर्ट (36 पृष्ठ, 10 वर्ष): **₹1,500** | तत्काल योजना: अतिरिक्त **₹2,000**।
3. **अनिवार्य दस्तावेज़**: आधार कार्ड, 10वीं की अंकतालिका (Non-ECR हेतु), वर्तमान पते का प्रमाण।
4. ऑनलाइन फीस भुगतान के बाद नजदीकी **पासपोर्ट सेवा केंद्र (PSK)** में मूल दस्तावेजों के साथ जाएं।""",
            "source": "विदेश मंत्रालय (पासपोर्ट सेवा)",
            "suggested_actions": [
                {"label": "पासपोर्ट गाइड देखें", "action": "/services/passport"},
                {"label": "पासपोर्ट सेवा पोर्टल", "link": "https://www.passportindia.gov.in/"},
            ],
        },
    },
    "centers": {
        "en": {
            "answer": """### 📍 Finding Nearby Government Service Centers

You can access government services through certified civic touchpoints across India:

- **Common Service Centres (CSC)**: Deliver central & state welfare services, PAN, Ayushman cards, and utility bill payments.
- **Aadhaar Seva Kendras (ASK)**: Dedicated UIDAI centers for new enrolments, biometric scans, and photo/mobile updates.
- **e-Sevai / Meeseva / Bangalore One**: State e-governance kiosks for revenue certificates (Income, Community, Nativity), land records, and municipal services.
- **Passport Seva Kendras (PSK / POPSK)**: Specialized for passport issuance.

👉 *Check out our interactive locator map to view addresses, phone numbers, working hours, and get turn-by-turn directions!*""",
            "source": "Digital India & State e-Governance Missions",
            "suggested_actions": [
                {"label": "Open Interactive Centers Map", "action": "/centers"},
            ],
        },
        "ta": {
            "answer": """### 📍 அருகிலுள்ள அரசு சேவை மையங்கள்

உங்கள் அருகில் உள்ள அரசு மையங்களை எளிதாக அணுகலாம்:
- **இ-சேவை மையங்கள் (e-Sevai)**: வருமான சான்றிதழ், சாதி சான்றிதழ், பட்டா சிட்டா பெற.
- **ஆதார் சேவை மையங்கள் (ASK)**: புதிய ஆதார் மற்றும் கைரேகை திருத்தங்கள்.
- **பாஸ்போர்ட் கேந்திரா (PSK)**: பாஸ்போர்ட் விண்ணப்ப சரிபார்ப்பு.

வரைபடத்தில் உங்கள் அருகிலுள்ள மையங்களைக் காண எங்கள் 'Find Centers' பக்கத்தைப் பார்க்கவும்!""",
            "source": "தமிழ்நாடு மின்னாளுமை முகமை (TNeGA)",
            "suggested_actions": [{"label": "வரைபடத்தைக் காண்க", "action": "/centers"}],
        },
        "te": {
            "answer": """### 📍 సమీప ప్రభుత్వ సేవా కేంద్రాలు

- **మీసేవ కేంద్రాలు (Meeseva)**: కుల, ఆదాయ ధృవీకరణ పత్రాలు మరియు విద్యుత్ బిల్లుల చెల్లింపు.
- **ఆధార్ సేవా కేంద్రాలు**: ఆధార్ నమోదు మరియు బయోమెట్రిక్ మార్పులు.
- **కామన్ సర్వీస్ సెంటర్లు (CSC)**: అన్ని కేంద్ర ప్రభుత్వ పథకాలు.""",
            "source": "ఇ-గవర్నెన్స్ సర్వీసెస్",
            "suggested_actions": [{"label": "కేంద్రాల మ్యాప్ చూడండి", "action": "/centers"}],
        },
        "hi": {
            "answer": """### 📍 नजदीकी सरकारी सेवा केंद्र खोजें

- **कॉमन सर्विस सेंटर (CSC)**: केंद्र एवं राज्य की सभी डिजिटल योजनाएं।
- **आधार सेवा केंद्र (ASK)**: नया आधार, बायोमेट्रिक व मोबाइल नंबर अपडेट।
- **तहसील / ई-मित्र / ई-डिस्ट्रिक्ट केंद्र**: आय, जाति, मूल निवास प्रमाण पत्र।

नजदीकी केंद्र का पता व फोन नंबर देखने के लिए हमारे मैप टूल का उपयोग करें!""",
            "source": "डिजिटल इंडिया मिशन",
            "suggested_actions": [{"label": "मानचित्र पर केंद्र खोजें", "action": "/centers"}],
        },
    },
}

LANGUAGE_DISCLAIMERS = {
    "en": "Verify current requirements on the official government portal. AI responses provide guidance and are not legally authoritative.",
    "ta": "அதிகாரப்பூர்வ அரசு இணையதளத்தில் தற்போதைய தேவைகளைச் சரிபார்க்கவும். இந்த வழிகாட்டுதல் உதவிக்கு மட்டுமே, சட்டபூர்வமானது அல்ல.",
    "te": "అధికారిక ప్రభుత్వ పోర్టల్‌లో ప్రస్తుత నిబంధనలను ధృవీకరించుకోండి. AI సమాచారం సహాయం కోసం మాత్రమే, చట్టబద్ధమైనది కాదు.",
    "hi": "कृपया आधिकारिक सरकारी पोर्टल पर वर्तमान आवश्यकताओं का सत्यापन करें। यह एआई मार्गदर्शन केवल सहायता हेतु है, कानूनी रूप से बाध्यकारी नहीं।",
}


class AIService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.chat_repo = ChatRepository(db)
        self.service_repo = ServiceRepository(db)
        self.doc_repo = DocumentRepository(db)

    def _detect_topic(self, text: str) -> str:
        lower = text.lower()
        if any(w in lower for w in ["pan", "பான்", "పాన్", "पैन", "tax", "income tax"]):
            return "pan"
        elif any(w in lower for w in ["aadhaar", "aadhar", "uidai", "ஆதார்", "ఆధార్", "आधार", "biometric"]):
            return "aadhaar"
        elif any(w in lower for w in ["voter", "epic", "election", "வாக்காளர்", "ఓటర్", "मतदाता", "वोटर"]):
            return "voter"
        elif any(w in lower for w in ["passport", "psk", "visa", "travel", "பாஸ்போர்ட்", "పాస్‌పోర్ట్", "पासपोर्ट"]):
            return "passport"
        elif any(w in lower for w in ["center", "csc", "esevai", "meeseva", "மையம்", "కేంద్రం", "केंद्र", "kendra"]):
            return "centers"
        return "pan"

    async def _query_database_context(self, user_query: str) -> List[Dict[str, Any]]:
        """Retrieve relevant services and document requirements from DB for RAG grounding."""
        # Simple token matching
        tokens = [t for t in re.split(r"\W+", user_query.lower()) if len(t) > 2]
        matched_services = []
        for t in tokens[:4]:
            results = await self.service_repo.search(query=t, limit=3)
            for s in results:
                if not any(item["id"] == s.id for item in matched_services):
                    matched_services.append({
                        "id": s.id,
                        "title": s.title,
                        "category": s.category,
                        "required_documents": s.required_documents,
                        "eligibility": s.eligibility,
                        "fee": s.fee,
                        "processing_time": s.processing_time,
                        "portal": s.official_portal_url,
                        "portal_name": s.official_portal_name,
                    })

        return matched_services

    async def _call_openai(
        self,
        user_query: str,
        language: str,
        db_context: List[Dict[str, Any]],
        conversation_history: List[Any],
    ) -> Optional[str]:
        if not settings.OPENAI_API_KEY:
            return None

        system_prompt = f"""You are the official AI Civic Assistant for the Government of India e-Governance Assistance System.
Your job is to provide clear, grounded, and accurate civic document and government service guidance.

STRICT RULES:
1. Language: You MUST answer entirely in the citizen's selected language: '{language}' (en=English, ta=Tamil, te=Telugu, hi=Hindi).
2. Grounding: Answer strictly using verified government facts. Never hallucinate or make up government rules, forms, or fees.
3. Official Links: ONLY cite official government domains (*.gov.in, *.nic.in, *.eci.gov.in, *.uidai.gov.in, *.nsdl.com, *.parivahan.gov.in). Never invent fake URLs.
4. Structure: Use clean Markdown with bullet points, bold headers, and numbered steps.
5. Tone: Polite, transparent, helpful, and citizen-friendly.
"""
        context_str = "VERIFIED DATABASE INFORMATION:\n"
        for idx, svc in enumerate(db_context, 1):
            context_str += f"{idx}. Service: {svc['title']}\n"
            context_str += f"   Category: {svc['category']}\n"
            context_str += f"   Official Portal: {svc['portal_name']} ({svc['portal']})\n"
            context_str += f"   Required Documents: {', '.join(svc['required_documents'])}\n"
            context_str += f"   Fee: {svc['fee']}\n"
            context_str += f"   Processing Time: {svc['processing_time']}\n"

        messages = [
            {"role": "system", "content": system_prompt + "\n" + context_str},
        ]

        # Add recent conversation turns
        for m in conversation_history[-4:]:
            role = "user" if m.sender == "user" else "assistant"
            messages.append({"role": role, "content": m.content})

        messages.append({"role": "user", "content": user_query})

        try:
            async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT_SECONDS) as client:
                response = await client.post(
                    f"{settings.OPENAI_BASE_URL.rstrip('/')}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": settings.OPENAI_MODEL,
                        "messages": messages,
                        "temperature": 0.2,
                        "max_tokens": 1000,
                    },
                )
                if response.status_code == 200:
                    data = response.json()
                    return data["choices"][0]["message"]["content"]
                else:
                    logger.warning(f"OpenAI call failed with status {response.status_code}: {response.text}")
                    return None
        except Exception as e:
            logger.warning(f"AI Provider call encountered error or timeout: {e}")
            return None

    async def process_chat(
        self,
        request: ChatbotMessageRequest,
        current_user: Optional[User] = None,
    ) -> ChatbotMessageResponse:
        user_text = (request.message or request.query or "").strip()
        language = request.language or "en"
        disclaimer = LANGUAGE_DISCLAIMERS.get(language, LANGUAGE_DISCLAIMERS["en"])

        # 1. Get or create conversation session
        conv = await self.chat_repo.get_or_create_conversation(
            conversation_id=request.conversation_id,
            user_id=current_user.id if current_user else None,
            language=language,
        )

        # 2. Record User Message
        await self.chat_repo.add_message(
            conversation_id=conv.id,
            sender="user",
            content=user_text,
            language=language,
        )

        # 3. Retrieve DB context
        db_context = await self._query_database_context(user_text)

        # 4. Get conversation history
        history = await self.chat_repo.get_conversation_messages(conv.id, limit=6)

        # 5. Attempt LLM generation
        answer = await self._call_openai(user_text, language, db_context, history)

        sources: List[Any] = []
        suggested_actions: List[SuggestedAction] = []
        source_label: Optional[str] = None

        if answer:
            # LLM answered successfully
            for item in db_context:
                sources.append({
                    "title": item["title"],
                    "url": item["portal"],
                    "portal": item["portal_name"],
                })
                suggested_actions.append(
                    SuggestedAction(
                        label=f"View {item['title']}",
                        action=f"/services/{item['id']}",
                    )
                )
            source_label = db_context[0]["portal_name"] if db_context else "Digital India e-Gov Portal"
        else:
            # Fallback to verified civic engine
            topic_key = self._detect_topic(user_text)
            topic_data = VERIFIED_KNOWLEDGE_BASE.get(topic_key, VERIFIED_KNOWLEDGE_BASE["pan"])
            lang_data = topic_data.get(language, topic_data["en"])

            answer = lang_data["answer"]
            source_label = lang_data["source"]
            sources = [{"title": source_label, "url": "https://services.india.gov.in"}]
            suggested_actions = [
                SuggestedAction(
                    label=sa["label"],
                    link=sa.get("link"),
                    action=sa.get("action"),
                )
                for sa in lang_data.get("suggested_actions", [])
            ]

        # 6. Record Assistant Message in DB
        await self.chat_repo.add_message(
            conversation_id=conv.id,
            sender="assistant",
            content=answer,
            language=language,
            sources=sources,
            suggested_actions=[sa.model_dump() for sa in suggested_actions],
            disclaimer=disclaimer,
        )

        return ChatbotMessageResponse(
            answer=answer,
            language=language,
            sources=sources,
            disclaimer=disclaimer,
            conversation_id=conv.id,
            suggested_actions=suggested_actions,
            source=source_label,
        )
