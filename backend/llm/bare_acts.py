"""
bare_acts.py — Searchable local database of key Indian statutory provisions.
No LLM, no API calls. Pure text lookup.
"""
import re
from typing import Optional

# ── Statutory text database ───────────────────────────────────
# Format: { "ACT_SECTION": { "act": str, "section": str, "title": str, "text": str, "tags": list } }

ACTS_DB = {

    # ══════════════════════════════════════════════════════════
    # CONSTITUTION OF INDIA
    # ══════════════════════════════════════════════════════════

    "CON_14": {
        "act": "Constitution of India", "section": "Article 14",
        "title": "Equality before law",
        "text": "The State shall not deny to any person equality before the law or the equal protection of the laws within the territory of India.",
        "tags": ["fundamental rights", "equality", "discrimination", "state action"],
    },
    "CON_19": {
        "act": "Constitution of India", "section": "Article 19",
        "title": "Protection of certain rights regarding freedom of speech, etc.",
        "text": "(1) All citizens shall have the right— (a) to freedom of speech and expression; (b) to assemble peaceably and without arms; (c) to form associations or unions or co-operative societies; (d) to move freely throughout the territory of India; (e) to reside and settle in any part of the territory of India; and (g) to practise any profession, or to carry on any occupation, trade or business.\n(2) Nothing in sub-clause (a) of clause (1) shall affect the operation of any existing law, or prevent the State from making any law, in so far as such law imposes reasonable restrictions on the exercise of the right conferred by the said sub-clause in the interests of the sovereignty and integrity of India, the security of the State, friendly relations with foreign States, public order, decency or morality, or in relation to contempt of court, defamation or incitement to an offence.",
        "tags": ["fundamental rights", "free speech", "freedom", "reasonable restrictions"],
    },
    "CON_21": {
        "act": "Constitution of India", "section": "Article 21",
        "title": "Protection of life and personal liberty",
        "text": "No person shall be deprived of his life or personal liberty except according to procedure established by law.",
        "tags": ["fundamental rights", "personal liberty", "bail", "due process", "life"],
    },
    "CON_32": {
        "act": "Constitution of India", "section": "Article 32",
        "title": "Remedies for enforcement of rights conferred by this Part",
        "text": "(1) The right to move the Supreme Court by appropriate proceedings for the enforcement of the rights conferred by this Part is guaranteed.\n(2) The Supreme Court shall have power to issue directions or orders or writs, including writs in the nature of habeas corpus, mandamus, prohibition, quo warranto and certiorari, whichever may be appropriate, for the enforcement of any of the rights conferred by this Part.\n(3) Without prejudice to the powers conferred on the Supreme Court by clauses (1) and (2), Parliament may by law empower any other court to exercise within the local limits of its jurisdiction all or any of the powers exercisable by the Supreme Court under clause (2).\n(4) The right guaranteed by this article shall not be suspended except as otherwise provided for by this Constitution.",
        "tags": ["fundamental rights", "supreme court", "writ", "enforcement", "habeas corpus"],
    },
    "CON_136": {
        "act": "Constitution of India", "section": "Article 136",
        "title": "Special leave to appeal by the Supreme Court",
        "text": "(1) Notwithstanding anything in this Chapter, the Supreme Court may, in its discretion, grant special leave to appeal from any judgment, decree, determination, sentence or order in any cause or matter passed or made by any court or tribunal in the territory of India.\n(2) Nothing in clause (1) shall apply to any judgment, determination, sentence or order passed or made by any court or tribunal constituted by or under any law relating to the Armed Forces.",
        "tags": ["SLP", "special leave petition", "supreme court", "appeal"],
    },
    "CON_226": {
        "act": "Constitution of India", "section": "Article 226",
        "title": "Power of High Courts to issue certain writs",
        "text": "(1) Notwithstanding anything in article 32, every High Court shall have power, throughout the territories in relation to which it exercises jurisdiction, to issue to any person or authority, including in appropriate cases, any Government, within those territories directions, orders or writs, including writs in the nature of habeas corpus, mandamus, certiorari, prohibition and quo warranto, for the enforcement of any of the rights conferred by Part III and for any other purpose.\n(2) The power conferred by clause (1) to issue directions, orders or writs to any Government, authority or person may also be exercised by any High Court exercising jurisdiction in relation to the territories within which the cause of action, wholly or in part, arises for the exercise of such power, notwithstanding that the seat of such Government or authority or the residence of such person is not within those territories.",
        "tags": ["high court", "writ petition", "judicial review", "certiorari", "mandamus", "habeas corpus"],
    },
    "CON_227": {
        "act": "Constitution of India", "section": "Article 227",
        "title": "Power of superintendence over all courts by the High Court",
        "text": "(1) Every High Court shall have superintendence over all courts and tribunals throughout the territories in relation to which it exercises jurisdiction.\n(2) Without prejudice to the generality of the foregoing provision, the High Court may— (a) call for returns from such courts; (b) make and issue general rules and prescribe forms for regulating the practice and proceedings of such courts; and (c) prescribe forms in which books, entries and accounts shall be kept by the officers of any such courts.\n(3) The High Court may also settle tables of fees to be allowed to the sheriff and all clerks and officers of such courts and to attorneys, advocates and pleaders practising therein.",
        "tags": ["high court", "superintendence", "revision", "supervisory jurisdiction"],
    },

    # ══════════════════════════════════════════════════════════
    # INDIAN PENAL CODE 1860 / BHARATIYA NYAYA SANHITA 2023
    # ══════════════════════════════════════════════════════════

    "IPC_299": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.99", "section": "Section 299",
        "title": "Culpable homicide",
        "text": "Whoever causes death by doing an act with the intention of causing death, or with the intention of causing such bodily injury as is likely to cause death, or with the knowledge that he is likely by such act to cause death, commits the offence of culpable homicide.\nException — Culpable homicide is not murder if the act is done in the exercise of the right of private defence.\nBNS 2023 equivalent: Section 99.",
        "tags": ["homicide", "culpable homicide", "death", "intention", "knowledge"],
    },
    "IPC_300": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.100", "section": "Section 300",
        "title": "Murder",
        "text": "Except in the cases hereinafter excepted, culpable homicide is murder, if the act by which the death is caused is done—\nFirstly — With the intention of causing death, or\nSecondly — With the intention of causing such bodily injury as the offender knows to be likely to cause the death of the person to whom the harm is caused, or\nThirdly — With the intention of causing bodily injury to any person and the bodily injury intended to be inflicted is sufficient in the ordinary course of nature to cause death, or\nFourthly — With the knowledge that the act is so imminently dangerous that it must, in all probability, cause death, or such bodily injury as is likely to cause death, and without any excuse for incurring the risk of causing death or such injury.\nBNS 2023 equivalent: Section 100.",
        "tags": ["murder", "302", "death", "intention", "knowledge", "rarest of rare"],
    },
    "IPC_302": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.101", "section": "Section 302",
        "title": "Punishment for murder",
        "text": "Whoever commits murder shall be punished with death, or imprisonment for life, and shall also be liable to fine.\nBNS 2023 equivalent: Section 101 — punishment: death or life imprisonment + fine.",
        "tags": ["murder", "punishment", "death penalty", "life imprisonment", "302"],
    },
    "IPC_304": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.105", "section": "Section 304",
        "title": "Punishment for culpable homicide not amounting to murder",
        "text": "Whoever commits culpable homicide not amounting to murder shall be punished—\nWith imprisonment for life, or imprisonment for a term which may extend to ten years, and shall also be liable to fine, if the act by which the death is caused is done with the intention of causing death, or of causing such bodily injury as is likely to cause death;\nWith imprisonment for a term which may extend to ten years, or with fine, or with both, if the act is done with the knowledge that it is likely to cause death, but without any intention to cause death, or to cause such bodily injury as is likely to cause death.\nBNS 2023: Section 105.",
        "tags": ["culpable homicide", "304", "death", "imprisonment", "knowledge"],
    },
    "IPC_304B": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.80", "section": "Section 304B",
        "title": "Dowry death",
        "text": "(1) Where the death of a woman is caused by any burns or bodily injury or occurs under abnormal circumstances within seven years of marriage and it is shown that soon before her death she was subjected to cruelty or harassment by her husband or any relative of her husband for, or in connection with, any demand for dowry, such death shall be called 'dowry death', and such husband or relative shall be deemed to have caused her death.\nExplanation — For the purposes of this sub-section, 'dowry' shall have the same meaning as in section 2 of the Dowry Prohibition Act, 1961.\n(2) Whoever commits dowry death shall be punished with imprisonment for a term which shall not be less than seven years but which may extend to imprisonment for life.\nBNS 2023: Section 80.",
        "tags": ["dowry death", "304B", "marriage", "seven years", "cruelty"],
    },
    "IPC_306": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.108", "section": "Section 306",
        "title": "Abetment of suicide",
        "text": "If any person commits suicide, whoever abets the commission of such suicide, shall be punished with imprisonment of either description for a term which may extend to ten years, and shall also be liable to fine.\nBNS 2023: Section 108.",
        "tags": ["suicide", "abetment", "306", "ten years"],
    },
    "IPC_307": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.109", "section": "Section 307",
        "title": "Attempt to murder",
        "text": "Whoever does any act with such intention or knowledge, and under such circumstances that, if he by that act caused death, he would be guilty of murder, shall be punished with imprisonment of either description for a term which may extend to ten years, and shall also be liable to fine; and, if hurt is caused to any person by such act, the offender shall be punished with imprisonment for life, or with such imprisonment as is hereinbefore mentioned, and shall also be liable to fine.\nBNS 2023: Section 109.",
        "tags": ["attempt to murder", "307", "ten years", "life imprisonment"],
    },
    "IPC_376": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.64", "section": "Section 376",
        "title": "Punishment for rape",
        "text": "(1) Subject to the proviso, whoever, except in the cases provided for in sub-section (2), commits rape, shall be punished with rigorous imprisonment of either description for a term which shall not be less than ten years, but which may extend to imprisonment for life, and shall also be liable to fine.\n(2) Whoever— (a) being a police officer commits rape... (i) shall be punished with rigorous imprisonment for a term which shall not be less than ten years, but which may extend to imprisonment for life, which shall mean imprisonment for the remainder of that person's natural life, and shall also be liable to fine.\nBNS 2023: Section 64 — minimum 10 years, maximum life (natural life).",
        "tags": ["rape", "376", "sexual assault", "rigorous imprisonment", "ten years"],
    },
    "IPC_406": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.316", "section": "Section 406",
        "title": "Punishment for criminal breach of trust",
        "text": "Whoever commits criminal breach of trust shall be punished with imprisonment of either description for a term which may extend to three years, or with fine, or with both.\nBNS 2023: Section 316 — same punishment.",
        "tags": ["criminal breach of trust", "CBT", "406", "three years", "property"],
    },
    "IPC_415": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.318", "section": "Section 415",
        "title": "Cheating",
        "text": "Whoever, by deceiving any person, fraudulently or dishonestly induces the person so deceived to deliver any property to any person, or to consent that any person shall retain any property, or intentionally induces the person so deceived to do or omit to do anything which he would not do or omit if he were not so deceived, and which act or omission causes or is likely to cause damage or harm to that person in body, mind, reputation or property, is said to 'cheat'.\nBNS 2023: Section 318.",
        "tags": ["cheating", "fraud", "deception", "415"],
    },
    "IPC_420": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.318(4)", "section": "Section 420",
        "title": "Cheating and dishonestly inducing delivery of property",
        "text": "Whoever cheats and thereby dishonestly induces the person deceived to deliver any property to any person, or to make, alter or destroy the whole or any part of a valuable security, or anything which is signed or sealed, and which is capable of being converted into a valuable security, shall be punished with imprisonment of either description for a term which may extend to seven years, and shall also be liable to fine.\nBNS 2023: Section 318(4) — same punishment.",
        "tags": ["cheating", "fraud", "420", "seven years", "property delivery"],
    },
    "IPC_463": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.336", "section": "Section 463",
        "title": "Forgery",
        "text": "Whoever makes any false document or false electronic record or part of a document or electronic record, with intent to cause damage or injury, to the public or to any person, or to support any claim or title, or to cause any person to part with property, or to enter into any express or implied contract, or with intent to commit fraud or that fraud may be committed, commits forgery.\nBNS 2023: Section 336.",
        "tags": ["forgery", "false document", "463", "fraud"],
    },
    "IPC_467": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.338", "section": "Section 467",
        "title": "Forgery of valuable security, will, etc.",
        "text": "Whoever forges a document which purports to be a valuable security or a will, or an authority to adopt a son, or which purports to give authority to any person to make or transfer any valuable security, or to receive the principal, interest or dividends thereon, or to receive or deliver any money, moveable property, or valuable security, or any document purporting to be an acquittance or receipt acknowledging the payment of money, or an acquittance or receipt for the delivery of any moveable property or valuable security, shall be punished with imprisonment for life, or with imprisonment of either description for a term which may extend to ten years, and shall also be liable to fine.\nBNS 2023: Section 338.",
        "tags": ["forgery", "467", "valuable security", "life imprisonment", "cheque forgery"],
    },
    "IPC_498A": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.85", "section": "Section 498A",
        "title": "Husband or relative of husband of a woman subjecting her to cruelty",
        "text": "Whoever, being the husband or the relative of the husband of a woman, subjects such woman to cruelty shall be punished with imprisonment for a term which may extend to three years and shall also be liable to fine.\nExplanation — For the purposes of this section, 'cruelty' means—\n(a) any wilful conduct which is of such a nature as is likely to drive the woman to commit suicide or to cause grave injury or danger to life, limb or health (whether mental or physical) of the woman; or\n(b) harassment of the woman where such harassment is with a view to coercing her or any person related to her to meet any unlawful demand for any property or valuable security or is on account of failure by her or any person related to her to meet such demand.\nBNS 2023: Section 85 — same definition, same punishment.",
        "tags": ["498A", "cruelty", "dowry", "matrimonial", "three years", "harassment"],
    },
    "IPC_506": {
        "act": "Indian Penal Code 1860 / BNS 2023 S.351", "section": "Section 506",
        "title": "Punishment for criminal intimidation",
        "text": "Whoever commits the offence of criminal intimidation shall be punished with imprisonment of either description for a term which may extend to two years, or with fine, or with both;\nAnd if the threat be to cause death or grievous hurt, or to cause the destruction of any property by fire, or to cause an offence punishable with death or imprisonment for life, or with imprisonment for a term which may extend to seven years, or to impute unchastity to a woman, shall be punished with imprisonment of either description for a term which may extend to seven years, or with fine, or with both.\nBNS 2023: Section 351.",
        "tags": ["criminal intimidation", "threat", "506", "two years", "seven years"],
    },

    # ══════════════════════════════════════════════════════════
    # CODE OF CRIMINAL PROCEDURE 1973 / BNSS 2023
    # ══════════════════════════════════════════════════════════

    "CRPC_125": {
        "act": "Code of Criminal Procedure 1973 / BNSS 2023 S.144", "section": "Section 125",
        "title": "Order for maintenance of wives, children and parents",
        "text": "(1) If any person having sufficient means neglects or refuses to maintain—\n(a) his wife, unable to maintain herself, or\n(b) his legitimate or illegitimate minor child, whether married or not, unable to maintain itself, or\n(c) his legitimate or illegitimate child (not being a married daughter) who has attained majority, where such child is, by reason of any physical or mental abnormality or injury unable to maintain itself, or\n(d) his father or mother, unable to maintain himself or herself,\na Magistrate of the first class may, upon proof of such neglect or refusal, order such person to make a monthly allowance for the maintenance of his wife or such child, father or mother, at such monthly rate as such Magistrate thinks fit and to pay the same to such person as the Magistrate may from time to time direct.\nBNSS 2023: Section 144 — same provision, enhanced enforcement mechanism.",
        "tags": ["maintenance", "125", "wife", "children", "parents", "monthly allowance"],
    },
    "CRPC_154": {
        "act": "Code of Criminal Procedure 1973 / BNSS 2023 S.173", "section": "Section 154",
        "title": "Information in cognizable cases (FIR)",
        "text": "(1) Every information relating to the commission of a cognizable offence, if given orally to an officer in charge of a police station, shall be reduced to writing by him or under his direction, and be read over to the informant; and every such information, whether given in writing or reduced to writing as aforesaid, shall be signed by the person giving it, and the substance thereof shall be entered in a book to be kept by such officer in such form as the State Government may prescribe in this behalf.\n(1A) A copy of the information as recorded under sub-section (1) shall be given forthwith, free of cost, to the informant.\nBNSS 2023: Section 173 — mandatory e-FIR provisions added, 90 day investigation timeline.",
        "tags": ["FIR", "first information report", "154", "cognizable", "police station"],
    },
    "CRPC_161": {
        "act": "Code of Criminal Procedure 1973 / BNSS 2023 S.180", "section": "Section 161",
        "title": "Examination of witnesses by police",
        "text": "(1) Any police officer making an investigation under this Chapter, or any police officer not below such rank as the State Government may, by general or special order, prescribe in this behalf, acting on the requisition of such officer, may examine orally any person supposed to be acquainted with the facts and circumstances of the case.\n(2) Such person shall be bound to answer truly all questions relating to such case put to him by such officer, other than questions the answers to which would have a tendency to expose him to a criminal charge or to a penalty or forfeiture.\n(3) The police officer may reduce into writing any statement made to him in the course of an examination under this section; and if he does so, he shall make a separate and true record of the statement of each such person whose statement he records.\nBNSS 2023: Section 180.",
        "tags": ["police statement", "161 statement", "investigation", "examination", "witness"],
    },
    "CRPC_162": {
        "act": "Code of Criminal Procedure 1973 / BNSS 2023 S.181", "section": "Section 162",
        "title": "Statements to police not to be signed — Use of statements in evidence",
        "text": "(1) No statement made by any person to a police officer in the course of an investigation under this Chapter, shall, if reduced to writing, be signed by the person making it; nor shall any such statement or any record thereof, whether in a police diary or otherwise, or any part of such statement or record, be used for any purpose, save as hereinafter provided, at any inquiry or trial in respect of any offence under investigation at the time when such statement was made.\nProvided that when any witness is called for the prosecution in such inquiry or trial whose statement has been reduced into writing as aforesaid, any part of his statement, if duly proved, may be used by the accused, and with the permission of the Court, by the prosecution, to contradict such witness in the manner provided by section 145 of the Indian Evidence Act, 1872.\nBNSS 2023: Section 181.",
        "tags": ["162 statement", "cross examination", "contradict", "police statement", "section 145 evidence act"],
    },
    "CRPC_167": {
        "act": "Code of Criminal Procedure 1973 / BNSS 2023 S.187", "section": "Section 167",
        "title": "Procedure when investigation cannot be completed in twenty-four hours",
        "text": "(2) The Magistrate to whom an accused person is forwarded under this section may, whether he has or has not jurisdiction to try the case, from time to time, authorise the detention of the accused in such custody as such Magistrate thinks fit, for a term not exceeding fifteen days in the whole; and if he has no jurisdiction to try the case or send it for trial, and considers further detention unnecessary, he may order the accused to be forwarded to a Magistrate having such jurisdiction:\nProvided that—\n(a) the Magistrate may authorise the detention of the accused person, otherwise than in the custody of the police, beyond the period of fifteen days; if he is satisfied that adequate grounds exist for doing so, but no Magistrate shall authorise the detention of the accused person in custody under this paragraph for a total period exceeding—\n(i) ninety days, where the investigation relates to an offence punishable with death, imprisonment for life or imprisonment for a term of not less than ten years;\n(ii) sixty days, where the investigation relates to any other offence,\nand, on the expiry of the said period of ninety days, or sixty days, as the case may be, the accused person shall be released on bail if he is prepared to and does furnish bail, and every person released on bail under this sub-section shall be deemed to be so released under the provisions of Chapter XXXIII for the purposes of that Chapter.\nBNSS 2023: Section 187.",
        "tags": ["default bail", "167(2)", "60 days", "90 days", "remand", "indefeasible right"],
    },
    "CRPC_227": {
        "act": "Code of Criminal Procedure 1973 / BNSS 2023 S.250", "section": "Section 227",
        "title": "Discharge",
        "text": "If, upon consideration of the record of the case and the documents submitted therewith, and after hearing the submissions of the accused and the prosecution in this behalf, the Judge considers that there is not sufficient ground for proceeding against the accused, he shall discharge the accused and record his reasons for so doing.\nBNSS 2023: Section 250.",
        "tags": ["discharge", "227", "sessions court", "framing of charge", "prima facie"],
    },
    "CRPC_313": {
        "act": "Code of Criminal Procedure 1973 / BNSS 2023 S.351", "section": "Section 313",
        "title": "Power to examine the accused",
        "text": "(1) In every inquiry or trial, for the purpose of enabling the accused personally to explain any circumstances appearing in the evidence against him, the Court—\n(a) may at any stage without previously warning the accused, put such questions to him as the Court considers necessary;\n(b) shall, after the witnesses for the prosecution have been examined and before he is called on for his defence, question him generally on the case.\nBNSS 2023: Section 351.",
        "tags": ["313 statement", "accused examination", "trial", "defence"],
    },
    "CRPC_437": {
        "act": "Code of Criminal Procedure 1973 / BNSS 2023 S.480", "section": "Section 437",
        "title": "When bail may be taken in case of non-bailable offence",
        "text": "(1) When any person accused of, or suspected of, the commission of any non-bailable offence is arrested or detained without warrant by an officer in charge of a police station or appears or is brought before a Court other than the High Court or Court of Session, he may be released on bail, but—\n(i) such person shall not be so released if there appear reasonable grounds for believing that he has been guilty of an offence punishable with death or imprisonment for life;\n(ii) such person shall not be so released if such offence is a cognizable offence and he had been previously convicted of an offence punishable with death, imprisonment for life or imprisonment for seven years or more, or he had been previously convicted on two or more occasions of a cognizable offence punishable with imprisonment for three years or more but not less than seven years.\nProvided that the Court may direct that a person referred to in clause (i) or clause (ii) be released on bail if such person is under the age of sixteen years or is a woman or is sick or infirm.\nBNSS 2023: Section 480.",
        "tags": ["bail", "437", "non-bailable", "magistrate", "death", "life imprisonment"],
    },
    "CRPC_438": {
        "act": "Code of Criminal Procedure 1973 / BNSS 2023 S.482", "section": "Section 438",
        "title": "Direction for grant of bail to person apprehending arrest",
        "text": "(1) Where any person has reason to believe that he may be arrested on accusation of having committed a non-bailable offence, he may apply to the High Court or the Court of Session for a direction under this section that in the event of such arrest he shall be released on bail; and that Court may, after taking into consideration, inter alia, the following factors, namely:—\n(i) the nature and gravity of the accusation;\n(ii) the antecedents of the applicant including the fact as to whether he has previously undergone imprisonment on conviction by a Court in respect of any cognizable offence;\n(iii) the possibility of the applicant to flee from justice; and\n(iv) where the accusation has been made with the object of injuring or humiliating the applicant by having him so arrested,\neither reject the application forthwith or issue an interim direction for the grant of anticipatory bail.\nBNSS 2023: Section 482.",
        "tags": ["anticipatory bail", "438", "pre-arrest bail", "high court", "sessions court"],
    },
    "CRPC_439": {
        "act": "Code of Criminal Procedure 1973 / BNSS 2023 S.483", "section": "Section 439",
        "title": "Special powers of High Court or Court of Session regarding bail",
        "text": "(1) A High Court or Court of Session may direct—\n(a) that any person accused of an offence and in custody be released on bail, and if the offence is of the nature specified in sub-section (3) of section 437, may impose any condition which it considers necessary for the purposes mentioned in that sub-section;\n(b) that any condition imposed by a Magistrate when releasing any person on bail be set aside or modified.\n(2) A High Court or Court of Session may direct that any person who has been released on bail under this Chapter be arrested and commit him to custody.\nBNSS 2023: Section 483.",
        "tags": ["bail", "439", "high court", "sessions court", "cancel bail"],
    },
    "CRPC_482": {
        "act": "Code of Criminal Procedure 1973 / BNSS 2023 S.528", "section": "Section 482",
        "title": "Saving of inherent power of High Court",
        "text": "Nothing in this Code shall be deemed to limit or affect the inherent powers of the High Court to make such orders as may be necessary to give effect to any order under this Code, or to prevent abuse of the process of any Court or otherwise to secure the ends of justice.\nBNSS 2023: Section 528 — same provision.",
        "tags": ["482", "inherent power", "quashing", "high court", "abuse of process", "ends of justice"],
    },

    # ══════════════════════════════════════════════════════════
    # NEGOTIABLE INSTRUMENTS ACT 1881
    # ══════════════════════════════════════════════════════════

    "NI_138": {
        "act": "Negotiable Instruments Act 1881", "section": "Section 138",
        "title": "Dishonour of cheque for insufficiency, etc., of funds in the account",
        "text": "Where any cheque drawn by a person on an account maintained by him with a banker for payment of any amount of money to another person from out of that account for the discharge, in whole or in part, of any debt or other liability, is returned by the bank unpaid, either because of the amount of money standing to the credit of that account is insufficient to honour the cheque or that it exceeds the amount arranged to be paid from that account by an agreement made with that bank, such person shall be deemed to have committed an offence and shall without prejudice to any other provisions of this Act, be punished with imprisonment for a term which may extend to two years, or with fine which may extend to twice the amount of the cheque, or with both:\nProvided that nothing contained in this section shall apply unless—\n(a) the cheque has been presented to the bank within a period of three months from the date on which it is drawn or within the period of its validity, whichever is earlier;\n(b) the payee or the holder in due course of the cheque, as the case may be, makes a demand for the payment of the said amount of money by giving a notice in writing, to the drawer of the cheque, within thirty days of the receipt of information by him from the bank regarding the return of the cheque as unpaid; and\n(c) the drawer of such cheque fails to make the payment of the said amount of money to the payee or, as the case may be, to the holder in due course of the cheque, within fifteen days of the receipt of the said notice.",
        "tags": ["138", "cheque bounce", "dishonour", "negotiable instruments", "30 days", "15 days", "notice"],
    },
    "NI_139": {
        "act": "Negotiable Instruments Act 1881", "section": "Section 139",
        "title": "Presumption in favour of holder",
        "text": "It shall be presumed, unless the contrary is proved, that the holder of a cheque received the cheque of the nature referred to in section 138 for the discharge, in whole or in part, of any debt or other liability.",
        "tags": ["139", "presumption", "burden of proof", "cheque", "debt", "liability"],
    },
    "NI_141": {
        "act": "Negotiable Instruments Act 1881", "section": "Section 141",
        "title": "Offences by companies",
        "text": "(1) If the person committing an offence under section 138 is a company, every person who, at the time the offence was committed, was in charge of, and was responsible to the company for the conduct of the business of the company, as well as the company, shall be deemed to be guilty of the offence and shall be liable to be proceeded against and punished accordingly:\nProvided that nothing contained in this sub-section shall render any person liable to punishment if he proves that the offence was committed without his knowledge, or that he exercised all due diligence to prevent the commission of such offence.\n(2) Notwithstanding anything contained in sub-section (1), where any offence under this Act has been committed by a company and it is proved that the offence has been committed with the consent or connivance of, or is attributable to, any neglect on the part of, any director, manager, secretary or other officer of the company, such director, manager, secretary or other officer shall also be deemed to be guilty of that offence and shall be liable to be proceeded against and punished accordingly.",
        "tags": ["141", "company", "director", "corporate liability", "138", "cheque bounce"],
    },
    "NI_142": {
        "act": "Negotiable Instruments Act 1881", "section": "Section 142",
        "title": "Cognizance of offences",
        "text": "(1) Notwithstanding anything contained in the Code of Criminal Procedure, 1973—\n(a) no court shall take cognizance of any offence punishable under section 138 except upon a complaint, in writing, made by the payee or, as the case may be, the holder in due course of the cheque;\n(b) such complaint is made within one month of the date on which the cause of action arises under clause (c) of the proviso to section 138;\n(c) no court inferior to that of a Metropolitan Magistrate or a Judicial Magistrate of the first class shall try any offence punishable under section 138.\n(2) The offence under section 138 shall be enquired into and tried only by a court within whose local jurisdiction—\n(a) if the cheque is delivered for collection through an account, the branch of the bank where the payee or the holder in due course, as the case may be, maintains the account, is situated; or\n(b) if the cheque is presented for payment by the payee or holder in due course, otherwise through an account, the branch of the drawee bank where the drawer maintains the account, is situated.",
        "tags": ["142", "cognizance", "complaint", "one month", "limitation", "jurisdiction", "magistrate"],
    },

    # ══════════════════════════════════════════════════════════
    # HINDU MARRIAGE ACT 1955
    # ══════════════════════════════════════════════════════════

    "HMA_13": {
        "act": "Hindu Marriage Act 1955", "section": "Section 13",
        "title": "Divorce",
        "text": "(1) Any marriage solemnised, whether before or after the commencement of this Act, may, on a petition presented by either the husband or the wife, be dissolved by a decree of divorce on the ground that the other party—\n(i) has, after the solemnisation of the marriage, had voluntary sexual intercourse with any person other than his or her spouse; or\n(ia) has, after the solemnisation of the marriage, treated the petitioner with cruelty; or\n(ib) has deserted the petitioner for a continuous period of not less than two years immediately preceding the presentation of the petition; or\n(ii) has ceased to be a Hindu by conversion to another religion; or\n(iii) has been incurably of unsound mind, or has been suffering continuously or intermittently from mental disorder of such a kind and to such an extent that the petitioner cannot reasonably be expected to live with the respondent; or\n(v) has been suffering from venereal disease in a communicable form; or\n(vi) has renounced the world by entering any religious order; or\n(vii) has not been heard of as being alive for a period of seven years or more by those persons who would naturally have heard of it, had that party been alive.",
        "tags": ["divorce", "13", "cruelty", "desertion", "adultery", "grounds", "HMA"],
    },
    "HMA_13B": {
        "act": "Hindu Marriage Act 1955", "section": "Section 13-B",
        "title": "Divorce by mutual consent",
        "text": "(1) Subject to the provisions of this Act a petition for dissolution of marriage by a decree of divorce may be presented to the district court by both the parties to a marriage together, whether such marriage was solemnised before or after the commencement of the Marriage Laws (Amendment) Act, 1976, on the ground that they have been living separately for a period of one year or more, that they have not been able to live together and that they have mutually agreed that the marriage should be dissolved.\n(2) On the motion of both the parties made not earlier than six months after the date of the presentation of the petition referred to in sub-section (1) and not later than eighteen months after the said date, if the petition is not withdrawn in the meantime, the court shall, on being satisfied, after hearing the parties and after making such inquiry as it thinks fit, that a marriage has been solemnised and that the averments in the petition are true, pass a decree of divorce declaring the marriage to be dissolved with effect from the date of the decree.",
        "tags": ["divorce", "13B", "mutual consent", "six months", "cooling period", "Amardeep Singh"],
    },
    "HMA_24": {
        "act": "Hindu Marriage Act 1955", "section": "Section 24",
        "title": "Maintenance pendente lite and expenses of proceedings",
        "text": "Where in any proceeding under this Act it appears to the court that either the wife or the husband, as the case may be, has no independent income sufficient for her or his support and the necessary expenses of the proceeding, it may, on the application of the wife or the husband, order the respondent to pay to the petitioner the expenses of the proceeding, and monthly during the proceeding such sum as, having regard to the petitioner's own income and the income of the respondent, it may seem to the court to be reasonable.\nProvided that the application for the payment of the expenses of the proceeding and such monthly sum as aforesaid, shall, as far as possible, be disposed of within sixty days from the date of service of notice on the wife or the husband, as the case may be.",
        "tags": ["maintenance", "24", "pendente lite", "interim maintenance", "alimony", "sixty days"],
    },
    "HMA_25": {
        "act": "Hindu Marriage Act 1955", "section": "Section 25",
        "title": "Permanent alimony and maintenance",
        "text": "(1) Any court exercising jurisdiction under this Act may, at the time of passing any decree or at any time subsequent thereto, on application made to it for the purpose by either the wife or the husband, as the case may be, order that the respondent shall pay to the applicant for her or his maintenance and support such gross sum or such monthly or periodical sum for a term not exceeding the life of the applicant as, having regard to the respondent's own income and other property, if any, the income and other property of the applicant, the conduct of the parties and other circumstances of the case, it may seem to the court to be just, and any such payment may be secured, if necessary, by a charge on the immoveable property of the respondent.",
        "tags": ["alimony", "permanent alimony", "25", "maintenance", "divorce", "gross sum"],
    },

    # ══════════════════════════════════════════════════════════
    # PROTECTION OF WOMEN FROM DOMESTIC VIOLENCE ACT 2005
    # ══════════════════════════════════════════════════════════

    "PWDVA_3": {
        "act": "Protection of Women from Domestic Violence Act 2005", "section": "Section 3",
        "title": "Definition of domestic violence",
        "text": "For the purposes of this Act, any act, omission or commission or conduct of the respondent shall constitute 'domestic violence' in case it—\n(a) harms or injures or endangers the health, safety, life, limb or well-being, whether mental or physical, of the aggrieved person or tends to do so and includes causing physical abuse, sexual abuse, verbal and emotional abuse and economic abuse; or\n(b) harasses, harms, injures or endangers the aggrieved person with a view to coerce her or any other person related to her to meet any unlawful demand for any dowry or other property or valuable security; or\n(c) has the effect of threatening the aggrieved person or any person related to her by any conduct mentioned in clause (a) or clause (b); or\n(d) otherwise injures or causes harm, whether physical or mental, to the aggrieved person.",
        "tags": ["domestic violence", "definition", "physical abuse", "emotional abuse", "economic abuse", "sexual abuse"],
    },
    "PWDVA_18": {
        "act": "Protection of Women from Domestic Violence Act 2005", "section": "Section 18",
        "title": "Protection orders",
        "text": "The Magistrate may, after giving the aggrieved person and the respondent an opportunity of being heard and on being prima facie satisfied that domestic violence has taken place or is likely to take place, pass a protection order in favour of the aggrieved person and prohibit the respondent from—\n(a) committing any act of domestic violence;\n(b) aiding or abetting in the commission of acts of domestic violence;\n(c) entering the place of employment of the aggrieved person or, if the person aggrieved is a child, its school or any other place frequented by the aggrieved person;\n(d) attempting to communicate in any form, whatsoever, with the aggrieved person, including personal, oral or written or electronic or telephonic contact;\n(e) alienating any assets, operating bank lockers or bank accounts used or held or enjoyed by both the parties, jointly by the aggrieved person and the respondent or singly by the respondent, including her stridhan or any other property held either jointly by the parties or separately by them without the leave of the Magistrate;\n(f) causing violence to the dependants, other relatives or any person who give the aggrieved person assistance from domestic violence;\n(g) committing any other act as specified in the protection order.",
        "tags": ["protection order", "18", "domestic violence", "restrain", "communication ban"],
    },
    "PWDVA_19": {
        "act": "Protection of Women from Domestic Violence Act 2005", "section": "Section 19",
        "title": "Residence orders",
        "text": "(1) While disposing of an application under sub-section (1) of section 12, the Magistrate may, on being satisfied that domestic violence has taken place, pass a residence order—\n(a) restraining the respondent from dispossessing or in any other manner disturbing the possession of the aggrieved person from the shared household, whether or not the respondent has a legal or equitable interest in the shared household;\n(b) directing the respondent to remove himself from the shared household;\n(c) restraining the respondent or any of his relatives from entering any portion of the shared household in which the aggrieved person resides;\n(d) restraining the respondent from alienating or disposing off the shared household or encumbering the same;\n(e) restraining the respondent from renouncing his rights in the shared household except with the leave of the Magistrate; or\n(f) directing the respondent to secure same level of alternate accommodation for the aggrieved person as enjoyed by her in the shared household or to pay rent for the same, if the circumstances so require.",
        "tags": ["residence order", "19", "shared household", "dispossession", "domestic violence"],
    },
    "PWDVA_20": {
        "act": "Protection of Women from Domestic Violence Act 2005", "section": "Section 20",
        "title": "Monetary reliefs",
        "text": "(1) While disposing of an application under sub-section (1) of section 12, the Magistrate may direct the respondent to pay monetary relief to meet the expenses incurred and losses suffered by the aggrieved person and any child of the aggrieved person as a result of the domestic violence and such relief may include—\n(a) the loss of earnings;\n(b) the medical expenses;\n(c) the loss caused due to the destruction, damage or removal of any property from the control of the aggrieved person; and\n(d) the maintenance for the aggrieved person as well as her children, if any, including an order under or in addition to an order of maintenance under section 125 of the Code of Criminal Procedure, 1973 or any other law for the time being in force.",
        "tags": ["monetary relief", "20", "maintenance", "domestic violence", "expenses", "losses"],
    },

    # ══════════════════════════════════════════════════════════
    # LIMITATION ACT 1963
    # ══════════════════════════════════════════════════════════

    "LIM_3": {
        "act": "Limitation Act 1963", "section": "Section 3",
        "title": "Bar of limitation",
        "text": "(1) Subject to the provisions contained in sections 4 to 24 (inclusive), every suit instituted, appeal preferred, and application made after the prescribed period shall be dismissed, although limitation has not been set up as a defence.\n(2) For the purposes of this Act—\n(a) a suit is instituted, in an ordinary case, when the plaint is presented to the proper officer; in the case of a pauper, when his application for leave to sue as a pauper is made; and in the case of a claim against a company which is being wound up by the court, when the claimant first sends in his claim to the official liquidator.",
        "tags": ["limitation", "bar", "time limit", "dismissal", "prescribed period"],
    },
    "LIM_5": {
        "act": "Limitation Act 1963", "section": "Section 5",
        "title": "Extension of prescribed period in certain cases",
        "text": "Any appeal or any application, other than an application under any of the provisions of Order XXI of the Code of Civil Procedure, 1908, may be admitted after the prescribed period, if the appellant or the applicant satisfies the court that he had sufficient cause for not preferring the appeal or making the application within such period.\nExplanation — The fact that the appellant or the applicant was misled by any order, practice or judgment of the High Court in ascertaining or computing the prescribed period may be a sufficient cause within the meaning of this section.",
        "tags": ["condonation of delay", "limitation", "sufficient cause", "appeal", "section 5"],
    },

    # ══════════════════════════════════════════════════════════
    # CIVIL PROCEDURE CODE 1908
    # ══════════════════════════════════════════════════════════

    "CPC_O37": {
        "act": "Code of Civil Procedure 1908", "section": "Order 37",
        "title": "Summary Procedure",
        "text": "Rule 1. Courts and classes of suits to which the Order is to apply — (1) This Order shall apply to the following Courts, namely: (a) High Courts, City Civil Courts and Courts of Small Causes; and (b) other Courts. (2) Subject to the provisions of sub-rule (1), the Order applies to the following classes of suits, namely: (a) suits upon bills of exchange, hundies and promissory notes; (b) suits in which the plaintiff seeks only to recover a debt or liquidated demand in money payable by the defendant, with or without interest, arising— (i) on a written contract, or (ii) on an enactment, where the sum sought to be recovered is a fixed sum of money or in the nature of a debt other than a penalty; or (iii) on a guarantee, where the claim against the principal is in respect of a debt or liquidated demand only.\nRule 2. Institution of summary suits — (1) A suit, to which this Order applies, may, if the plaintiff desires to proceed hereunder, be instituted by presenting a plaint... The defendant shall not defend the suit unless he obtains leave from the Court to defend... (2) The defendant may, within ten days from the service of such summons for judgment, apply to the Court for leave to defend the suit, and leave to defend may be granted to him unconditionally or upon such terms as may appear to the Court or Judge to be just.",
        "tags": ["order 37", "summary suit", "leave to defend", "ten days", "liquidated demand", "written contract"],
    },

    # ══════════════════════════════════════════════════════════
    # INDIAN EVIDENCE ACT 1872 / BHARATIYA SAKSHYA ADHINIYAM 2023
    # ══════════════════════════════════════════════════════════

    "IEA_45": {
        "act": "Indian Evidence Act 1872 / BSA 2023 S.39", "section": "Section 45",
        "title": "Opinions of experts",
        "text": "When the Court has to form an opinion upon a point of foreign law, or of science, or art, or as to identity of handwriting or finger impressions, the opinions upon that point of persons specially skilled in such foreign law, science or art, or in questions as to identity of handwriting or finger impressions are relevant facts. Such persons are called experts.\nBSA 2023: Section 39.",
        "tags": ["expert opinion", "45", "forensic", "handwriting", "fingerprint", "evidence"],
    },
    "IEA_65B": {
        "act": "Indian Evidence Act 1872 / BSA 2023 S.63", "section": "Section 65B",
        "title": "Admissibility of electronic records",
        "text": "(1) Notwithstanding anything contained in this Act, any information contained in an electronic record which is printed on a paper, stored, recorded or copied in optical or magnetic media produced by a computer (hereinafter referred to as the computer output) shall be deemed to be also a document, if the conditions mentioned in this section are satisfied in relation to the information and computer in question and shall be admissible in any proceedings, without further proof or production of the original, as evidence of any contents of the original or of any fact stated therein of which direct evidence would be admissible.\n(4) In any proceedings where it is desired to give a statement in evidence by virtue of this section, a certificate doing any of the following things, that is to say,— (a) identifying the electronic record containing the statement and describing the manner in which it was produced; (b) giving such particulars of any device involved in the production of that electronic record as may be appropriate for the purpose of showing that the electronic record was produced by a computer; (c) dealing with any of the matters to which the conditions mentioned in sub-section (2) relate, and purporting to be signed by a person occupying a responsible official position in relation to the operation of the relevant device or the management of the relevant activities (whichever is appropriate) shall be evidence of any matter stated in the certificate.\nBSA 2023: Section 63.",
        "tags": ["65B", "electronic evidence", "certificate", "admissibility", "WhatsApp", "email", "CCTV"],
    },
    "IEA_101": {
        "act": "Indian Evidence Act 1872 / BSA 2023 S.97", "section": "Section 101",
        "title": "Burden of proof",
        "text": "Whoever desires any Court to give judgment as to any legal right or liability dependent on the existence of facts which he asserts, must prove that those facts exist. When a person is bound to prove the existence of any fact, it is said that the burden of proof lies on that person.\nBSA 2023: Section 97.",
        "tags": ["burden of proof", "101", "onus", "evidence"],
    },
    "IEA_114": {
        "act": "Indian Evidence Act 1872 / BSA 2023 S.117", "section": "Section 114",
        "title": "Court may presume existence of certain facts",
        "text": "The Court may presume the existence of any fact which it thinks likely to have happened, regard being had to the common course of natural events, human conduct and public and private business, in their relation to the facts of the particular case.\nThe Court may presume— (a) that a man who is in possession of stolen goods soon after the theft is either the thief or has received the goods knowing them to be stolen, unless he can account for his possession; (e) that judicial and official acts have been regularly performed; (f) that the common course of business has been followed in particular cases; (g) that evidence which could be and is not produced would, if produced, be unfavourable to the person who withholds it.\nBSA 2023: Section 117.",
        "tags": ["presumption", "114", "stolen goods", "withholding evidence", "court may presume"],
    },

    # ══════════════════════════════════════════════════════════
    # MOTOR VEHICLES ACT 1988
    # ══════════════════════════════════════════════════════════

    "MVA_166": {
        "act": "Motor Vehicles Act 1988", "section": "Section 166",
        "title": "Application for compensation",
        "text": "(1) An application for compensation arising out of an accident of the nature specified in sub-section (1) of section 165 may be made—\n(a) by the person who has sustained the injury; or\n(b) by the owner of the property; or\n(c) where death has resulted from the accident, by all or any of the legal representatives of the deceased; or\n(d) by any agent duly authorised by the person injured or all or any of the legal representatives of the deceased, as the case may be:\nProvided that where all the legal representatives of the deceased have not joined in any such application for compensation, the application shall be made on behalf of or for the benefit of all the legal representatives of the deceased and the legal representatives who have not so joined, shall be impleaded as respondents to the application.",
        "tags": ["MACT", "166", "compensation", "accident", "legal heirs", "motor vehicle"],
    },
}


# ── Search functions ──────────────────────────────────────────

def _score(entry: dict, query_lower: str, query_words: list) -> float:
    score = 0.0
    section_lower = entry["section"].lower()
    title_lower = entry["title"].lower()
    text_lower = entry["text"].lower()
    tags = [t.lower() for t in entry["tags"]]
    act_lower = entry["act"].lower()

    # Exact section number hit
    for part in query_lower.split():
        if part in section_lower:
            score += 5.0

    # Title match
    for w in query_words:
        if w in title_lower:
            score += 2.0

    # Tag match
    for w in query_words:
        for tag in tags:
            if w in tag:
                score += 1.5

    # Act name match
    for w in query_words:
        if w in act_lower:
            score += 1.0

    # Text match
    for w in query_words:
        if w in text_lower:
            score += 0.5

    return score


def search_acts(query: str, top_k: int = 5) -> list[dict]:
    """
    Search the bare acts database. Returns list of matching entries with score.
    """
    q = query.lower().strip()
    words = [w for w in re.split(r'\W+', q) if len(w) > 2]

    # Direct section lookup: "section 302", "s.438", "art 21", "article 226"
    direct_patterns = [
        r'\b(?:section|s\.?)\s*(\d+[a-zA-Z]*)\b',
        r'\b(?:article|art\.?)\s*(\d+[a-zA-Z]*)\b',
        r'\border\s*(\d+)\b',
    ]
    direct_matches = []
    for pat in direct_patterns:
        for m in re.finditer(pat, q, re.IGNORECASE):
            direct_matches.append(m.group(1).upper())

    results = []
    for key, entry in ACTS_DB.items():
        score = _score(entry, q, words)

        # Boost for direct section number match
        for sec_num in direct_matches:
            if sec_num in entry["section"].upper().replace(" ", ""):
                score += 10.0

        if score > 0:
            results.append({**entry, "_score": score, "_key": key})

    results.sort(key=lambda x: x["_score"], reverse=True)
    return results[:top_k]


def get_section(act_key: str) -> Optional[dict]:
    """Get a section by its internal key (e.g., 'IPC_302', 'CRPC_482')."""
    return ACTS_DB.get(act_key.upper())


def list_acts() -> list[str]:
    """Return unique Act names in the database."""
    return sorted(set(e["act"] for e in ACTS_DB.values()))


def stats() -> dict:
    return {
        "total_sections": len(ACTS_DB),
        "acts": list_acts(),
    }
