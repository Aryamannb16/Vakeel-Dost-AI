"""
State-specific court rules, fees, forms, and local acts.
Covers 8 major Indian states for procedural guidance.
Pure data module — no LLM, no API calls.
"""

STATE_RULES = {
    "delhi": {
        "name": "Delhi",
        "hc": "Delhi High Court",
        "hc_filing_hours": "10:30 AM – 1:00 PM (Mon–Fri)",
        "district_courts": ["Tis Hazari", "Karkardooma", "Patiala House", "Rohini", "Saket", "Dwarka"],
        "court_fee_act": "Court Fees (Delhi) Act 1870 (as amended)",
        "e_filing": True,
        "e_filing_portal": "hcservices.delhi.gov.in",
        "stamp_duty_act": "Indian Stamp Act 1899 (Delhi Schedule)",
        "local_acts": [
            "Delhi Rent Control Act 1958",
            "Delhi Land Reforms Act 1954",
            "Delhi Motor Vehicles Taxation Act 1962",
            "Delhi Shops and Establishments Act 1954",
            "Delhi Apartment Ownership Act 1986",
        ],
        "key_rules": [
            "Delhi High Court (Original Side) Rules 2018",
            "Delhi Civil Court Rules",
            "Delhi Criminal Court Rules",
        ],
        "limitation_notes": "Delhi follows standard Limitation Act 1963; HC original side uses Rules 2018 for summons.",
        "bail_notes": "Sessions bail applications heard at Tis Hazari or relevant Sessions Court. Anticipatory bail heard by HC.",
        "fee_schedule": {
            "hc_misc_petition": 250,
            "hc_writ_civil": 500,
            "hc_appeal_civil": 1000,
            "district_plaint_upto_1L": "5% of value",
            "district_plaint_1L_to_5L": "5000 + 4% above 1L",
            "district_plaint_above_5L": "21000 + 3% above 5L (max 75000)",
        },
        "stamp_duty": {
            "sale_deed": "4% of market value + 1% registration fee",
            "gift_deed_family": "Nil (family members)",
            "power_of_attorney": "Rs. 100 (special) / Rs. 500 (general)",
            "rent_agreement_upto_1yr": "Rs. 500 + Rs. 100 reg",
        },
        "process_server": "Process can be served through court bailiff or registered post (Order V Rule 9 CPC).",
        "epayment": "Court fees payable via RTGS/NEFT to Delhi High Court account or through e-filing portal.",
    },

    "maharashtra": {
        "name": "Maharashtra",
        "hc": "Bombay High Court",
        "hc_filing_hours": "11:00 AM – 1:00 PM (Mon–Fri)",
        "district_courts": ["City Civil Court Mumbai", "Pune District Court", "Nagpur District Court", "Aurangabad"],
        "court_fee_act": "Bombay Court Fees Act 1959",
        "e_filing": True,
        "e_filing_portal": "bombayhighcourt.nic.in",
        "stamp_duty_act": "Maharashtra Stamp Act 1958",
        "local_acts": [
            "Maharashtra Rent Control Act 1999",
            "Maharashtra Ownership Flats Act 1963",
            "Maharashtra Co-operative Societies Act 1960",
            "Bombay Prevention of Begging Act 1959",
            "Maharashtra Land Revenue Code 1966",
        ],
        "key_rules": [
            "Bombay High Court Appellate Side Rules 1960",
            "Bombay High Court Original Side Rules",
            "Maharashtra Civil Court Rules",
        ],
        "limitation_notes": "Standard Limitation Act 1963 applies; Bombay HC has specific rules for commercial disputes (Commercial Courts Act 2015).",
        "bail_notes": "Bail applications first to Sessions Court; HC jurisdiction under Ss. 439/482 CrPC. Pune bench handles western Maharashtra matters.",
        "fee_schedule": {
            "hc_writ": 500,
            "hc_appeal": "2000 (civil) / 200 (criminal)",
            "city_civil_plaint_upto_1L": "3% of value",
            "city_civil_plaint_1L_to_10L": "3000 + 2.5% above 1L",
            "city_civil_plaint_above_10L": "25500 + 2% above 10L (max 75000)",
        },
        "stamp_duty": {
            "sale_deed": "5% of market value + 1% LBT/metro cess (Mumbai 6%)",
            "gift_deed_family": "Rs. 200 (blood relation)",
            "power_of_attorney": "Rs. 500 (general) / Rs. 100 (special)",
            "rent_agreement_11months": "Rs. 100 stamp + 1% of annual rent (registration compulsory above 1 year)",
        },
        "process_server": "Maharashtra allows service via courier (Maharashtra Civil Court Rules amendment 2018).",
        "epayment": "Online payment through MahaOnline portal for stamp duty and court fees.",
    },

    "uttar_pradesh": {
        "name": "Uttar Pradesh",
        "hc": "Allahabad High Court (Principal Seat: Allahabad, Bench: Lucknow)",
        "hc_filing_hours": "10:00 AM – 4:00 PM (Mon–Fri)",
        "district_courts": ["Lucknow District Court", "Allahabad District Court", "Agra", "Varanasi", "Kanpur"],
        "court_fee_act": "Court Fees Act 1870 (UP amendment)",
        "e_filing": True,
        "e_filing_portal": "allahabadhighcourt.in",
        "stamp_duty_act": "Indian Stamp Act 1899 (UP Schedule)",
        "local_acts": [
            "UP Zamindari Abolition and Land Reforms Act 1950",
            "UP Urban Buildings (Regulation of Letting, Rent and Eviction) Act 1972",
            "UP Consolidation of Holdings Act 1953",
            "UP Revenue Code 2006",
            "UP Gangsters and Anti-Social Activities Prevention Act 1986",
        ],
        "key_rules": [
            "Allahabad High Court Rules 1952",
            "UP Civil Courts Act 1954",
            "UP Civil Rules of Practice",
        ],
        "limitation_notes": "Standard Limitation Act 1963. Revenue matters under UP Revenue Code have separate limitation periods.",
        "bail_notes": "High volume bail docket at Lucknow bench. Anticipatory bail under S.438 CrPC heard at HC. Gangsters Act matters need HC intervention.",
        "fee_schedule": {
            "hc_writ": 200,
            "hc_appeal": "300 (civil)",
            "district_plaint_upto_1L": "7.5% of value",
            "district_plaint_1L_to_5L": "7500 + 5% above 1L",
        },
        "stamp_duty": {
            "sale_deed": "7% of market value + 1% surcharge",
            "gift_deed_family": "Rs. 5000",
            "power_of_attorney": "Rs. 100–500",
            "rent_agreement": "Rs. 200 stamp + 2% of annual rent",
        },
        "process_server": "Service by bailiff mandatory in UP; postal service allowed under CPC for outstation.",
        "epayment": "E-stamp paper through SHCIL authorised vendors; e-filing for HC matters.",
    },

    "tamil_nadu": {
        "name": "Tamil Nadu",
        "hc": "Madras High Court (Principal Seat: Chennai, Bench: Madurai)",
        "hc_filing_hours": "10:30 AM – 1:15 PM (Mon–Fri)",
        "district_courts": ["City Civil Court Chennai", "Coimbatore District Court", "Madurai District Court", "Salem"],
        "court_fee_act": "Tamil Nadu Court Fees and Suits Valuation Act 1955",
        "e_filing": True,
        "e_filing_portal": "hcmadras.tn.nic.in",
        "stamp_duty_act": "Indian Stamp Act 1899 (TN Schedule)",
        "local_acts": [
            "Tamil Nadu Buildings (Lease and Rent Control) Act 1960",
            "Tamil Nadu Land Reforms Act 1961",
            "Tamil Nadu Agricultural Lands Record of Tenancy Rights Act 1969",
            "Tamil Nadu Restriction on Outside Persons (Acquisition of Land) Act 1978",
            "Tamil Nadu Shops and Establishments Act 1947",
        ],
        "key_rules": [
            "Madras High Court Original Side Rules 1956",
            "Madras High Court Appellate Side Rules",
            "Tamil Nadu Civil Rules of Practice and Circular Orders 1936",
        ],
        "limitation_notes": "Standard Limitation Act 1963. TN Suits Valuation Act 1955 governs suit valuation — important for court fee calculation.",
        "bail_notes": "Anticipatory bail (S.438) and regular bail (S.439) both heard by Madurai/Chennai benches. Habeas corpus petitions very common at Madras HC.",
        "fee_schedule": {
            "hc_writ": 300,
            "hc_appeal_civil": 1500,
            "city_civil_plaint_upto_1L": "Rs. 1000 (fixed)",
            "city_civil_plaint_1L_to_10L": "1% of value above 1L (min 1000)",
            "city_civil_plaint_above_10L": "1500 + 0.5% above 10L (max 50000)",
        },
        "stamp_duty": {
            "sale_deed": "7% of guidance value + 4% registration fee",
            "gift_deed_family": "1% (blood relatives)",
            "power_of_attorney": "Rs. 100–500",
            "rent_agreement_11months": "Rs. 20 stamp + 1% advance deposit",
        },
        "process_server": "CPC rules apply; e-service via email allowed for commercial suits (Commercial Courts Act).",
        "epayment": "e-Court fee payment through GRIPS portal; SHCIL for stamp papers.",
    },

    "karnataka": {
        "name": "Karnataka",
        "hc": "Karnataka High Court (Bengaluru)",
        "hc_filing_hours": "10:30 AM – 1:00 PM (Mon–Fri)",
        "district_courts": ["City Civil Court Bengaluru", "Mysuru District Court", "Hubballi-Dharwad", "Mangaluru"],
        "court_fee_act": "Karnataka Court Fees Act 1958",
        "e_filing": True,
        "e_filing_portal": "karnatakajudiciary.kar.nic.in",
        "stamp_duty_act": "Karnataka Stamp Act 1957",
        "local_acts": [
            "Karnataka Rent Act 1999",
            "Karnataka Land Reforms Act 1961",
            "Karnataka Apartment Ownership Act 1972",
            "Karnataka Shops and Commercial Establishments Act 1961",
            "Karnataka Lokayukta Act 1984",
        ],
        "key_rules": [
            "Karnataka High Court Rules 1959",
            "Karnataka Civil Rules of Practice 1967",
            "Karnataka Criminal Rules of Practice",
        ],
        "limitation_notes": "Standard Limitation Act 1963. IT/commercial disputes common — Commercial Court at Bengaluru City Civil Court.",
        "bail_notes": "Regular bail under S.439 CrPC heard at Sessions Court; anticipatory bail only at HC. High volume of IT-related cybercrime bail matters at Bengaluru.",
        "fee_schedule": {
            "hc_writ": 200,
            "hc_appeal_civil": 1000,
            "district_plaint_upto_1L": "2% of value",
            "district_plaint_1L_to_5L": "2000 + 1.5% above 1L",
            "district_plaint_above_5L": "8000 + 1% above 5L (max 50000)",
        },
        "stamp_duty": {
            "sale_deed": "5% of guidance value + 1% registration",
            "gift_deed_family": "Rs. 1000 (blood relatives)",
            "power_of_attorney": "Rs. 200–1000",
            "rent_agreement_11months": "Rs. 200 + 0.5% of annual rent",
        },
        "process_server": "Karnataka allows e-service for cases filed through e-filing portal.",
        "epayment": "Online court fee payment at Karnataka e-Court services portal.",
    },

    "gujarat": {
        "name": "Gujarat",
        "hc": "Gujarat High Court (Ahmedabad)",
        "hc_filing_hours": "11:00 AM – 1:00 PM (Mon–Fri)",
        "district_courts": ["City Civil Court Ahmedabad", "Surat District Court", "Vadodara", "Rajkot"],
        "court_fee_act": "Bombay Court Fees Act 1959 (as adopted by Gujarat)",
        "e_filing": True,
        "e_filing_portal": "gujarathighcourt.nic.in",
        "stamp_duty_act": "Gujarat Stamp Act 1958",
        "local_acts": [
            "Gujarat Rent Control Act 1947",
            "Gujarat Agricultural Lands Ceiling Act 1960",
            "Gujarat Co-operative Societies Act 1961",
            "Gujarat Tenancy and Agricultural Lands Act 1948",
            "Gujarat Town Planning and Urban Development Act 1976",
        ],
        "key_rules": [
            "Gujarat High Court Rules 1993",
            "Gujarat Civil Court Rules",
        ],
        "limitation_notes": "Standard Limitation Act 1963. Gujarat is a major commercial hub — commercial disputes follow Commercial Courts Act 2015.",
        "bail_notes": "Gujarat HC has a special vacation bench for urgent bail matters. Sessions Courts hear regular bail; HC handles anticipatory bail and S.482.",
        "fee_schedule": {
            "hc_writ": 300,
            "hc_appeal": "500 (civil)",
            "district_plaint_upto_1L": "2.5% of value",
            "district_plaint_1L_to_10L": "2500 + 2% above 1L",
        },
        "stamp_duty": {
            "sale_deed": "4.9% of jantri (circle) value + 1% registration",
            "gift_deed_family": "Rs. 200 (linear relatives)",
            "power_of_attorney": "Rs. 200 (general) / Rs. 100 (special)",
            "rent_agreement": "Rs. 20–200 depending on term",
        },
        "process_server": "CPC service rules apply; e-service allowed under e-Court project.",
        "epayment": "Stamp duty through GRAS portal; court fees via online mode at e-filing.",
    },

    "rajasthan": {
        "name": "Rajasthan",
        "hc": "Rajasthan High Court (Principal: Jodhpur, Bench: Jaipur)",
        "hc_filing_hours": "10:00 AM – 4:00 PM (Mon–Fri)",
        "district_courts": ["Jaipur District Court", "Jodhpur District Court", "Udaipur", "Ajmer", "Kota"],
        "court_fee_act": "Rajasthan Court Fees and Suits Valuation Act 1961",
        "e_filing": True,
        "e_filing_portal": "hcraj.nic.in",
        "stamp_duty_act": "Indian Stamp Act 1899 (Rajasthan Schedule)",
        "local_acts": [
            "Rajasthan Rent Control Act 2001",
            "Rajasthan Land Revenue Act 1956",
            "Rajasthan Tenancy Act 1955",
            "Rajasthan Urban Land (Certification of Titles) Act 2016",
        ],
        "key_rules": [
            "Rajasthan High Court Rules 1952",
            "Rajasthan Civil Court Rules",
        ],
        "limitation_notes": "Standard Limitation Act 1963. Revenue/tenancy disputes have separate timelines under Rajasthan Revenue Board rules.",
        "bail_notes": "Jodhpur bench handles western Rajasthan; Jaipur bench handles eastern. Both have jurisdiction for anticipatory bail. NDPS Act bail requires HC.",
        "fee_schedule": {
            "hc_writ": 200,
            "hc_appeal": "500",
            "district_plaint_upto_1L": "5% of value",
            "district_plaint_above_1L": "5000 + 3% above 1L (max 75000)",
        },
        "stamp_duty": {
            "sale_deed": "6% of market value + 1% registration",
            "gift_deed_family": "Rs. 500",
            "power_of_attorney": "Rs. 50–200",
            "rent_agreement": "Rs. 100 + 0.5% of annual rent",
        },
        "process_server": "Service by court bailiff; registered post service allowed under CPC Order V.",
        "epayment": "e-Mitra portal for stamp duty and government fees.",
    },

    "west_bengal": {
        "name": "West Bengal",
        "hc": "Calcutta High Court (Calcutta)",
        "hc_filing_hours": "10:45 AM – 4:30 PM (Mon–Fri)",
        "district_courts": ["City Civil Court Calcutta", "Alipore District Court", "Howrah", "Asansol", "Siliguri"],
        "court_fee_act": "Bengal Court Fees Act 1884 (West Bengal)",
        "e_filing": True,
        "e_filing_portal": "calcuttahighcourt.gov.in",
        "stamp_duty_act": "Indian Stamp Act 1899 (WB Schedule)",
        "local_acts": [
            "West Bengal Premises Tenancy Act 1997",
            "West Bengal Land Reforms Act 1955",
            "West Bengal Thika Tenancy (Acquisition and Regulation) Act 2001",
            "West Bengal Shops and Establishments Act 1963",
            "Calcutta Municipal Corporation Act 1980",
        ],
        "key_rules": [
            "Calcutta High Court (Original Side) Rules 1914",
            "Calcutta High Court Appellate Side Rules",
            "West Bengal Civil Rules and Orders",
        ],
        "limitation_notes": "Standard Limitation Act 1963. Tenancy disputes under WB Premises Tenancy Act 1997 have specific procedures.",
        "bail_notes": "Calcutta HC has original criminal jurisdiction — murder/serious crime bail goes directly to HC Sessions Division. Regular bail at City Sessions Court.",
        "fee_schedule": {
            "hc_writ": 200,
            "hc_appeal_civil": 1000,
            "district_plaint_upto_1L": "3% of value",
            "district_plaint_above_1L": "3000 + 2.5% above 1L (max 75000)",
        },
        "stamp_duty": {
            "sale_deed": "5% of market value + 1% surcharge (Kolkata 7%)",
            "gift_deed_family": "Rs. 200 (linear relatives)",
            "power_of_attorney": "Rs. 200–500",
            "rent_agreement": "Rs. 10–200 depending on rent amount",
        },
        "process_server": "Court bailiff; dasti service (by hand of advocate's clerk) common in Calcutta HC original side.",
        "epayment": "WB e-Court fee portal; GRIPS for government payments.",
    },
}

# Normalise lookup keys
_ALIASES = {
    "delhi": "delhi", "new delhi": "delhi", "ncr": "delhi",
    "maharashtra": "maharashtra", "mumbai": "maharashtra", "bombay": "maharashtra", "pune": "maharashtra",
    "uttar pradesh": "uttar_pradesh", "up": "uttar_pradesh", "lucknow": "uttar_pradesh", "allahabad": "uttar_pradesh",
    "tamil nadu": "tamil_nadu", "tn": "tamil_nadu", "chennai": "tamil_nadu", "madras": "tamil_nadu",
    "karnataka": "karnataka", "bengaluru": "karnataka", "bangalore": "karnataka", "mysuru": "karnataka",
    "gujarat": "gujarat", "ahmedabad": "gujarat", "surat": "gujarat", "vadodara": "gujarat",
    "rajasthan": "rajasthan", "jaipur": "rajasthan", "jodhpur": "rajasthan",
    "west bengal": "west_bengal", "wb": "west_bengal", "kolkata": "west_bengal", "calcutta": "west_bengal",
}


def get_state_rules(state_hint: str) -> dict | None:
    """Return rules dict for a state given a fuzzy hint (city/state name)."""
    key = _ALIASES.get(state_hint.lower().strip())
    if key:
        return STATE_RULES.get(key)
    # partial match fallback
    for alias, k in _ALIASES.items():
        if state_hint.lower() in alias or alias in state_hint.lower():
            return STATE_RULES.get(k)
    return None


def detect_state(text: str) -> str | None:
    """Scan free text for a recognisable state/city keyword; return canonical key or None."""
    lower = text.lower()
    for alias, key in _ALIASES.items():
        if alias in lower:
            return key
    return None


def build_state_context(state_key: str) -> str:
    """Return a concise procedural context block for injection into system prompts."""
    rules = STATE_RULES.get(state_key)
    if not rules:
        return ""
    fee = rules.get("fee_schedule", {})
    stamp = rules.get("stamp_duty", {})
    local = ", ".join(rules.get("local_acts", [])[:3])
    lines = [
        f"STATE-SPECIFIC RULES — {rules['name']}",
        f"High Court: {rules['hc']} | Filing hours: {rules['hc_filing_hours']}",
        f"Court Fee Act: {rules['court_fee_act']}",
        f"Stamp Duty Act: {rules['stamp_duty_act']}",
        f"Notable local acts: {local}",
        f"Bail notes: {rules['bail_notes']}",
        f"Limitation notes: {rules['limitation_notes']}",
    ]
    if fee:
        fee_lines = "; ".join(f"{k}: {v}" for k, v in list(fee.items())[:4])
        lines.append(f"Court fee schedule (key rates): {fee_lines}")
    if stamp:
        stamp_lines = "; ".join(f"{k}: {v}" for k, v in list(stamp.items())[:3])
        lines.append(f"Stamp duty (key): {stamp_lines}")
    if rules.get("e_filing"):
        lines.append(f"e-Filing portal: {rules.get('e_filing_portal', 'available')}")
    return "\n".join(lines)


def list_states() -> list[str]:
    return [v["name"] for v in STATE_RULES.values()]
