"""
Statute Seeder — Vakeel Dost AI
================================
Seeds key Indian statute sections into the vector database.
These hardcoded statute summaries ensure the AI can answer
procedure and statutory questions even before the full scrape.

Run from backend/ directory:
    python3 scripts/seed_statutes.py
"""
import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database.connection import SessionLocal, engine
from database.models import Base, Judgment, JudgmentChunk, Citation
from embeddings.embedder import Embedder

STATUTES = [
    # ── CrPC / BNSS ──────────────────────────────────────────────
    {
        "doc_id": "stat_crpc_437",
        "title": "Section 437 CrPC — Bail in non-bailable cases",
        "case_name": "Section 437 Code of Criminal Procedure 1973",
        "court": "Statute",
        "year": 1973,
        "content": (
            "Section 437 CrPC — When bail may be taken in case of non-bailable offence.\n\n"
            "When any person accused of, or suspected of, the commission of any non-bailable "
            "offence is arrested or detained without warrant by an officer in charge of a "
            "police station or appears or is brought before a Court other than the High Court "
            "or Court of Session, he may be released on bail.\n\n"
            "Proviso: Such person shall not be so released if there appear reasonable grounds "
            "for believing that he has been guilty of an offence punishable with death or "
            "imprisonment for life.\n\n"
            "Exception: The court may direct that any person referred to in the provisos "
            "be released on bail if such person is under the age of sixteen years or is a "
            "woman or is sick or infirm.\n\n"
            "Section 437(1) proviso (ii): No person accused of or suspected of the commission "
            "of an offence punishable with death or imprisonment for life shall be released on "
            "bail by an officer in charge of a police station.\n\n"
            "Equivalent under BNSS 2023: Section 480"
        ),
    },
    {
        "doc_id": "stat_crpc_438",
        "title": "Section 438 CrPC — Direction for grant of bail to person apprehending arrest",
        "case_name": "Section 438 Code of Criminal Procedure 1973",
        "court": "Statute",
        "year": 1973,
        "content": (
            "Section 438 CrPC — Direction for grant of bail to person apprehending arrest.\n\n"
            "When any person has reason to believe that he may be arrested on an accusation "
            "of having committed a non-bailable offence, he may apply to the High Court or "
            "the Court of Session for a direction under this section; and that Court may, "
            "if it thinks fit, direct that in the event of such arrest, he shall be released "
            "on bail.\n\n"
            "Factors for considering anticipatory bail: (i) nature and gravity of accusation; "
            "(ii) antecedents of the applicant including the fact as to whether he has previously "
            "undergone imprisonment on conviction by a Court in respect of any cognizable offence; "
            "(iii) possibility of the applicant to flee from justice; (iv) where the accusation "
            "has been made with the object of injuring or humiliating the applicant by having "
            "him so arrested.\n\n"
            "Equivalent under BNSS 2023: Section 482"
        ),
    },
    {
        "doc_id": "stat_crpc_439",
        "title": "Section 439 CrPC — Special powers of High Court or Court of Session regarding bail",
        "case_name": "Section 439 Code of Criminal Procedure 1973",
        "court": "Statute",
        "year": 1973,
        "content": (
            "Section 439 CrPC — Special powers of High Court or Court of Session regarding bail.\n\n"
            "A High Court or Court of Session may direct: (a) that any person accused of an "
            "offence and in custody be released on bail, and if the offence is of the nature "
            "specified in sub-section (3) of section 437, may impose any condition which it "
            "considers necessary for the purposes mentioned in that sub-section; (b) that any "
            "condition imposed by a Magistrate when releasing any person on bail be set aside "
            "or modified.\n\n"
            "A High Court or Court of Session may also direct that any person who has been "
            "released on bail under this Chapter be arrested and commit him to custody.\n\n"
            "The Sessions Court and High Court have wider powers than Magistrate to grant bail "
            "in murder cases, offences punishable with death, and NDPS cases.\n\n"
            "Equivalent under BNSS 2023: Section 483"
        ),
    },
    {
        "doc_id": "stat_crpc_167_2",
        "title": "Section 167(2) CrPC — Default bail on failure to file chargesheet in time",
        "case_name": "Section 167(2) Code of Criminal Procedure 1973",
        "court": "Statute",
        "year": 1973,
        "content": (
            "Section 167(2) CrPC — Default bail (also called statutory bail or compulsive bail).\n\n"
            "The Magistrate may authorise the detention of the accused in such custody as such "
            "Magistrate thinks fit, for a term not exceeding fifteen days in the whole. If he "
            "has no jurisdiction to try the case, he shall transmit the case to the Chief "
            "Judicial Magistrate.\n\n"
            "Proviso: No Magistrate shall authorise detention for more than:\n"
            "- 90 days where investigation relates to offence punishable with death, "
            "imprisonment for life or imprisonment for a term of not less than ten years;\n"
            "- 60 days where investigation relates to any other offence.\n\n"
            "On the expiry of the said period of ninety days, or sixty days, as the case may be, "
            "the accused person shall be released on bail if he is prepared to and does furnish "
            "bail. This is an indefeasible right — the accused MUST be released if chargesheet "
            "not filed within the prescribed period.\n\n"
            "Equivalent under BNSS 2023: Section 187(2)"
        ),
    },
    {
        "doc_id": "stat_crpc_482",
        "title": "Section 482 CrPC — Inherent powers of High Court to quash FIR",
        "case_name": "Section 482 Code of Criminal Procedure 1973",
        "court": "Statute",
        "year": 1973,
        "content": (
            "Section 482 CrPC — Saving of inherent powers of High Court.\n\n"
            "Nothing in this Code shall be deemed to limit or affect the inherent powers of "
            "the High Court to make such orders as may be necessary to give effect to any "
            "order under this Code, or to prevent abuse of the process of any Court or otherwise "
            "to secure the ends of justice.\n\n"
            "Section 482 is used to quash FIRs and criminal proceedings. Grounds for quashing:\n"
            "1. Proceedings are manifestly attended with mala fide;\n"
            "2. Proceedings are maliciously instituted with ulterior motive;\n"
            "3. No cognizable offence is disclosed;\n"
            "4. The uncontroverted allegations do not constitute any offence;\n"
            "5. Allegations made in the FIR do not prima facie constitute any offence;\n"
            "6. The criminal proceedings are an abuse of the process of the court.\n\n"
            "Equivalent under BNSS 2023: Section 528"
        ),
    },
    # ── IPC / BNS ────────────────────────────────────────────────
    {
        "doc_id": "stat_ipc_302",
        "title": "Section 302 IPC — Punishment for Murder",
        "case_name": "Section 302 Indian Penal Code 1860",
        "court": "Statute",
        "year": 1860,
        "content": (
            "Section 302 IPC — Punishment for Murder.\n\n"
            "Whoever commits murder shall be punished with death, or imprisonment for life, "
            "and shall also be liable to fine.\n\n"
            "Section 300 IPC defines murder as culpable homicide amounting to murder when:\n"
            "1. The act is done with the intention of causing death;\n"
            "2. The act is done with the intention of causing bodily injury which the offender "
            "knows to be likely to cause death;\n"
            "3. The act is done with the intention of causing bodily injury and the injury "
            "intended to be inflicted is sufficient in the ordinary course of nature to cause death;\n"
            "4. The person committing the act knows that the act is so imminently dangerous that "
            "it must in all probability cause death or bodily injury as is likely to cause death.\n\n"
            "Bail in Section 302 cases: Bail is not a matter of right in murder cases. "
            "Courts must consider: (1) nature and gravity of charges; (2) possibility of "
            "absconding; (3) danger of evidence being tampered; (4) antecedents of the accused; "
            "(5) period of detention already undergone; (6) safety of witnesses and society.\n\n"
            "Equivalent under BNS 2023: Section 101 (Murder) and Section 103 (Punishment)"
        ),
    },
    {
        "doc_id": "stat_ipc_498a",
        "title": "Section 498A IPC — Cruelty by husband or relatives of husband",
        "case_name": "Section 498A Indian Penal Code 1860",
        "court": "Statute",
        "year": 1860,
        "content": (
            "Section 498A IPC — Husband or relative of husband of a woman subjecting her to cruelty.\n\n"
            "Whoever, being the husband or the relative of the husband of a woman, subjects such "
            "woman to cruelty shall be punished with imprisonment for a term which may extend to "
            "three years and shall also be liable to fine.\n\n"
            "Definition of 'cruelty':\n"
            "(a) Any wilful conduct which is of such a nature as is likely to drive the woman to "
            "commit suicide or to cause grave injury or danger to life, limb or health (whether "
            "mental or physical) of the woman; or\n"
            "(b) Harassment of the woman where such harassment is with a view to coercing her or "
            "any person related to her to meet any unlawful demand for any property or valuable "
            "security or is on account of failure by her or any person related to her to meet such demand.\n\n"
            "Section 498A is a cognizable, non-bailable offence. The accused cannot claim bail "
            "as of right. Arnesh Kumar v State of Bihar (2014) guidelines apply — police must "
            "not make mechanical arrests.\n\n"
            "Equivalent under BNS 2023: Section 85 and 86"
        ),
    },
    {
        "doc_id": "stat_ipc_138_ni",
        "title": "Section 138 Negotiable Instruments Act — Cheque Dishonour",
        "case_name": "Section 138 Negotiable Instruments Act 1881",
        "court": "Statute",
        "year": 1881,
        "content": (
            "Section 138 NI Act — Dishonour of cheque for insufficiency, etc., of funds in account.\n\n"
            "Where any cheque drawn by a person on an account maintained by him with a banker "
            "for payment of any amount of money to another person from out of that account for "
            "the discharge, in whole or in part, of any debt or other liability, is returned by "
            "the bank unpaid, either because of the amount of money standing to the credit of "
            "that account is insufficient to honour the cheque or that it exceeds the amount "
            "arranged to be paid from that account by an agreement made with that bank, such "
            "person shall be deemed to have committed an offence.\n\n"
            "Punishment: Imprisonment up to two years, or fine up to twice the cheque amount, or both.\n\n"
            "Prerequisites for Section 138 complaint:\n"
            "1. The cheque must have been presented within three months of date;\n"
            "2. A legal notice must be sent within 30 days of dishonour;\n"
            "3. Accused must fail to pay within 15 days of receiving notice;\n"
            "4. Complaint must be filed within one month of the cause of action arising.\n\n"
            "Defences available: No legally enforceable debt; cheque given as security; "
            "payment was made; notice not properly served; complaint time-barred."
        ),
    },
    {
        "doc_id": "stat_constitution_21",
        "title": "Article 21 Constitution of India — Right to Life and Personal Liberty",
        "case_name": "Article 21 Constitution of India",
        "court": "Constitution",
        "year": 1950,
        "content": (
            "Article 21 — Protection of life and personal liberty.\n\n"
            "No person shall be deprived of his life or personal liberty except according to "
            "procedure established by law.\n\n"
            "Expanded interpretation by the Supreme Court:\n"
            "After Maneka Gandhi v Union of India (1978), the 'procedure established by law' "
            "must be fair, just, and reasonable — not arbitrary or capricious.\n\n"
            "Right to life under Article 21 includes:\n"
            "- Right to live with human dignity;\n"
            "- Right to livelihood;\n"
            "- Right to health;\n"
            "- Right to education;\n"
            "- Right to privacy (KS Puttaswamy v Union of India, 2017);\n"
            "- Right to a clean environment;\n"
            "- Right to legal aid;\n"
            "- Right to speedy trial;\n"
            "- Right to bail (personal liberty);\n"
            "- Right against custodial torture and death.\n\n"
            "Bail and Article 21: Prolonged pre-trial detention without bail violates Article 21. "
            "Courts must grant bail where continued detention amounts to punishing the accused "
            "before conviction, violating the presumption of innocence."
        ),
    },
    {
        "doc_id": "stat_cpc_order_39",
        "title": "Order 39 CPC — Temporary Injunctions and Interlocutory Orders",
        "case_name": "Order 39 Code of Civil Procedure 1908",
        "court": "Statute",
        "year": 1908,
        "content": (
            "Order 39 CPC — Temporary Injunctions and Interlocutory Orders.\n\n"
            "Rule 1: Cases in which temporary injunction may be granted — The Court may by "
            "order grant a temporary injunction to restrain such act, or make such other order "
            "for the purpose of staying and preventing the wasting, damaging, alienation, sale, "
            "removal or disposition of the property or dispossession of the plaintiff, or "
            "otherwise causing injury to the plaintiff in relation to any property in dispute "
            "in the suit.\n\n"
            "Three-pronged test for temporary injunction (Balance of Convenience):\n"
            "1. Prima facie case: The plaintiff must show a prima facie case in his favour;\n"
            "2. Balance of convenience: The balance of convenience must be in favour of the "
            "plaintiff granting the injunction;\n"
            "3. Irreparable injury: The plaintiff must show that he will suffer irreparable "
            "injury if the injunction is not granted.\n\n"
            "Rule 2: Injunction to restrain repetition or continuance of breach.\n"
            "Rule 3: Before granting injunction, Court to direct notice to opposite party.\n"
            "Rule 4: Order for injunction may be discharged, varied or set aside."
        ),
    },
    {
        "doc_id": "stat_hma_13",
        "title": "Section 13 Hindu Marriage Act — Divorce",
        "case_name": "Section 13 Hindu Marriage Act 1955",
        "court": "Statute",
        "year": 1955,
        "content": (
            "Section 13 Hindu Marriage Act 1955 — Divorce.\n\n"
            "Any marriage solemnised, whether before or after the commencement of this Act, "
            "may, on a petition presented by either the husband or the wife, be dissolved by "
            "a decree of divorce on the ground that the other party:\n\n"
            "Grounds for divorce:\n"
            "(i) has, after the solemnisation of the marriage, had voluntary sexual intercourse "
            "with any person other than his or her spouse (adultery);\n"
            "(ia) has, after the solemnisation of the marriage, treated the petitioner with "
            "cruelty;\n"
            "(ib) has deserted the petitioner for a continuous period of not less than two years "
            "immediately preceding the presentation of the petition;\n"
            "(ii) has ceased to be a Hindu by conversion to another religion;\n"
            "(iii) has been incurably of unsound mind;\n"
            "(iv) has been suffering from a virulent and incurable form of leprosy;\n"
            "(v) has been suffering from venereal disease in a communicable form;\n"
            "(vi) has renounced the world by entering any religious order;\n"
            "(vii) has not been heard of as being alive for a period of seven years.\n\n"
            "Section 13B — Divorce by mutual consent.\n"
            "Both parties may jointly petition for divorce. Must live separately for one year. "
            "Six months cooling off period before second motion. Supreme Court can waive the "
            "cooling off period under Article 142."
        ),
    },
    {
        "doc_id": "stat_crpc_125",
        "title": "Section 125 CrPC — Order for maintenance of wives, children and parents",
        "case_name": "Section 125 Code of Criminal Procedure 1973",
        "court": "Statute",
        "year": 1973,
        "content": (
            "Section 125 CrPC — Order for maintenance of wives, children and parents.\n\n"
            "If any person having sufficient means neglects or refuses to maintain:\n"
            "(a) his wife, unable to maintain herself; or\n"
            "(b) his legitimate or illegitimate minor child, unable to maintain itself; or\n"
            "(c) his legitimate or illegitimate child (not being a married daughter) who has "
            "attained majority, where such child is, by reason of any physical or mental "
            "abnormality or injury unable to maintain itself; or\n"
            "(d) his father or mother, unable to maintain himself or herself,\n"
            "a Magistrate of the first class may, upon proof of such neglect or refusal, "
            "order such person to make a monthly allowance for the maintenance of his wife "
            "or such child, father or mother, at such monthly rate as such Magistrate thinks fit.\n\n"
            "The magistrate may order up to a monthly maintenance amount. "
            "The section applies to all religions (Supreme Court in Shah Bano case).\n"
            "Interim maintenance can be granted pending disposal of main petition.\n\n"
            "Equivalent under BNSS 2023: Section 144"
        ),
    },
]


def seed_statutes(embedder: Embedder):
    db = SessionLocal()
    seeded = 0
    try:
        print(f"\n[SEEDING STATUTE SECTIONS]")
        print(f"  Total sections to seed: {len(STATUTES)}")

        for statute in STATUTES:
            existing = db.query(Judgment).filter(
                Judgment.doc_id == statute["doc_id"]
            ).first()
            if existing:
                print(f"  Skipping {statute['doc_id']} — already seeded")
                continue

            j = Judgment(
                doc_id=statute["doc_id"],
                title=statute["title"],
                case_name=statute["case_name"],
                court=statute["court"],
                year=statute["year"],
                source_url="https://indiacode.nic.in",
                is_scraped=True,
            )
            db.add(j)
            db.flush()

            # Embed content
            embedding = embedder._get_embedding(statute["content"])
            if embedding:
                chunk = JudgmentChunk(
                    judgment_id=statute["doc_id"],
                    chunk_index=0,
                    content=statute["content"],
                    embedding=embedding,
                )
                db.add(chunk)

            db.commit()
            seeded += 1
            print(f"  Seeded: {statute['title'][:60]}")
            time.sleep(0.3)

    except Exception as e:
        print(f"  FAILED: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()

    print(f"\n  Statute sections seeded: {seeded}")
    return seeded


def main():
    print("\n" + "=" * 60)
    print("  VAKEEL DOST AI — Statute Seeder")
    print("=" * 60)

    Base.metadata.create_all(bind=engine)

    embedder = Embedder()
    seeded = seed_statutes(embedder)
    print(f"\nDone. {seeded} statute sections added to vector database.")


if __name__ == "__main__":
    main()
