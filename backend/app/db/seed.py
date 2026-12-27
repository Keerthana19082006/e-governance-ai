import asyncio
from app.core.config import settings
from app.core.logging import logger
from app.core.security import get_password_hash
from app.db.session import AsyncSessionLocal, init_db
from app.models.center import ServiceCenter
from app.models.document import DocumentItem
from app.models.service import ApplicationStep, GovernmentService, ServiceDocument, ServiceFAQ
from app.models.user import User, UserSavedService

SEED_SERVICES = [
    {
        "id": "pan-card",
        "title": "PAN Card (Permanent Account Number)",
        "code": "IN-ITD-001",
        "category": "identity",
        "short_description": "10-digit alphanumeric identifier issued by the Income Tax Department for financial and tax tracking.",
        "full_description": "Permanent Account Number (PAN) is a ten-digit unique alphanumeric number issued by the Income Tax Department to all electronic communication entities. It is essential for filing income tax returns, opening bank accounts, high-value asset purchases, and availing various financial instruments.",
        "eligibility": [
            "Any Indian citizen (including minors represented by parents/guardians)",
            "Non-Resident Indians (NRIs) and Persons of Indian Origin (PIOs)",
            "Companies, LLPs, Trusts, and HUFs registered in India",
        ],
        "required_documents": [
            "Proof of Identity (Aadhaar, Passport, or Voter ID)",
            "Proof of Address (Utility bill, Rent agreement, or Bank statement)",
            "Proof of Date of Birth (Birth certificate, Matriculation certificate)",
            "2 Recent Passport Size Photographs",
        ],
        "required_documents_count": 4,
        "processing_time": "10 to 15 working days (Instant e-PAN via Aadhaar in 10 mins)",
        "fee": "₹107 (Physical card within India) / Free for instantaneous e-PAN",
        "official_portal_url": "https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html",
        "official_portal_name": "Protean NSDL e-Gov / UTIITSL Portal",
        "icon_name": "CreditCard",
        "is_popular": True,
        "steps": [
            {"step_number": 1, "title": "Choose Application Form", "description": "Select Form 49A for Indian Citizens or Form 49AA for Foreign Citizens on the NSDL/UTIITSL portal."},
            {"step_number": 2, "title": "Fill Applicant Details", "description": "Enter your legal full name, father/mother name, date of birth, contact phone, and Aadhaar number."},
            {"step_number": 3, "title": "Upload Documents or Aadhaar e-KYC", "description": "Complete instant paperless verification using Aadhaar OTP or upload scanned proof of identity, address, and DOB."},
            {"step_number": 4, "title": "Fee Payment & Acknowledgement", "description": "Pay the application fee via UPI, Netbanking, or Debit Card. Save the 15-digit acknowledgement number for tracking."},
            {"step_number": 5, "title": "Dispatch & Delivery", "description": "e-PAN is delivered to your email in 48 hours; physical plastic laminated card arrives by Speed Post in 10-14 days."},
        ],
        "faqs": [
            {"question": "Can I apply for a PAN card without an Aadhaar card?", "answer": "Yes, you can submit alternative documents like Passport, Voter ID, or Driving License, though Aadhaar enables instant OTP verification."},
            {"question": "What is the penalty for holding multiple PAN cards?", "answer": "Possessing more than one PAN card is illegal under Section 272B of the Income Tax Act, 1961, and carries a penalty of ₹10,000. Any extra card must be surrendered."},
            {"question": "Is a physical card mandatory if I have e-PAN?", "answer": "No, an e-PAN digitally signed by the Income Tax Department has the exact same legal validity as a laminated physical card."},
        ],
    },
    {
        "id": "aadhaar-update",
        "title": "Aadhaar Enrolment & Detail Update",
        "code": "IN-UIDAI-002",
        "category": "identity",
        "short_description": "12-digit biometric identity card issued by UIDAI. Update address, mobile number, or biometric details.",
        "full_description": "Aadhaar is a verifiable 12-digit identification number issued by the Unique Identification Authority of India (UIDAI) on behalf of the Government of India. Citizens can enrol for free or update demographic and biometric details online or at authorized Aadhaar Seva Kendras.",
        "eligibility": [
            "Every resident of India who has resided in the country for 182 days or more in the preceding 12 months",
            "Infants and children under 5 (Baal Aadhaar with blue card)",
            "NRI holding valid Indian Passport",
        ],
        "required_documents": [
            "Proof of Identity (POI) - Passport, PAN, Voter ID, Driving License",
            "Proof of Address (POA) - Bank Passbook, Electricity Bill, Water Bill, Rent Deed",
            "Proof of Date of Birth (PDB) - Birth Certificate, SSLC Marksheet",
            "Proof of Relationship (POR) for dependent enrolments",
        ],
        "required_documents_count": 3,
        "processing_time": "5 to 30 working days after biometric validation",
        "fee": "Fresh Enrolment: FREE | Demographic Update: ₹50 | Biometric Update: ₹100",
        "official_portal_url": "https://myaadhaar.uidai.gov.in/",
        "official_portal_name": "myAadhaar UIDAI Official Portal",
        "icon_name": "Fingerprint",
        "is_popular": True,
        "steps": [
            {"step_number": 1, "title": "Login to myAadhaar", "description": "Visit myAadhaar portal and login using your 12-digit Aadhaar number and OTP received on your linked mobile."},
            {"step_number": 2, "title": "Select Update Field", "description": "Choose whether you wish to update Name, Date of Birth, Gender, Address, or Language preference."},
            {"step_number": 3, "title": "Upload Valid Supporting Document", "description": "Upload a clear scanned copy of the corresponding government-approved proof document (PDF/JPEG up to 2MB)."},
            {"step_number": 4, "title": "Pay Processing Fee", "description": "Pay the statutory ₹50 fee using UPI, Debit Card, or Netbanking. Note down the URN (Update Request Number)."},
            {"step_number": 5, "title": "Download Updated e-Aadhaar", "description": "Once UIDAI approves the request, download your updated password-protected e-Aadhaar PDF anytime."},
        ],
        "faqs": [
            {"question": "Can I change my mobile number online?", "answer": "No, mobile number and iris/fingerprint updates require biometric verification and must be done in person at an Aadhaar Seva Kendra."},
            {"question": "How do I track my update request?", "answer": "You can check your status anytime on myAadhaar using the 14-digit URN received upon fee payment."},
        ],
    },
    {
        "id": "voter-id",
        "title": "Voter ID Card (EPIC) & Electoral Roll Enrolment",
        "code": "IN-ECI-003",
        "category": "identity",
        "short_description": "Electors Photo Identity Card issued by the Election Commission of India for democratic voting rights.",
        "full_description": "The Voter ID, formally known as the Electors Photo Identity Card (EPIC), is an identity document issued by the Election Commission of India. It serves as primary proof of citizenship, residence, age, and democratic franchise in national, state, and local elections.",
        "eligibility": [
            "Indian citizen aged 18 years or above on the qualifying date (Jan 1, Apr 1, Jul 1, Oct 1)",
            "Ordinarily resident in the constituency where registration is sought",
            "Not disqualified under any election law",
        ],
        "required_documents": [
            "One recent passport size color photograph",
            "Proof of Age/DOB (Birth certificate, Aadhaar, School Leaving Certificate)",
            "Proof of Ordinary Residence (Electricity bill, Ration card, Passport, Bank Passbook)",
        ],
        "required_documents_count": 3,
        "processing_time": "15 to 30 days following Booth Level Officer (BLO) physical verification",
        "fee": "100% Free of Cost",
        "official_portal_url": "https://voters.eci.gov.in/",
        "official_portal_name": "Election Commission of India Voters Service Portal",
        "icon_name": "Vote",
        "is_popular": True,
        "steps": [
            {"step_number": 1, "title": "Register on ECI Voter Portal", "description": "Create an account on voters.eci.gov.in using your mobile number and email ID."},
            {"step_number": 2, "title": "Submit Form 6", "description": "Fill Form 6 for fresh voter registration or Form 8 for correction/shifting of residence."},
            {"step_number": 3, "title": "Upload Photo & Proofs", "description": "Upload your photograph and proof of age & ordinary residence."},
            {"step_number": 4, "title": "BLO Verification Visit", "description": "Your local Booth Level Officer will visit your registered address to verify your physical residence."},
            {"step_number": 5, "title": "Receive Digital e-EPIC and Physical Card", "description": "Download digital e-EPIC instantly and receive the personalized PVC Voter Card by Speed Post."},
        ],
        "faqs": [
            {"question": "Can I vote if I have a Voter ID card but my name is not in the voter list?", "answer": "No. Having a physical card is not sufficient; your name must be present in the active electoral roll of your polling booth."},
        ],
    },
    {
        "id": "passport",
        "title": "Indian Passport (Fresh / Re-issue)",
        "code": "IN-MEA-004",
        "category": "identity",
        "short_description": "Official international travel document issued by the Ministry of External Affairs under the Passports Act.",
        "full_description": "An Indian Passport certifies the identity and nationality of the holder for the purpose of international travel. Applications are processed through Passport Seva Kendras (PSK) and Post Office Passport Seva Kendras (POPSK) across India.",
        "eligibility": [
            "Indian citizens by birth, descent, or naturalization",
            "No pending criminal proceedings in court without prior court permission",
            "Minors under 18 with parental consent",
        ],
        "required_documents": [
            "Proof of Present Address (Aadhaar, Electricity Bill, Bank Passbook, Spouse Passport)",
            "Proof of Date of Birth (Birth Certificate, Aadhaar, PAN, School Transfer Certificate)",
            "Documentary proof for Non-ECR (Emigration Check Not Required) category (10th/12th pass certificate)",
        ],
        "required_documents_count": 3,
        "processing_time": "Normal: 7 to 15 days | Tatkaal: 1 to 3 days",
        "fee": "Normal (36 pages): ₹1,500 | Normal (60 pages): ₹2,000 | Tatkaal: Extra ₹2,000",
        "official_portal_url": "https://www.passportindia.gov.in/",
        "official_portal_name": "Passport Seva - Ministry of External Affairs",
        "icon_name": "Globe",
        "is_popular": True,
        "steps": [
            {"step_number": 1, "title": "Register on Passport Seva Portal", "description": "Register with your name, date of birth, and nearest Passport Office."},
            {"step_number": 2, "title": "Fill Application Online", "description": "Complete the online application form and verify applicant details thoroughly."},
            {"step_number": 3, "title": "Schedule Appointment & Pay Fee", "description": "Pay the application fee online and book an appointment slot at your nearest PSK or POPSK."},
            {"step_number": 4, "title": "Visit PSK for Biometrics", "description": "Attend your appointment with original documents for document verification and digital photograph/fingerprints."},
            {"step_number": 5, "title": "Police Verification & Delivery", "description": "Local police station will conduct background verification, after which the passport is dispatched via Speed Post."},
        ],
        "faqs": [
            {"question": "Are photocopies accepted during PSK visit?", "answer": "You must bring original documents along with one set of self-attested photocopies."},
        ],
    },
    {
        "id": "birth-certificate",
        "title": "Birth Certificate Registration & Issuance",
        "code": "IN-CRS-005",
        "category": "certificates",
        "short_description": "Primary legal record of a child's birth issued under the Registration of Births and Deaths Act, 1969.",
        "full_description": "A Birth Certificate is the most important legal document establishing a person's identity, exact age, date of birth, parentage, and citizenship. It is mandatory for school admissions, passport applications, national ID issuance, and inheritance rights.",
        "eligibility": [
            "Event of birth that occurred within Indian territorial jurisdiction",
            "Reported by hospital/institution or family head within 21 days of occurrence",
        ],
        "required_documents": [
            "Hospital Discharge Summary / Institutional Birth Report",
            "Aadhaar / ID proof of both parents",
            "Parents Marriage Certificate (if applicable)",
            "Address proof of parents where birth occurred",
        ],
        "required_documents_count": 4,
        "processing_time": "3 to 7 working days (Instant digital copy in digitized municipal corporations)",
        "fee": "Free within 21 days | Late fee of ₹2 to ₹100 applies thereafter",
        "official_portal_url": "https://crsorgi.gov.in/web/index.php/auth/login",
        "official_portal_name": "Civil Registration System (CRS) / State Municipal Portal",
        "icon_name": "Baby",
        "is_popular": True,
        "steps": [
            {"step_number": 1, "title": "Institutional Notification", "description": "If born in a hospital, the authority transmits Form 1 directly to the local Registrar."},
            {"step_number": 2, "title": "Application on CRS/State Portal", "description": "Log into your state e-District or Civil Registration portal."},
            {"step_number": 3, "title": "Child Name Inclusion", "description": "Enter the child's formal given name and confirm parental details."},
            {"step_number": 4, "title": "Digital Approval & QR Verification", "description": "The Registrar of Births digitally signs the certificate with a verifiable QR code."},
        ],
        "faqs": [
            {"question": "Can I add the baby's name later?", "answer": "Yes, child name inclusion can be done within 12 months for free and up to 15 years with nominal late fee."},
        ],
    },
    {
        "id": "income-certificate",
        "title": "Income Certificate",
        "code": "IN-REV-006",
        "category": "certificates",
        "short_description": "Official document certifying total annual family income from all sources issued by the Revenue Department.",
        "full_description": "An Income Certificate is an official document issued by the state revenue authority (Tahsildar / Revenue Divisional Officer) certifying the total annual income of an individual or their household from all known sources.",
        "eligibility": [
            "Resident citizen of the concerned State/UT",
            "Head of family or student applying for education scholarships / fee reimbursement",
        ],
        "required_documents": [
            "Salary Slip / Form 16 / Income Tax Return / Employer Certificate",
            "Affidavit / Self Declaration of Income",
            "Aadhaar Card and Ration Card of applicant & family",
            "Land revenue records / Patta (for agricultural income)",
        ],
        "required_documents_count": 4,
        "processing_time": "7 to 15 working days",
        "fee": "₹15 to ₹60 (State e-District portal fee)",
        "official_portal_url": "https://services.india.gov.in/service/detail/apply-for-income-certificate",
        "official_portal_name": "National Government Services / State e-District Portal",
        "icon_name": "FileSpreadsheet",
        "is_popular": True,
        "steps": [
            {"step_number": 1, "title": "Access State e-District Portal", "description": "Open your state service portal (e-Sevai in TN, Meeseva in AP/TS, Seva Sindhu in KA)."},
            {"step_number": 2, "title": "Enter Family Member Incomes", "description": "Declare income breakdown across agriculture, profession, rent, and other sources."},
            {"step_number": 3, "title": "Upload Income Proofs & ID", "description": "Attach employer income certificate or local Village Administrative Officer (VAO) report."},
            {"step_number": 4, "title": "Field Verification by Revenue Inspector", "description": "The Revenue Inspector / VAO verifies claims before forwarding to the Tahsildar for digital signature."},
        ],
        "faqs": [
            {"question": "What is the validity period of an Income Certificate?", "answer": "Income Certificates are typically valid for one financial year (April 1 to March 31) from the date of issue."},
        ],
    },
    {
        "id": "driving-license",
        "title": "Driving Licence (Learner & Permanent)",
        "code": "IN-MORTH-007",
        "category": "transport",
        "short_description": "Legal authorization to operate motor vehicles on public roads issued by the Regional Transport Office (RTO).",
        "full_description": "Issued by the Ministry of Road Transport and Highways (MoRTH) through the Sarathi Parivahan system. Citizens can apply for a Learner's Licence (LL) online via Aadhaar-authenticated test from home and subsequently take the practical test for a Permanent Driving Licence.",
        "eligibility": [
            "Age 16+ for gearless 50cc two-wheelers with parental consent",
            "Age 18+ for light motor vehicles (cars, motorcycles with gear)",
            "Age 20+ for transport/commercial vehicles with valid LMV licence for 1 year",
        ],
        "required_documents": [
            "Proof of Age (Aadhaar, Birth Certificate, 10th Marksheet, Passport)",
            "Proof of Address (Aadhaar, Electricity Bill, Ration Card)",
            "Form 1 (Self-declaration as to physical fitness) or Form 1A Medical Certificate",
            "Learner Licence Number (for permanent licence application)",
        ],
        "required_documents_count": 3,
        "processing_time": "Learner: Instant online test | Permanent: Dispatched within 7-10 days after driving test",
        "fee": "₹150 for Learner + ₹50 test fee | ₹200 for Driving Licence + ₹300 driving test fee",
        "official_portal_url": "https://sarathi.parivahan.gov.in/sarathiservice/",
        "official_portal_name": "Sarathi Parivahan - MoRTH Portal",
        "icon_name": "Car",
        "is_popular": True,
        "steps": [
            {"step_number": 1, "title": "Apply for Learner Licence (LL)", "description": "Log into Sarathi Parivahan, authenticate using Aadhaar, and take the online road safety video and quiz."},
            {"step_number": 2, "title": "Hold LL for Minimum 30 Days", "description": "Practice driving with an authorized instructor or experienced licensed driver."},
            {"step_number": 3, "title": "Book Driving Skill Test", "description": "After 30 days and within 6 months of LL issue, book an RTO test track slot."},
            {"step_number": 4, "title": "Pass Practical Test & Receive Smart Card", "description": "Demonstrate road competence (reverse, 8-track, parking) to receive your chip-enabled Driving Licence."},
        ],
        "faqs": [
            {"question": "Can I apply for Learner's Licence from home without visiting RTO?", "answer": "Yes! In most states, Aadhaar authentication allows you to take the computer test and obtain an electronic LL entirely from home."},
        ],
    },
    {
        "id": "ration-card",
        "title": "Smart Ration Card / Food Security Card",
        "code": "IN-NFSA-008",
        "category": "welfare",
        "short_description": "Household entitlement document for subsidized food grains under the National Food Security Act (NFSA).",
        "full_description": "The Smart Ration Card serves as a household entitlement identity card under the Targeted Public Distribution System (TPDS). It enables families to draw essential food commodities (rice, wheat, sugar, dal) from Fair Price Shops and is portable nationwide under ONORC.",
        "eligibility": [
            "Head of family (preferably senior woman above 18)",
            "Citizens residing together as a common kitchen household",
            "Classified as Antyodaya Anna Yojana (AAY) or Priority Household (PHH) or Non-Priority (NPHH)",
        ],
        "required_documents": [
            "Aadhaar cards of all household members",
            "Gas connection details with consumer number",
            "Address proof (Electricity bill, Property tax receipt, or Rent agreement)",
            "Passport size family photo or head of family photo",
        ],
        "required_documents_count": 4,
        "processing_time": "15 to 30 working days",
        "fee": "Nominal ₹20 to ₹50 or Free depending on state",
        "official_portal_url": "https://nfsa.gov.in/",
        "official_portal_name": "National Food Security Portal / State PDS",
        "icon_name": "Wheat",
        "is_popular": False,
        "steps": [
            {"step_number": 1, "title": "Online Application on State PDS Portal", "description": "Submit Form for New Smart Card on your state Food & Consumer Protection portal."},
            {"step_number": 2, "title": "Link Aadhaar of All Members", "description": "Ensure accurate Aadhaar numbers are seeded to prevent duplicate ration allocations."},
            {"step_number": 3, "title": "Supply Officer Field Verification", "description": "Taluk Supply Officer (TSO) inspects residence and validates kitchen status."},
        ],
        "faqs": [
            {"question": "Can I use my ration card in another state?", "answer": "Yes, under the One Nation One Ration Card (ONORC) scheme, biometric authentication allows you to lift your monthly ration anywhere in India."},
        ],
    },
    {
        "id": "pmjay-ayushman",
        "title": "Ayushman Bharat PM-JAY & ABHA Health Card",
        "code": "IN-NHA-009",
        "category": "welfare",
        "short_description": "Free cashless health insurance cover up to ₹5 Lakhs per family per year for secondary & tertiary hospital care.",
        "full_description": "Ayushman Bharat Pradhan Mantri Jan Arogya Yojana (PM-JAY) is the world's largest government-financed health assurance scheme. It provides a cover of ₹500,000 per family per year for secondary and tertiary care hospitalization across public and empaneled private hospitals.",
        "eligibility": [
            "Families identified in Socio-Economic Caste Census (SECC 2011) database",
            "Senior citizens aged 70+ (universal coverage added irrespective of income)",
            "Active NFSA Ration Card holders in qualifying categories",
        ],
        "required_documents": [
            "Aadhaar Card (Mandatory for biometric/OTP e-KYC)",
            "Ration Card / PM-JAY Family ID letter",
            "Active Mobile Number linked to Aadhaar",
        ],
        "required_documents_count": 3,
        "processing_time": "Instant upon biometric / Aadhaar OTP validation",
        "fee": "100% Free of Cost",
        "official_portal_url": "https://beneficiary.nha.gov.in/",
        "official_portal_name": "National Health Authority Beneficiary Portal",
        "icon_name": "HeartPulse",
        "is_popular": True,
        "steps": [
            {"step_number": 1, "title": "Check Eligibility", "description": "Visit beneficiary.nha.gov.in and search by Aadhaar number, Ration card, or PMJAY ID."},
            {"step_number": 2, "title": "Complete e-KYC", "description": "Perform instant facial recognition or Aadhaar OTP verification."},
            {"step_number": 3, "title": "Instant Card Download", "description": "Download the PVC-ready Ayushman Card PDF featuring your unique 14-digit ABHA ID."},
        ],
        "faqs": [
            {"question": "Is there a cap on family size or age?", "answer": "No, PM-JAY covers all family members without any restriction on household size, age, or gender."},
        ],
    },
]

SEED_DOCUMENTS = [
    {
        "id": "doc-aadhaar",
        "name": "Aadhaar Card / e-Aadhaar",
        "category": "identity",
        "description": "12-digit unique identity issued by UIDAI, universally accepted across government services in India.",
        "acceptable_proofs": ["Original PVC Card", "Masked e-Aadhaar PDF with digital signature", "Aadhaar letter with QR code"],
        "instructions": "Ensure your mobile number is updated in UIDAI records to facilitate instant OTP-based verification.",
        "services": ["PAN Card", "Voter ID", "Passport", "Driving License", "PM-JAY Health Card", "Ration Card"],
    },
    {
        "id": "doc-pan",
        "name": "PAN Card",
        "category": "identity",
        "description": "Permanent Account Number card issued by the Income Tax Department.",
        "acceptable_proofs": ["Physical Laminated Card", "e-PAN PDF with cryptographic signature"],
        "instructions": "Required for all financial transactions exceeding ₹50,000 and income-related services.",
        "services": ["Income Certificate", "Passport", "Business Registration"],
    },
    {
        "id": "doc-voter-id",
        "name": "Voter ID Card (EPIC)",
        "category": "identity",
        "description": "Elector's Photo Identity Card issued by the Election Commission of India.",
        "acceptable_proofs": ["EPIC PVC Card", "Digital e-EPIC downloaded from ECI portal"],
        "instructions": "Must display clear photograph, valid EPIC alphanumeric number, and correct assembly constituency.",
        "services": ["Passport", "Aadhaar Update", "Driving License", "Ration Card"],
    },
    {
        "id": "doc-passport",
        "name": "Indian Passport",
        "category": "identity",
        "description": "Valid Republic of India passport serving as prime proof of citizenship, address, and age.",
        "acceptable_proofs": ["Original Passport booklet (Pages 1, 2, 35, 36)"],
        "instructions": "Must have at least 6 months remaining validity if used for travel and international applications.",
        "services": ["PAN Card", "Aadhaar Update", "Driving License", "Voter ID"],
    },
    {
        "id": "doc-birth-cert",
        "name": "Birth Certificate",
        "category": "dob",
        "description": "Certificate issued by the Municipal Corporation or Registrar of Births and Deaths.",
        "acceptable_proofs": ["Original Certificate with seal and signature", "DigiLocker verified electronic certificate"],
        "instructions": "Mandatory proof of date of birth for minors and fresh passport applicants.",
        "services": ["Passport", "School Admission", "Aadhaar Enrolment", "Driving License"],
    },
    {
        "id": "doc-utility-bill",
        "name": "Utility Bill (Electricity / Water / Piped Gas)",
        "category": "address",
        "description": "Utility bill in the applicant's or parent's/spouse's name, not older than 3 months.",
        "acceptable_proofs": ["Electricity bill", "Water tariff bill", "PNG gas invoice receipt"],
        "instructions": "The billing address must strictly match the address requested for government records.",
        "services": ["Passport", "Aadhaar Address Update", "Voter ID Form 8", "Ration Card"],
    },
    {
        "id": "doc-bank-passbook",
        "name": "Bank Passbook / Statement",
        "category": "address",
        "description": "Passbook of running account in Scheduled Commercial Bank or Post Office with applicant photo.",
        "acceptable_proofs": ["Original Passbook with branch manager stamp & signature", "Computerized statement with bank seal"],
        "instructions": "Must show active transactions within the last 3 months.",
        "services": ["Passport", "Aadhaar Address Update", "Income Certificate", "Scholarship Schemes"],
    },
    {
        "id": "doc-salary-slip",
        "name": "Salary Slip / Form 16",
        "category": "income",
        "description": "Official wage statement issued by employer or annual tax deduction statement Form 16.",
        "acceptable_proofs": ["Last 3 months payslips with company seal", "Form 16 Part A and Part B"],
        "instructions": "Primary documentation for evaluating annual household income for certification.",
        "services": ["Income Certificate", "Housing Scheme (PMAY)", "Education Loan Subsidy"],
    },
]

SEED_CENTERS = [
    {
        "id": "cnt-1",
        "name": "Aadhaar Seva Kendra - T. Nagar",
        "type": "aadhaar",
        "address": "No. 45, Burkit Road, Opposite T. Nagar Bus Terminus",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "pincode": "600017",
        "lat": 13.0418,
        "lng": 80.2341,
        "phone": "+91 44 2434 8920",
        "email": "ask.tnagar@uidai.gov.in",
        "opening_hours": "09:00 AM - 05:30 PM",
        "working_days": "Monday to Saturday",
        "services_offered": ["Aadhaar Enrolment", "Biometric Update", "Address Correction", "Mobile Number Linking"],
    },
    {
        "id": "cnt-2",
        "name": "e-Sevai Maiyam (TNeGA) - Mylapore Taluk Office",
        "type": "eseva",
        "address": "Kutchery Road, Near Luz Corner, Mylapore",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "pincode": "600004",
        "lat": 13.0339,
        "lng": 80.2676,
        "phone": "+91 44 2498 1205",
        "email": "esevai.mylapore@tn.gov.in",
        "opening_hours": "09:30 AM - 05:00 PM",
        "working_days": "Monday to Friday",
        "services_offered": ["Income Certificate", "Community Certificate", "Birth Certificate Copy", "Patta Chitta", "Smart Ration Card"],
    },
    {
        "id": "cnt-3",
        "name": "Passport Seva Kendra - Saligramam",
        "type": "passport",
        "address": "Clenera Towers, No. 1, Arcot Road, Saligramam",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "pincode": "600093",
        "lat": 13.0524,
        "lng": 80.1989,
        "phone": "+91 44 2376 4500",
        "email": "psk.saligramam@mea.gov.in",
        "opening_hours": "08:30 AM - 04:30 PM",
        "working_days": "Monday to Friday (By Appointment)",
        "services_offered": ["Fresh Passport", "Passport Reissue", "Police Clearance Certificate (PCC)", "Tatkaal Application"],
    },
    {
        "id": "cnt-4",
        "name": "Meeseva Citizen Center - Banjara Hills",
        "type": "csc",
        "address": "Road No. 12, MLA Colony, Near Cancer Hospital, Banjara Hills",
        "city": "Hyderabad",
        "state": "Telangana",
        "pincode": "500034",
        "lat": 17.4156,
        "lng": 78.4357,
        "phone": "+91 40 2335 1199",
        "email": "meeseva.bhills@telangana.gov.in",
        "opening_hours": "10:00 AM - 06:00 PM",
        "working_days": "Monday to Saturday",
        "services_offered": ["Caste Certificate", "Income Certificate", "Driving License Slot", "Voter Registration", "Property Tax Payment"],
    },
    {
        "id": "cnt-5",
        "name": "Aadhaar Seva Kendra - Begumpet",
        "type": "aadhaar",
        "address": "Metro Pillar 1408, Rasoolpura, Begumpet",
        "city": "Hyderabad",
        "state": "Telangana",
        "pincode": "500016",
        "lat": 17.4435,
        "lng": 78.4712,
        "phone": "+91 40 2776 3410",
        "email": "ask.begumpet@uidai.gov.in",
        "opening_hours": "09:00 AM - 05:30 PM",
        "working_days": "Tuesday to Sunday",
        "services_offered": ["New Aadhaar Enrolment", "Biometric Update", "Name & DOB Correction", "PVC Card Request"],
    },
    {
        "id": "cnt-6",
        "name": "Bangalore One Citizen Center - Indiranagar",
        "type": "csc",
        "address": "100ft Road, 12th Main Corner, Indiranagar",
        "city": "Bengaluru",
        "state": "Karnataka",
        "pincode": "560038",
        "lat": 12.9784,
        "lng": 77.6408,
        "phone": "+91 80 2520 8911",
        "email": "b1.indiranagar@karnataka.gov.in",
        "opening_hours": "08:00 AM - 07:00 PM",
        "working_days": "All 7 Days",
        "services_offered": ["Electricity Bill Payment", "Birth & Death Certificate", "Ration Card Correction", "RTO Tax Payment", "Police Verification"],
    },
    {
        "id": "cnt-7",
        "name": "Common Service Centre (CSC e-Governance) - CP",
        "type": "csc",
        "address": "Block E, Inner Circle, Connaught Place",
        "city": "New Delhi",
        "state": "Delhi",
        "pincode": "110001",
        "lat": 28.6315,
        "lng": 77.2167,
        "phone": "+91 11 2341 8762",
        "email": "csc.delhi01@csc.gov.in",
        "opening_hours": "09:30 AM - 06:00 PM",
        "working_days": "Monday to Saturday",
        "services_offered": ["PAN Card Application", "Ayushman Card Issuance", "PM Kisan KYC", "Pension Certificate", "Insurance Registration"],
    },
    {
        "id": "cnt-8",
        "name": "Regional Passport Office & PSK - Lower Parel",
        "type": "passport",
        "address": "Trade World, D-Wing, Kamala Mills Compound, Lower Parel",
        "city": "Mumbai",
        "state": "Maharashtra",
        "pincode": "400013",
        "lat": 18.9986,
        "lng": 72.8258,
        "phone": "+91 22 2490 8900",
        "email": "psk.mumbai@mea.gov.in",
        "opening_hours": "08:30 AM - 04:30 PM",
        "working_days": "Monday to Friday",
        "services_offered": ["Diplomatic Passport", "Normal Passport", "Tatkaal Renewal", "Name Change Verification"],
    },
    {
        "id": "cnt-9",
        "name": "e-Sevai Maiyam & CSC - Koothanallur Municipal Office",
        "type": "eseva",
        "address": "Municipality Complex, Main Road, Near Bus Stand",
        "city": "Koothanallur",
        "state": "Tamil Nadu",
        "pincode": "614101",
        "lat": 10.7012,
        "lng": 79.5345,
        "phone": "+91 4367 254 220",
        "email": "esevai.koothanallur@tn.gov.in",
        "opening_hours": "09:30 AM - 05:30 PM",
        "working_days": "Monday to Saturday",
        "services_offered": ["Aadhaar Enrolment", "Income & Community Certificate", "Smart Ration Card Service", "Patta Chitta Transfer", "TNEB Bill Payment"],
    },
    {
        "id": "cnt-10",
        "name": "Aadhaar Seva Kendra - Tiruvarur Collectorate",
        "type": "aadhaar",
        "address": "District Collectorate Master Plan Complex, Vilamal",
        "city": "Tiruvarur",
        "state": "Tamil Nadu",
        "pincode": "610004",
        "lat": 10.7719,
        "lng": 79.6368,
        "phone": "+91 4366 222 340",
        "email": "ask.tiruvarur@uidai.gov.in",
        "opening_hours": "09:00 AM - 05:30 PM",
        "working_days": "Monday to Saturday",
        "services_offered": ["Fresh Aadhaar Registration", "Biometric & Iris Update", "Mobile Number & Email Linking", "Name & Address Correction"],
    },
    {
        "id": "cnt-11",
        "name": "CSC e-Governance Center - Mannargudi Bazaar",
        "type": "csc",
        "address": "No. 18, Big Bazaar Street, Near Rajagopalaswamy Temple",
        "city": "Mannargudi",
        "state": "Tamil Nadu",
        "pincode": "614001",
        "lat": 10.6658,
        "lng": 79.4443,
        "phone": "+91 4367 220 110",
        "email": "csc.mannargudi@csc.gov.in",
        "opening_hours": "09:00 AM - 06:00 PM",
        "working_days": "Monday to Saturday",
        "services_offered": ["PAN Card Apply", "Ayushman Bharat Card", "Farmer PM-Kisan e-KYC", "Voter ID Form 6/8", "Pension Certificates"],
    },
    {
        "id": "cnt-12",
        "name": "e-Sevai Maiyam - Kumbakonam Taluk Office",
        "type": "eseva",
        "address": "Taluk Office Road, Near Railway Station",
        "city": "Kumbakonam",
        "state": "Tamil Nadu",
        "pincode": "612001",
        "lat": 10.9601,
        "lng": 79.3845,
        "phone": "+91 435 240 1250",
        "email": "esevai.kumbakonam@tn.gov.in",
        "opening_hours": "09:30 AM - 05:00 PM",
        "working_days": "Monday to Friday",
        "services_offered": ["Birth & Death Certificate", "Legal Heir Certificate", "Nativity & Community Certificate", "Old Age Pension Scheme"],
    },
    {
        "id": "cnt-13",
        "name": "Post Office Passport Seva Kendra (POPSK) - Thanjavur",
        "type": "passport",
        "address": "Thanjavur Head Post Office Building, Court Road",
        "city": "Thanjavur",
        "state": "Tamil Nadu",
        "pincode": "613001",
        "lat": 10.7870,
        "lng": 79.1378,
        "phone": "+91 4362 277 800",
        "email": "popsk.thanjavur@mea.gov.in",
        "opening_hours": "09:00 AM - 04:30 PM",
        "working_days": "Monday to Friday (By Appointment)",
        "services_offered": ["Fresh Normal Passport", "Passport Renewal / Reissue", "Police Clearance Certificate (PCC)"],
    },
    {
        "id": "cnt-14",
        "name": "e-Governance Assistance Center - Tiruchirappalli Cantonment",
        "type": "eseva",
        "address": "Collectorate Road, Cantonment",
        "city": "Tiruchirappalli",
        "state": "Tamil Nadu",
        "pincode": "620001",
        "lat": 10.7905,
        "lng": 78.6917,
        "phone": "+91 431 241 5566",
        "email": "esevai.trichy@tn.gov.in",
        "opening_hours": "09:00 AM - 05:30 PM",
        "working_days": "Monday to Saturday",
        "services_offered": ["Aadhaar Update", "Revenue Certificates", "Driving License Booking", "Property Tax Assessment"],
    },
    {
        "id": "cnt-15",
        "name": "Aadhaar Seva Kendra - Gandhipuram",
        "type": "aadhaar",
        "address": "Cross Cut Road, Opp. Lakshmi Complex, Gandhipuram",
        "city": "Coimbatore",
        "state": "Tamil Nadu",
        "pincode": "641012",
        "lat": 11.0168,
        "lng": 76.9558,
        "phone": "+91 422 252 8990",
        "email": "ask.coimbatore@uidai.gov.in",
        "opening_hours": "09:00 AM - 05:30 PM",
        "working_days": "Monday to Saturday",
        "services_offered": ["Aadhaar New Enrolment", "Biometric Recapture", "PVC Aadhaar Card", "Mobile Linking"],
    },
    {
        "id": "cnt-16",
        "name": "Meenakshi e-Sevai Kendra - Madurai Corporation",
        "type": "eseva",
        "address": "Aringar Anna Maligai, Madurai Corporation Central Building",
        "city": "Madurai",
        "state": "Tamil Nadu",
        "pincode": "625002",
        "lat": 9.9252,
        "lng": 78.1198,
        "phone": "+91 452 253 1122",
        "email": "esevai.madurai@tn.gov.in",
        "opening_hours": "09:30 AM - 05:30 PM",
        "working_days": "Monday to Saturday",
        "services_offered": ["Birth & Death Certificate", "Trade License", "Community & Nativity Certificate", "Property Tax"],
    },
    {
        "id": "cnt-17",
        "name": "Salem Corporation Civic Center - Hasthampatti",
        "type": "csc",
        "address": "Hasthampatti Main Road, Opp. Sub-Registrar Office",
        "city": "Salem",
        "state": "Tamil Nadu",
        "pincode": "636007",
        "lat": 11.6643,
        "lng": 78.1460,
        "phone": "+91 427 241 4455",
        "email": "csc.salem@tn.gov.in",
        "opening_hours": "09:30 AM - 06:00 PM",
        "working_days": "Monday to Saturday",
        "services_offered": ["Aadhaar Enrolment", "PAN Card", "Patta Chitta Transfer", "Kalaignar Magalir Urimai Thogai"],
    },
]



async def seed_database() -> None:
    """Populate database with development/demo civic data (services, documents, centers, users)."""
    if settings.is_production:
        logger.warning("Refusing to run demo seed_database() in production environment.")
        return

    logger.info("Running development database seed...")
    await init_db()

    async with AsyncSessionLocal() as session:
        # 1. Seed Admin User
        admin_email = settings.FIRST_SUPERUSER_EMAIL.lower()
        admin = await session.get(User, "usr-admin-01")
        if not admin:
            admin = User(
                id="usr-admin-01",
                name="Rajesh Ramanathan (IAS)",
                email=admin_email,
                hashed_password=get_password_hash(settings.FIRST_SUPERUSER_PASSWORD),
                role="admin",
                auth_provider="email",
                phone="+91 94440 12345",
                state="National Portal Admin",
                is_active=True,
            )
            session.add(admin)
            logger.info(f"Seeded Admin User: {admin_email}")

        # 2. Seed Citizen User
        citizen_email = settings.FIRST_CITIZEN_EMAIL.lower()
        citizen = await session.get(User, "usr-citizen-01")
        if not citizen:
            citizen = User(
                id="usr-citizen-01",
                name="Ananya Sharma",
                email=citizen_email,
                hashed_password=get_password_hash(settings.FIRST_CITIZEN_PASSWORD),
                role="citizen",
                auth_provider="email",
                phone="+91 98765 43210",
                state="Tamil Nadu",
                is_active=True,
            )
            session.add(citizen)
            logger.info(f"Seeded Citizen User: {citizen_email}")

        await session.flush()

        # 3. Seed Government Services (copy dicts so SEED_SERVICES remains immutable)
        seeded_services = []
        for raw_svc in SEED_SERVICES:
            svc_data = dict(raw_svc)
            existing = await session.get(GovernmentService, svc_data["id"])
            if not existing:
                steps_data = svc_data.pop("steps", [])
                faqs_data = svc_data.pop("faqs", [])
                service = GovernmentService(**svc_data)
                service.steps = [ApplicationStep(**step) for step in steps_data]
                service.faqs = [ServiceFAQ(**faq) for faq in faqs_data]
                session.add(service)
                seeded_services.append(service)
            else:
                seeded_services.append(existing)

        await session.flush()
        logger.info(f"Verified {len(SEED_SERVICES)} Government Services.")

        # Seed saved services for demo citizen (only after services exist for FK integrity)
        for s_id in ["pan-card", "passport"]:
            existing_saved = await session.get(UserSavedService, f"uss-{s_id}")
            if not existing_saved:
                saved = UserSavedService(
                    id=f"uss-{s_id}",
                    user_id="usr-citizen-01",
                    service_id=s_id,
                )
                session.add(saved)

        # 4. Seed Documents and normalize service_documents links
        for raw_doc in SEED_DOCUMENTS:
            doc_data = dict(raw_doc)
            existing_doc = await session.get(DocumentItem, doc_data["id"])
            if not existing_doc:
                doc = DocumentItem(**doc_data)
                session.add(doc)
                await session.flush()
            else:
                doc = existing_doc

            for svc in seeded_services:
                svc_title_lower = svc.title.lower()
                if any(
                    label.lower() in svc_title_lower or svc_title_lower in label.lower()
                    for label in (doc.services or [])
                ):
                    existing_link = await session.get(ServiceDocument, (svc.id, doc.id))
                    if not existing_link:
                        session.add(ServiceDocument(service_id=svc.id, document_id=doc.id))

        logger.info(f"Verified {len(SEED_DOCUMENTS)} Document Requirements.")

        # 5. Seed Service Centers
        for cnt_data in SEED_CENTERS:
            existing = await session.get(ServiceCenter, cnt_data["id"])
            if not existing:
                center = ServiceCenter(**cnt_data)
                session.add(center)

        logger.info(f"Verified {len(SEED_CENTERS)} Service Centers across India.")
        await session.commit()

    logger.info("Development database seeding completed successfully.")


if __name__ == "__main__":
    asyncio.run(seed_database())
