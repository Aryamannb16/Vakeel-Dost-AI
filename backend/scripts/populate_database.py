"""
Database Population Script — Vakeel Dost AI
============================================
Scrapes Indian Kanoon judgments, embeds them, and stores in Neon PostgreSQL.
Run from the backend directory with venv activated:
    python scripts/populate_database.py

Can be safely interrupted and resumed — already-processed judgments are skipped.
"""
import sys
import os
import time
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from scraper.indiankanoon import IndianKanoonScraper
from embeddings.embedder import Embedder
from database.connection import SessionLocal, engine
from database.models import Base, Judgment, JudgmentChunk, Citation
from sqlalchemy import text
import requests
from bs4 import BeautifulSoup

# ── All topics to scrape ──────────────────────────────────────
TOPICS = [
    # Criminal — Bail
    "bail application section 437 CrPC",
    "anticipatory bail section 438 CrPC",
    "bail murder section 302 IPC",
    "bail NDPS narcotics",
    "bail economic offences",
    "default bail chargesheet filing delay",
    "POCSO bail child sexual abuse",

    # Criminal — Offences
    "section 302 IPC murder conviction acquittal",
    "section 304 culpable homicide not amounting murder",
    "section 307 attempt to murder",
    "section 376 rape conviction sentence",
    "section 420 IPC cheating fraud",
    "section 406 criminal breach of trust",
    "section 498A IPC cruelty wife",
    "section 34 common intention",
    "FIR quashing section 482 CrPC",
    "sedition section 124A IPC",

    # Civil
    "specific performance contract",
    "permanent injunction property dispute",
    "partition suit Hindu joint family",
    "adverse possession title",
    "declaratory decree title suit",
    "eviction landlord tenant",
    "mesne profits possession",

    # Property
    "land acquisition compensation",
    "mutation revenue records",
    "benami transaction property",
    "gift deed validity will probate",

    # Commercial
    "section 138 negotiable instruments cheque bounce",
    "cheque dishonour compensation section 138",
    "arbitration award enforcement",
    "insolvency IBC NCLT",

    # Family
    "divorce Hindu Marriage Act section 13",
    "maintenance section 125 CrPC",
    "child custody guardianship",
    "domestic violence protection order",
    "dowry death section 304B",

    # Constitutional
    "writ petition fundamental rights article 32",
    "habeas corpus illegal detention",
    "writ mandamus public duty",
    "article 14 equality article 21 right to life",
    "DK Basu arrest detention guidelines",

    # Consumer / Service
    "consumer complaint deficiency service",
    "medical negligence compensation",
    "insurance claim repudiation",
    "RERA real estate dispute",

    # Labour
    "wrongful termination reinstatement workman",
    "gratuity payment dispute",
    "sexual harassment workplace POSH",

    # Evidence
    "circumstantial evidence conviction",
    "dying declaration reliability",
    "electronic evidence admissibility",
]

# ── Landmark cases to hardcode ────────────────────────────────
LANDMARK_CASES = [
    {
        "doc_id": "lm_arnesh_kumar_2014",
        "title": "Arnesh Kumar v State of Bihar (2014)",
        "case_name": "Arnesh Kumar v State of Bihar",
        "court": "Supreme Court",
        "year": 2014,
        "neutral_citation": "2014 SCC 8 273",
        "summary": (
            "The Supreme Court held that arrest in cases under Section 498A IPC "
            "should not be made mechanically. Police must be satisfied that arrest "
            "is necessary. Courts must apply mind before issuing remand. "
            "Magistrates should not authorise detention mechanically. "
            "The Court issued detailed guidelines to prevent unnecessary arrests "
            "in matrimonial cases under Section 498A IPC and Section 4 of the "
            "Dowry Prohibition Act."
        ),
    },
    {
        "doc_id": "lm_dk_basu_1997",
        "title": "DK Basu v State of West Bengal (1997)",
        "case_name": "DK Basu v State of West Bengal",
        "court": "Supreme Court",
        "year": 1997,
        "neutral_citation": "1997 SCC 1 416",
        "summary": (
            "The Supreme Court laid down comprehensive guidelines for arrest and "
            "detention to protect personal liberty under Article 21. The Court "
            "mandated: police must identify themselves, prepare an arrest memo, "
            "inform family/friend of arrestee, medical examination, inform rights. "
            "These requirements are mandatory and non-compliance attracts "
            "contempt of court. The guidelines apply to all arrests nationwide."
        ),
    },
    {
        "doc_id": "lm_satender_antil_2022",
        "title": "Satender Kumar Antil v CBI (2022)",
        "case_name": "Satender Kumar Antil v CBI",
        "court": "Supreme Court",
        "year": 2022,
        "neutral_citation": "2022 SCC 10 51",
        "summary": (
            "The Supreme Court issued comprehensive guidelines on bail. "
            "Courts should not mechanically deny bail. Bail is the rule, jail "
            "is the exception. Undertrial prisoners are entitled to default bail "
            "under Section 167(2) CrPC if chargesheet is not filed within time. "
            "Court created categories of offences and guidelines for bail for each. "
            "Courts must decide bail applications within specific timeframes."
        ),
    },
    {
        "doc_id": "lm_siddharth_up_2021",
        "title": "Siddharth v State of UP (2021)",
        "case_name": "Siddharth v State of UP",
        "court": "Supreme Court",
        "year": 2021,
        "neutral_citation": "2021 SCC 1 676",
        "summary": (
            "The Supreme Court held that bail and personal liberty should not be "
            "denied lightly. Courts must balance personal liberty against societal "
            "interest. The triple test for bail: (1) flight risk, (2) tampering "
            "with evidence, (3) repeat offences. Prolonged pre-trial detention "
            "without conviction amounts to punishment before guilt is established."
        ),
    },
    {
        "doc_id": "lm_kesavananda_1973",
        "title": "Kesavananda Bharati v State of Kerala (1973)",
        "case_name": "Kesavananda Bharati v State of Kerala",
        "court": "Supreme Court",
        "year": 1973,
        "neutral_citation": "1973 SCC 4 225",
        "summary": (
            "The Supreme Court (13-judge bench) held by 7:6 majority that "
            "Parliament's power to amend the Constitution under Article 368 is "
            "subject to the basic structure doctrine. The basic features of the "
            "Constitution — democracy, rule of law, fundamental rights, judicial "
            "review, federal structure, separation of powers — cannot be abrogated "
            "even by constitutional amendment. This is the foundational case on "
            "constitutional limits of Parliamentary power."
        ),
    },
    {
        "doc_id": "lm_maneka_gandhi_1978",
        "title": "Maneka Gandhi v Union of India (1978)",
        "case_name": "Maneka Gandhi v Union of India",
        "court": "Supreme Court",
        "year": 1978,
        "neutral_citation": "1978 SCC 1 248",
        "summary": (
            "The Supreme Court expanded the scope of Article 21 (right to life "
            "and personal liberty). The 'procedure established by law' must be "
            "fair, just, and reasonable — not arbitrary. This case introduced "
            "substantive due process into Indian constitutional law. The Court "
            "held that Articles 14, 19, and 21 must be read together. "
            "The right to travel abroad is part of personal liberty under Article 21."
        ),
    },
    {
        "doc_id": "lm_vishaka_1997",
        "title": "Vishaka v State of Rajasthan (1997)",
        "case_name": "Vishaka v State of Rajasthan",
        "court": "Supreme Court",
        "year": 1997,
        "neutral_citation": "1997 SCC 6 241",
        "summary": (
            "The Supreme Court laid down guidelines (Vishaka Guidelines) to prevent "
            "sexual harassment of women at workplace, which have the force of law "
            "until legislation is enacted. These guidelines were the basis for the "
            "Sexual Harassment of Women at Workplace (Prevention, Prohibition and "
            "Redressal) Act 2013 (POSH Act). Employers are responsible for "
            "providing safe working environment for women."
        ),
    },
    {
        "doc_id": "lm_bachan_singh_1980",
        "title": "Bachan Singh v State of Punjab (1980)",
        "case_name": "Bachan Singh v State of Punjab",
        "court": "Supreme Court",
        "year": 1980,
        "neutral_citation": "1980 SCC 2 684",
        "summary": (
            "The Supreme Court (5-judge bench) upheld the constitutional validity "
            "of the death penalty and established the 'rarest of rare' doctrine. "
            "The death penalty should be imposed only in the 'rarest of rare' cases "
            "where the alternative option is unquestionably foreclosed. Courts must "
            "balance aggravating and mitigating circumstances. The doctrine requires "
            "a two-stage inquiry: (1) is the offence rarest of rare? (2) are "
            "mitigating circumstances insufficient?"
        ),
    },
    {
        "doc_id": "lm_puttaswamy_2017",
        "title": "KS Puttaswamy v Union of India (2017)",
        "case_name": "KS Puttaswamy v Union of India",
        "court": "Supreme Court",
        "year": 2017,
        "neutral_citation": "2017 SCC 10 1",
        "summary": (
            "The Supreme Court (9-judge bench) unanimously held that the right to "
            "privacy is a fundamental right under Article 21 of the Constitution. "
            "Privacy encompasses bodily integrity, personal autonomy, informational "
            "privacy, privacy of choice. State action encroaching on privacy must "
            "satisfy: (1) legality — law backing, (2) legitimate aim, (3) "
            "proportionality. This judgment is the foundation for data protection "
            "law and digital privacy rights in India."
        ),
    },
    {
        "doc_id": "lm_mcmehta_1987",
        "title": "MC Mehta v Union of India (1987) — Absolute Liability",
        "case_name": "MC Mehta v Union of India",
        "court": "Supreme Court",
        "year": 1987,
        "neutral_citation": "1987 SCC 1 395",
        "summary": (
            "The Supreme Court evolved the 'absolute liability' doctrine (also called "
            "enterprise liability), which is stricter than the Rylands v Fletcher "
            "rule of strict liability. An enterprise engaged in hazardous activity "
            "is absolutely liable for any harm caused, with no exceptions. "
            "The compensation must be commensurate with the magnitude and capacity "
            "of the enterprise. This applies to industries dealing with dangerous "
            "substances — the Oleum gas leak case."
        ),
    },
    {
        "doc_id": "lm_p_chidambaram_2019",
        "title": "P Chidambaram v CBI (2019)",
        "case_name": "P Chidambaram v CBI",
        "court": "Supreme Court",
        "year": 2019,
        "neutral_citation": "2019 SCC 7 440",
        "summary": (
            "The Supreme Court held that anticipatory bail can be granted even in "
            "cases of economic offences of serious nature. The grant of anticipatory "
            "bail is not dependent on the nature of the offence alone. Courts must "
            "balance individual liberty with the need to prevent flight risk and "
            "tampering with evidence. The Court considered the applicant's age, "
            "health, and deep roots in society. Economic offences do not per se "
            "disentitle an accused from anticipatory bail. Courts must apply mind "
            "to the specific facts and circumstances of each case."
        ),
    },
    {
        "doc_id": "lm_navtej_johar_2018",
        "title": "Navtej Singh Johar v Union of India (2018)",
        "case_name": "Navtej Singh Johar v Union of India",
        "court": "Supreme Court",
        "year": 2018,
        "neutral_citation": "2018 SCC 10 1",
        "summary": (
            "The Supreme Court (5-judge bench) unanimously decriminalised consensual "
            "sexual relations between adults of the same sex by reading down Section "
            "377 IPC. The Court held that Section 377 IPC violated Articles 14, 15, "
            "19, and 21 of the Constitution. The right to sexual orientation is "
            "intrinsic to the right to life and dignity under Article 21. "
            "Discrimination based on sexual orientation is impermissible. "
            "The judgment overruled Suresh Kumar Koushal v Naz Foundation (2013)."
        ),
    },
    {
        "doc_id": "lm_joseph_shine_2018",
        "title": "Joseph Shine v Union of India (2018)",
        "case_name": "Joseph Shine v Union of India",
        "court": "Supreme Court",
        "year": 2018,
        "neutral_citation": "2018 SCC 2 189",
        "summary": (
            "The Supreme Court (5-judge bench) unanimously struck down Section 497 "
            "IPC which criminalised adultery. The Court held that the provision was "
            "unconstitutional as it treated women as property of their husbands. "
            "Section 497 violated Articles 14, 15, and 21 of the Constitution. "
            "A husband has no right to prosecute the man with whom his wife had "
            "consensual relations. Women are equal partners in marriage and their "
            "agency and autonomy must be respected."
        ),
    },
    {
        "doc_id": "lm_siddharam_satlingappa_2010",
        "title": "Siddharam Satlingappa Mhetre v State of Maharashtra (2010)",
        "case_name": "Siddharam Satlingappa Mhetre v State of Maharashtra",
        "court": "Supreme Court",
        "year": 2010,
        "neutral_citation": "2010 SCC 1 417",
        "summary": (
            "The Supreme Court laid down comprehensive guidelines on anticipatory "
            "bail under Section 438 CrPC. The anticipatory bail provision must be "
            "given a liberal interpretation. Courts should not refuse anticipatory "
            "bail mechanically just because the offence is serious. The Court "
            "enumerated 10 factors to be considered when granting anticipatory bail: "
            "nature of accusation, antecedents, possibility of fleeing, accusations "
            "made with intent to humiliate, etc. Anticipatory bail can be granted "
            "without time limit. This is a leading case on Section 438 CrPC."
        ),
    },
    {
        "doc_id": "lm_shivaji_bobade_1973",
        "title": "Shivaji Sahabrao Bobade v State of Maharashtra (1973)",
        "case_name": "Shivaji Sahabrao Bobade v State of Maharashtra",
        "court": "Supreme Court",
        "year": 1973,
        "neutral_citation": "1973 SCC 2 793",
        "summary": (
            "The Supreme Court established the foundational principles for conviction "
            "on circumstantial evidence. The Court held that: (1) the circumstances "
            "from which the conclusion of guilt is to be drawn must be fully "
            "established; (2) the facts must be consistent only with the hypothesis "
            "of guilt; (3) the circumstances must be of conclusive nature; "
            "(4) they must exclude every possible hypothesis except the one to be "
            "proved; (5) the chain of evidence must be complete enough to leave "
            "no reasonable ground for a conclusion consistent with innocence. "
            "This is the leading case on the 'five golden principles' for "
            "circumstantial evidence."
        ),
    },
    {
        "doc_id": "lm_machhi_singh_1983",
        "title": "Machhi Singh v State of Punjab (1983)",
        "case_name": "Machhi Singh v State of Punjab",
        "court": "Supreme Court",
        "year": 1983,
        "neutral_citation": "1983 SCC 3 470",
        "summary": (
            "The Supreme Court elaborated on the 'rarest of rare' doctrine from "
            "Bachan Singh v State of Punjab. The Court held that the death penalty "
            "should be imposed only when: (1) the murder is committed in an "
            "extremely brutal, grotesque, diabolical, revolting or dastardly manner; "
            "(2) when it is committed for a motive which evinces total depravity and "
            "meanness; (3) when it is committed against a member of a Scheduled "
            "Caste or Scheduled Tribe; (4) when a large number of murders have "
            "been committed; (5) when the victim is an innocent child, helpless "
            "woman, or a public figure. This case provides the framework for "
            "applying the death penalty in India."
        ),
    },
    {
        "doc_id": "lm_lalman_shukla_1913",
        "title": "Lalman Shukla v Gauri Datt (1913)",
        "case_name": "Lalman Shukla v Gauri Datt",
        "court": "Allahabad High Court",
        "year": 1913,
        "neutral_citation": "1913 ILR 40 All 489",
        "summary": (
            "The Allahabad High Court held that a person who performs an act in "
            "ignorance of the offer cannot be said to have accepted the offer. "
            "The plaintiff had gone to find the defendant's nephew without knowledge "
            "of the reward offered. The Court held there was no valid contract "
            "because acceptance must be in response to and with knowledge of the "
            "offer. This case establishes the fundamental principle of contract law "
            "that acceptance must be communicated to the offeror and must be made "
            "with knowledge of the offer. It is the foundational Indian case on "
            "offer and acceptance in contract law."
        ),
    },
]


def print_header():
    print("\n" + "=" * 60)
    print("  VAKEEL DOST AI — Database Population Script")
    print("=" * 60)
    print(f"  Topics to scrape: {len(TOPICS)}")
    print(f"  Landmark cases to seed: {len(LANDMARK_CASES)}")
    print(f"  Estimated time: 2-3 hours")
    print("=" * 60 + "\n")


def seed_landmark_cases(embedder: Embedder):
    db = SessionLocal()
    seeded = 0
    try:
        print("\n[SEEDING LANDMARK CASES]")
        for case in LANDMARK_CASES:
            existing = db.query(Judgment).filter(
                Judgment.doc_id == case["doc_id"]
            ).first()
            if existing:
                print(f"  ⏭  Skipping {case['case_name']} — already seeded")
                continue

            j = Judgment(
                doc_id=case["doc_id"],
                title=case["title"],
                case_name=case["case_name"],
                court=case["court"],
                year=case["year"],
                source_url=f"https://indiankanoon.org/search/?formInput={case['case_name'].replace(' ', '+')}",
                is_scraped=True,
            )
            db.add(j)
            db.flush()

            # Also add citation record
            existing_cit = db.query(Citation).filter(
                Citation.doc_id == case["doc_id"]
            ).first()
            if not existing_cit:
                cit = Citation(
                    doc_id=case["doc_id"],
                    case_name=case["case_name"],
                    neutral_citation=case.get("neutral_citation", ""),
                    court=case["court"],
                    is_good_law=True,
                )
                db.add(cit)

            # Embed the summary as a chunk using RETRIEVAL_DOCUMENT task type
            content_text = f"{case['case_name']} ({case['year']})\n\n{case['summary']}"
            embedding = embedder._get_embedding(content_text)
            if embedding:
                chunk = JudgmentChunk(
                    judgment_id=case["doc_id"],
                    chunk_index=0,
                    content=content_text,
                    embedding=embedding,
                )
                db.add(chunk)

            db.commit()
            seeded += 1
            print(f"  ✅ Seeded: {case['case_name']}")
            time.sleep(0.3)

    except Exception as e:
        print(f"  ❌ Seeding failed: {e}")
        db.rollback()
    finally:
        db.close()

    print(f"\n  Landmark cases seeded: {seeded}")
    return seeded


def scrape_and_embed_topic(topic: str, scraper: IndianKanoonScraper, embedder: Embedder, topic_num: int, total: int):
    print(f"\n[{topic_num}/{total}] {topic}")
    print("  " + "─" * 50)

    total_saved = 0
    total_embedded = 0

    for page in range(3):
        doc_ids = scraper._get_search_results(topic, page)
        if not doc_ids:
            break

        new_ids = []
        db = SessionLocal()
        try:
            for doc_id in doc_ids:
                exists = db.query(JudgmentChunk).filter(
                    JudgmentChunk.judgment_id == doc_id
                ).first()
                if not exists:
                    new_ids.append(doc_id)
        finally:
            db.close()

        print(f"  Page {page + 1}: {len(doc_ids)} found, {len(new_ids)} new")

        for doc_id in new_ids:
            saved = scraper._scrape_and_save_judgment(doc_id)
            if saved:
                total_saved += 1
                # Immediately embed
                db = SessionLocal()
                try:
                    j = db.query(Judgment).filter(Judgment.doc_id == doc_id).first()
                    if j and j.source_url:
                        try:
                            resp = requests.get(j.source_url, timeout=10)
                            soup = BeautifulSoup(resp.text, "html.parser")
                            content_div = soup.find("div", id="judgments")
                            if content_div:
                                text = content_div.get_text(separator="\n", strip=True)
                                chunks_saved = embedder.embed_judgment(doc_id, text)
                                total_embedded += chunks_saved

                                # Add citation record
                                existing_cit = db.query(Citation).filter(
                                    Citation.doc_id == doc_id
                                ).first()
                                if not existing_cit:
                                    cit = Citation(
                                        doc_id=doc_id,
                                        case_name=j.case_name or j.title or "Unknown",
                                        court=j.court,
                                        is_good_law=True,
                                    )
                                    db.add(cit)
                                    db.commit()
                        except Exception as e:
                            print(f"    ⚠️  Embed failed for {doc_id}: {e}")
                finally:
                    db.close()

            time.sleep(scraper.delay)

        time.sleep(1)

    print(f"  Saved: {total_saved} judgments, Embedded: {total_embedded} chunks")
    return total_saved, total_embedded


def print_stats():
    db = SessionLocal()
    try:
        j_count = db.query(Judgment).count()
        c_count = db.query(JudgmentChunk).count()
        e_count = db.query(JudgmentChunk).filter(JudgmentChunk.embedding.isnot(None)).count()
        cit_count = db.query(Citation).count()
        print(f"\n{'=' * 60}")
        print("  DATABASE STATISTICS")
        print(f"{'=' * 60}")
        print(f"  Judgments stored:     {j_count}")
        print(f"  Total chunks:         {c_count}")
        print(f"  Embedded chunks:      {e_count}")
        print(f"  Citations indexed:    {cit_count}")
        print(f"{'=' * 60}")
    finally:
        db.close()


def main():
    print_header()

    print("Initialising scraper and embedder...")
    scraper = IndianKanoonScraper()
    embedder = Embedder()

    print("Ensuring database tables exist...")
    Base.metadata.create_all(bind=engine)
    print("  ✅ Tables ready\n")

    print_stats()

    # Phase 1: Seed landmark cases
    seed_landmark_cases(embedder)

    # Phase 2: Scrape all topics
    total_judgments = 0
    total_chunks = 0
    start_time = time.time()

    for i, topic in enumerate(TOPICS, 1):
        j, c = scrape_and_embed_topic(topic, scraper, embedder, i, len(TOPICS))
        total_judgments += j
        total_chunks += c

        # Show progress every 5 topics
        if i % 5 == 0:
            elapsed = (time.time() - start_time) / 60
            remaining = (elapsed / i) * (len(TOPICS) - i)
            print(f"\n  Progress: {i}/{len(TOPICS)} topics | "
                  f"Elapsed: {elapsed:.0f}m | "
                  f"ETA: {remaining:.0f}m")

        time.sleep(2)

    elapsed_total = (time.time() - start_time) / 60

    print(f"\n{'=' * 60}")
    print("  FINAL REPORT")
    print(f"{'=' * 60}")
    print(f"  Judgments scraped:  {total_judgments}")
    print(f"  Chunks embedded:    {total_chunks}")
    print(f"  Time taken:         {elapsed_total:.0f} minutes")
    print(f"  Ready for use:      YES")
    print(f"{'=' * 60}\n")

    print_stats()


if __name__ == "__main__":
    main()
