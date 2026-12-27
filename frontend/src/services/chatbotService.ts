import apiClient from '../api/client';
import { SupportedLanguage } from '../types';

export interface ChatResponse {
  answer: string;
  source?: string;
  suggestedActions?: {
    label: string;
    link?: string;
    action?: string;
  }[];
}

const KNOWLEDGE_BASE: Record<
  string,
  {
    en: ChatResponse;
    ta: ChatResponse;
    te: ChatResponse;
    hi: ChatResponse;
  }
> = {
  pan: {
    en: {
      answer: `### 📄 Documents Required for PAN Card (Form 49A)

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

💡 *Tip: If you have an Aadhaar linked with your active mobile number, you can generate an instant e-PAN completely free within 10 minutes!*`,
      source: 'Income Tax Department (Protean NSDL / UTIITSL)',
      suggestedActions: [
        { label: 'View PAN Card Guide', action: '/services/pan-card' },
        { label: 'NSDL Official Portal', link: 'https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html' },
      ],
    },
    ta: {
      answer: `### 📄 பான் கார்டுக்கு (PAN Card) தேவையான ஆவணங்கள்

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

💡 *குறிப்பு: உங்கள் ஆதாருடன் மொபைல் எண் இணைக்கப்பட்டிருந்தால், 10 நிமிடங்களில் இலவச e-PAN பெறலாம்!*`,
      source: 'வருமான வரித்துறை (NSDL / UTIITSL)',
      suggestedActions: [
        { label: 'பான் கார்டு வழிகாட்டி', action: '/services/pan-card' },
        { label: 'அதிகாரப்பூர்வ தளம்', link: 'https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html' },
      ],
    },
    te: {
      answer: `### 📄 పాన్ కార్డ్ కోసం అవసరమైన పత్రాలు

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

💡 *చిట్కా: మీ మొబైల్ నంబర్ ఆధార్‌తో లింక్ అయి ఉంటే, మీరు 10 నిమిషాల్లో ఉచితంగా e-PAN పొందవచ్చు!*`,
      source: 'ఆదాయపు పన్ను శాఖ (NSDL)',
      suggestedActions: [
        { label: 'పాన్ కార్డ్ వివరాలు', action: '/services/pan-card' },
      ],
    },
    hi: {
      answer: `### 📄 पैन कार्ड (PAN Card) हेतु आवश्यक दस्तावेज़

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

💡 *सलाह: यदि आपका मोबाइल नंबर आधार से लिंक है, तो आप 10 मिनट में तत्काल निःशुल्क e-PAN प्राप्त कर सकते हैं!*`,
      source: 'आयकर विभाग (NSDL/UTIITSL)',
      suggestedActions: [
        { label: 'पैन कार्ड गाइड देखें', action: '/services/pan-card' },
        { label: 'आधिकारिक पोर्टल', link: 'https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html' },
      ],
    },
  },
  aadhaar: {
    en: {
      answer: `### 🆔 How to Update Aadhaar Card Address & Details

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
   - Statutory fee: ₹50 for demographic, ₹100 for biometric.`,
      source: 'Unique Identification Authority of India (UIDAI)',
      suggestedActions: [
        { label: 'Aadhaar Details Guide', action: '/services/aadhaar-update' },
        { label: 'Find Nearby Aadhaar Centers', action: '/centers' },
        { label: 'myAadhaar Official Portal', link: 'https://myaadhaar.uidai.gov.in/' },
      ],
    },
    ta: {
      answer: `### 🆔 ஆதார் முகவரி மற்றும் விவரங்களை எவ்வாறு மாற்றுவது?

1. **இணையவழி முகவரி மாற்றம்**:
   - **myAadhaar.uidai.gov.in** தளத்திற்கு சென்று OTP மூலம் உள்நுழையவும்.
   - 'Update Address' என்பதைத் தேர்ந்தெடுத்து புதிய முகவரியை உள்ளிடவும்.
   - மின் கட்டணம், வங்கி புத்தகம் அல்லது வாடகை ஒப்பந்தத்தை பதிவேற்றவும்.
   - அரசு கட்டணம் ₹50 செலுத்தவும். URN எண்ணை குறித்துக் கொள்ளவும்.

2. **மொபைல் எண் / கைரேகை மாற்றம்**:
   - இதற்கு அருகிலுள்ள **ஆதார் சேவை மையத்திற்கு** நேரில் செல்ல வேண்டும்.
   - மொபைல் எண் மாற்ற எந்த ஆவணமும் தேவையில்லை; கைரேகை பதிவு போதுமானது!`,
      source: 'இந்திய தனித்துவ அடையாள ஆணையம் (UIDAI)',
      suggestedActions: [
        { label: 'ஆதார் வழிகாட்டி', action: '/services/aadhaar-update' },
        { label: 'அருகிலுள்ள மையம்', action: '/centers' },
      ],
    },
    te: {
      answer: `### 🆔 ఆధార్ చిరునామా & వివరాలను ఎలా అప్‌డేట్ చేయాలి?

1. **ఆన్‌లైన్ చిరునామా అప్‌డేట్**:
   - **myAadhaar.uidai.gov.in** వెబ్‌సైట్‌ను సందర్శించి OTP ద్వారా లాగిన్ అవ్వండి.
   - 'Update Address' ఎంచుకుని అవసరమైన పత్రాన్ని (విద్యుత్ బిల్లు లేదా బ్యాంక్ పాస్‌బుక్) అప్‌లోడ్ చేయండి.
   - ₹50 ఫీజు చెల్లించండి. URN నంబర్ ద్వారా స్టేటస్ ట్రాక్ చేయవచ్చు.

2. **మొబైల్ నంబర్ మరియు బయోమెట్రిక్ మార్పు**:
   - సమీపంలోని ఆధార్ సేవా కేంద్రానికి వ్యక్తిగతంగా వెళ్లాలి. ఎలాంటి పత్రాలు అవసరం లేదు.`,
      source: 'UIDAI అధికారిక పోర్టల్',
      suggestedActions: [
        { label: 'ఆధార్ సేవా కేంద్రాలు', action: '/centers' },
      ],
    },
    hi: {
      answer: `### 🆔 आधार कार्ड में पता और विवरण कैसे अपडेट करें?

1. **ऑनलाइन पता सुधार**:
   - **myAadhaar.uidai.gov.in** पर जाएं और आधार OTP से लॉगिन करें।
   - **'Update Address'** विकल्प चुनें और वैध निवास प्रमाण पत्र अपलोड करें।
   - ₹50 का शुल्क भुगतान करें और **URN** नोट करें।
   - 5 से 15 दिनों में पता अपडेट हो जाता है।

2. **मोबाइल नंबर एवं बायोमेट्रिक बदलाव**:
   - इसके लिए निकटतम **आधार सेवा केंद्र (ASK)** पर व्यक्तिगत रूप से जाना अनिवार्य है। मोबाइल नंबर अपडेट के लिए किसी दस्तावेज़ की आवश्यकता नहीं है।`,
      source: 'भारतीय विशिष्ट पहचान प्राधिकरण (UIDAI)',
      suggestedActions: [
        { label: 'आधार विवरण देखें', action: '/services/aadhaar-update' },
        { label: 'नजदीकी आधार केंद्र खोजें', action: '/centers' },
      ],
    },
  },
  voter: {
    en: {
      answer: `### 🗳️ How to Apply for Voter ID (EPIC)

Any Indian citizen aged 18 or above can register on the National Voters' Service Portal:

1. **Portal**: Visit **voters.eci.gov.in** or use the *Voter Helpline App*.
2. **Form**: Fill **Form 6** for a new voter registration (or **Form 8** for shifting/corrections).
3. **Required Uploads**:
   - Recent passport-size photograph.
   - Proof of Age (Aadhaar, Birth Certificate, 10th marksheet).
   - Proof of Residence (Utility bill, Ration card, Bank passbook).
4. **Verification**: A local Booth Level Officer (BLO) will physically inspect your residence.
5. **Card Delivery**: Once approved, your personalized PVC Voter ID is sent via Speed Post, and you can download digital e-EPIC immediately.
6. **Fee**: 100% Free of charge!`,
      source: 'Election Commission of India (ECI)',
      suggestedActions: [
        { label: 'View Voter ID Guide', action: '/services/voter-id' },
        { label: 'ECI Voters Portal', link: 'https://voters.eci.gov.in/' },
      ],
    },
    ta: {
      answer: `### 🗳️ வாக்காளர் அடையாள அட்டைக்கு (Voter ID) எவ்வாறு விண்ணப்பிப்பது?

18 வயது நிரம்பிய எந்தவொரு இந்தியக் குடிமகனும் இலவசமாக விண்ணப்பிக்கலாம்:

1. **இணையதளம்**: **voters.eci.gov.in** தளத்திற்குச் செல்லவும்.
2. **படிவம் 6 (Form 6)** பூர்த்தி செய்து புகைப்படத்தை பதிவேற்றவும்.
3. **தேவையான ஆவணங்கள்**: வயது சான்று (ஆதார் / பிறப்புச் சான்றிதழ்) மற்றும் முகவரி சான்று.
4. கிராம/நகர நிலை அதிகாரி (BLO) சரிபார்த்த பின் உங்கள் வீட்டிற்கே புதிய வாக்காளர் அட்டை தபாலில் வரும்.
5. **கட்டணம்**: முற்றிலும் இலவசம்!`,
      source: 'இந்திய தேர்தல் ஆணையம் (ECI)',
      suggestedActions: [
        { label: 'வாக்காளர் சேவை வழிகாட்டி', action: '/services/voter-id' },
      ],
    },
    te: {
      answer: `### 🗳️ ఓటరు గుర్తింపు కార్డు (Voter ID) దరఖాస్తు విధానం

18 సంవత్సరాలు నిండిన ప్రతి పౌరుడు ఉచితంగా దరఖాస్తు చేసుకోవచ్చు:
1. **voters.eci.gov.in** పోర్టల్ ద్వారా **Form 6** పూరించండి.
2. ఫోటో, పుట్టిన తేదీ మరియు నివాస ధృవీకరణ పత్రాలను జతచేయండి.
3. BLO క్షేత్రస్థాయి విచారణ అనంతరం స్పీడ్ పోస్ట్ ద్వారా ఉచితంగా PVC ఓటరు కార్డ్ వస్తుంది.`,
      source: 'భారత ఎన్నికల సంఘం (ECI)',
      suggestedActions: [{ label: 'ఓటర్ ఐడి వివరాలు', action: '/services/voter-id' }],
    },
    hi: {
      answer: `### 🗳️ मतदाता पहचान पत्र (Voter ID) हेतु आवेदन कैसे करें?

18 वर्ष या उससे अधिक आयु का कोई भी भारतीय नागरिक निशुल्क आवेदन कर सकता है:
1. **पोर्टल**: **voters.eci.gov.in** पर जाएं।
2. नए मतदाता हेतु **प्रारूप 6 (Form 6)** भरें।
3. रंगीन फोटो, आयु प्रमाण (आधार/जन्म प्रमाण पत्र) और निवास प्रमाण अपलोड करें।
4. बीएलओ (BLO) द्वारा सत्यापन के पश्चात स्पीड पोस्ट से निशुल्क वोटर कार्ड घर भेजा जाता है।`,
      source: 'भारत निर्वाचन आयोग (ECI)',
      suggestedActions: [
        { label: 'वोटर आईडी गाइड', action: '/services/voter-id' },
        { label: 'ECI पोर्टल', link: 'https://voters.eci.gov.in/' },
      ],
    },
  },
  passport: {
    en: {
      answer: `### 🛂 Indian Passport Application Procedure & Fees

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
5. **Physical Visit**: Bring original documents for biometric capture & photo at the PSK.`,
      source: 'Ministry of External Affairs (Passport Seva)',
      suggestedActions: [
        { label: 'View Passport Guide', action: '/services/passport' },
        { label: 'Passport Seva Portal', link: 'https://www.passportindia.gov.in/' },
      ],
    },
    ta: {
      answer: `### 🛂 இந்திய பாஸ்போர்ட் விண்ணப்பம் மற்றும் கட்டண விவரங்கள்

1. **இணையதள பதிவு**: **passportindia.gov.in** தளத்தில் பதிவு செய்து விண்ணப்பத்தை நிரப்பவும்.
2. **கட்டணம்**: சாதாரண பாஸ்போர்ட் (36 பக்கங்கள்): **₹1,500** | தட்கல்: கூடுதல் **₹2,000**.
3. **தேவையான ஆவணங்கள்**: ஆதார் அட்டை, 10-ஆம் வகுப்பு சான்றிதழ் (Non-ECR), முகவரி சான்று.
4. அருகிலுள்ள **பாஸ்போர்ட் சேவை கேந்திராவில் (PSK)** அசல் ஆவணங்களுடன் நேரில் சென்று கைரேகை பதிவு செய்ய வேண்டும்.`,
      source: 'வெளியுறவு அமைச்சகம் (பாஸ்போர்ட் சேவா)',
      suggestedActions: [{ label: 'பாஸ்போர்ட் வழிகாட்டி', action: '/services/passport' }],
    },
    te: {
      answer: `### 🛂 భారత పాస్‌పోర్ట్ దరఖాస్తు & ఫీజు వివరాలు

1. **passportindia.gov.in** లో దరఖాస్తు పూరించి ఆన్‌లైన్‌లో స్లాట్ బుక్ చేసుకోండి.
2. సాధారణ పాస్‌పోర్ట్ ఫీజు: **₹1,500** (36 పేజీలు).
3. అవసరమైన పత్రాలు: ఆధార్ కార్డ్, 10వ తరగతి సర్టిఫికెట్, అడ్రస్ ప్రూఫ్.
4. ఒరిజినల్ పత్రాలతో పాస్‌పోర్ట్ సేవా కేంద్రం (PSK) ను సందర్శించండి.`,
      source: 'విదేశీ వ్యవహారాల మంత్రిత్వ శాఖ',
      suggestedActions: [{ label: 'పాస్‌పోర్ట్ వివరాలు', action: '/services/passport' }],
    },
    hi: {
      answer: `### 🛂 भारतीय पासपोर्ट आवेदन प्रक्रिया एवं शुल्क

1. **आवेदन**: **passportindia.gov.in** पर पंजीकरण कर ऑनलाइन फॉर्म भरें।
2. **शुल्क**: सामान्य पासपोर्ट (36 पृष्ठ, 10 वर्ष): **₹1,500** | तत्काल योजना: अतिरिक्त **₹2,000**।
3. **अनिवार्य दस्तावेज़**: आधार कार्ड, 10वीं की अंकतालिका (Non-ECR हेतु), वर्तमान पते का प्रमाण।
4. ऑनलाइन फीस भुगतान के बाद नजदीकी **पासपोर्ट सेवा केंद्र (PSK)** में मूल दस्तावेजों के साथ जाएं।`,
      source: 'विदेश मंत्रालय (पासपोर्ट सेवा)',
      suggestedActions: [
        { label: 'पासपोर्ट गाइड देखें', action: '/services/passport' },
        { label: 'पासपोर्ट सेवा पोर्टल', link: 'https://www.passportindia.gov.in/' },
      ],
    },
  },
  centers: {
    en: {
      answer: `### 📍 Finding Nearby Government Service Centers

You can access government services through certified civic touchpoints across India:

- **Common Service Centres (CSC)**: Deliver central & state welfare services, PAN, Ayushman cards, and utility bill payments.
- **Aadhaar Seva Kendras (ASK)**: Dedicated UIDAI centers for new enrolments, biometric scans, and photo/mobile updates.
- **e-Sevai / Meeseva / Bangalore One**: State e-governance kiosks for revenue certificates (Income, Community, Nativity), land records, and municipal services.
- **Passport Seva Kendras (PSK / POPSK)**: Specialized for passport issuance.

👉 *Check out our interactive locator map to view addresses, phone numbers, working hours, and get turn-by-turn directions!*`,
      source: 'Digital India & State e-Governance Missions',
      suggestedActions: [
        { label: 'Open Interactive Centers Map', action: '/centers' },
      ],
    },
    ta: {
      answer: `### 📍 அருகிலுள்ள அரசு சேவை மையங்கள்

உங்கள் அருகில் உள்ள அரசு மையங்களை எளிதாக அணுகலாம்:
- **இ-சேவை மையங்கள் (e-Sevai)**: வருமான சான்றிதழ், சாதி சான்றிதழ், பட்டா சிட்டா பெற.
- **ஆதார் சேவை மையங்கள் (ASK)**: புதிய ஆதார் மற்றும் கைரேகை திருத்தங்கள்.
- **பாஸ்போர்ட் கேந்திரா (PSK)**: பாஸ்போர்ட் விண்ணப்ப சரிபார்ப்பு.

வரைபடத்தில் உங்கள் அருகிலுள்ள மையங்களைக் காண எங்கள் 'Find Centers' பக்கத்தைப் பார்க்கவும்!`,
      source: 'தமிழ்நாடு மின்னாளுமை முகமை (TNeGA)',
      suggestedActions: [{ label: 'வரைபடத்தைக் காண்க', action: '/centers' }],
    },
    te: {
      answer: `### 📍 సమీప ప్రభుత్వ సేవా కేంద్రాలు

- **మీసేవ కేంద్రాలు (Meeseva)**: కుల, ఆదాయ ధృవీకరణ పత్రాలు మరియు విద్యుత్ బిల్లుల చెల్లింపు.
- **ఆధార్ సేవా కేంద్రాలు**: ఆధార్ నమోదు మరియు బయోమెట్రిక్ మార్పులు.
- **కామన్ సర్వీస్ సెంటర్లు (CSC)**: అన్ని కేంద్ర ప్రభుత్వ పథకాలు.`,
      source: 'ఇ-గవర్నెన్స్ సర్వీసెస్',
      suggestedActions: [{ label: 'కేంద్రాల మ్యాప్ చూడండి', action: '/centers' }],
    },
    hi: {
      answer: `### 📍 नजदीकी सरकारी सेवा केंद्र खोजें

- **कॉमन सर्विस सेंटर (CSC)**: केंद्र एवं राज्य की सभी डिजिटल योजनाएं।
- **आधार सेवा केंद्र (ASK)**: नया आधार, बायोमेट्रिक व मोबाइल नंबर अपडेट।
- **तहसील / ई-मित्र / ई-डिस्ट्रिक्ट केंद्र**: आय, जाति, मूल निवास प्रमाण पत्र।

नजदीकी केंद्र का पता व फोन नंबर देखने के लिए हमारे मैप टूल का उपयोग करें!`,
      source: 'डिजिटल इंडिया मिशन',
      suggestedActions: [{ label: 'मानचित्र पर केंद्र खोजें', action: '/centers' }],
    },
  },
};

export const chatbotService = {
  async askQuestion(question: string, language: SupportedLanguage = 'en'): Promise<ChatResponse> {
    try {
      // First attempt to query live backend API
      const res = await apiClient.post<ChatResponse>('/chatbot/query', {
        query: question,
        language,
      });
      if (res.data && res.data.answer) {
        return res.data;
      }
    } catch {
      // Fallback to intelligent local civic guidance engine
    }

    // Natural Language Matcher
    const lower = question.toLowerCase();
    let topicKey = 'pan';

    if (lower.includes('pan') || lower.includes('பான்') || lower.includes('పాన్') || lower.includes('पैन')) {
      topicKey = 'pan';
    } else if (lower.includes('aadhaar') || lower.includes('aadhar') || lower.includes('ஆதார்') || lower.includes('ఆధార్') || lower.includes('आधार')) {
      topicKey = 'aadhaar';
    } else if (lower.includes('voter') || lower.includes('epic') || lower.includes('வாக்காளர்') || lower.includes('ఓటర్') || lower.includes('मतदाता') || lower.includes('वोटर')) {
      topicKey = 'voter';
    } else if (lower.includes('passport') || lower.includes('பாஸ்போர்ட்') || lower.includes('పాస్‌పోర్ట్') || lower.includes('पासपोर्ट')) {
      topicKey = 'passport';
    } else if (lower.includes('center') || lower.includes('csc') || lower.includes('மையம்') || lower.includes('కేంద్రం') || lower.includes('केंद्र')) {
      topicKey = 'centers';
    }

    const topic = KNOWLEDGE_BASE[topicKey] || KNOWLEDGE_BASE.pan;
    return topic[language] || topic.en;
  },
};

export default chatbotService;
