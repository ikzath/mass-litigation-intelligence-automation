"""Synthetic GDPR Art. 82 claimant intake documents for demos and tests.

Deliberately varied: shared data controllers (to create knowledge-graph links),
sensitive data categories, some incidents past the 3-year limitation period,
some missing claimant contact, and one duplicate claimant.
"""

from __future__ import annotations

import os

TEMPLATE = """GDPR DATA BREACH - CLAIMANT INTAKE FORM

Claimant Name: {name}
Email: {email}
Jurisdiction: {jurisdiction}
Data Controller: {controller}
Data Processor(s): {processors}
Type of Breach: {breach}
Categories of Personal Data Affected: {categories}
Date of Incident: {incident}
Date Notified: {notified}
Claimed Damages (EUR): {damages}
Legal Basis: {legal}
Represented by: {rep}

Summary: {summary}
"""

# (name, email, jurisdiction, controller, processors, breach, categories,
#  incident, notified, damages, legal, rep, summary)
_RECORDS = [
    ("Anna Keller", "anna.keller@example.de", "Berlin, Germany", "NordBank AG",
     "CloudHost EU, DataSys GmbH", "Unauthorized access",
     "name, address, financial, bank account", "2024-03-14", "2024-04-02", "2500",
     "Art. 82 GDPR", "Richter & Partner",
     "Claimant's banking data was exposed after attackers accessed NordBank's customer portal."),
    ("Thomas Vogel", "thomas.vogel@example.de", "Berlin, Germany", "NordBank AG",
     "CloudHost EU, DataSys GmbH", "Unauthorized access",
     "name, address, financial, bank account", "2024-03-14", "2024-04-02", "2200",
     "Art. 82 GDPR", "Richter & Partner",
     "Affected in the same NordBank portal breach; reports anxiety over financial fraud risk."),
    ("Sabine Hoffmann", "", "Hamburg, Germany", "NordBank AG",
     "CloudHost EU", "Unauthorized access",
     "name, financial", "2024-03-14", "2024-04-02", "1800",
     "Art. 82 GDPR", "Richter & Partner",
     "Part of the NordBank breach cohort; no direct contact details on file yet."),
    ("Markus Lehmann", "markus.lehmann@example.de", "Cologne, Germany", "Rhein Energie GmbH",
     "MeterData AG", "Data leak",
     "name, address, meter readings", "2023-09-01", "2023-09-20", "900",
     "Art. 82 GDPR", "Kanzlei Baum",
     "Smart-meter dataset was left publicly accessible, exposing consumption and address data."),
    ("Julia Peters", "julia.peters@example.de", "Cologne, Germany", "Rhein Energie GmbH",
     "MeterData AG", "Data leak",
     "name, address, meter readings", "2023-09-01", "2023-09-20", "850",
     "Art. 82 GDPR", "Kanzlei Baum",
     "Same Rhein Energie leak; concerned about profiling from consumption patterns."),
    ("Daniel Fischer", "daniel.fischer@example.de", "Munich, Germany", "BerlinHealth Clinic",
     "MediServe GmbH", "Ransomware",
     "name, health, diagnosis, insurance ID", "2024-06-11", "2024-06-15", "6000",
     "Art. 82 GDPR", "Dr. Wolf Rechtsanwaelte",
     "Ransomware attack encrypted and exfiltrated patient records including diagnoses."),
    ("Laura Schmitt", "laura.schmitt@example.de", "Munich, Germany", "BerlinHealth Clinic",
     "MediServe GmbH", "Ransomware",
     "name, health, diagnosis, insurance ID", "2024-06-11", "2024-06-15", "5500",
     "Art. 82 GDPR", "Dr. Wolf Rechtsanwaelte",
     "Highly sensitive health data exposed in the BerlinHealth ransomware incident."),
    ("Felix Braun", "felix.braun@example.de", "Frankfurt, Germany", "ShopSchnell GmbH",
     "PayFlow Ltd", "Phishing",
     "name, email, payment card", "2025-01-20", "2025-02-01", "700",
     "Art. 82 GDPR", "Kanzlei Baum",
     "Phishing against ShopSchnell staff led to exposure of customer checkout data."),
    ("Nina Wagner", "nina.wagner@example.de", "Frankfurt, Germany", "ShopSchnell GmbH",
     "PayFlow Ltd", "Phishing",
     "name, email, payment card", "2025-01-20", "2025-02-01", "650",
     "Art. 82 GDPR", "Kanzlei Baum",
     "Customer of ShopSchnell affected by the same phishing-driven payment data breach."),
    ("Jens Krueger", "jens.krueger@example.de", "Stuttgart, Germany", "AutoTeile24 AG",
     "none", "Accidental disclosure",
     "name, email, order history", "2025-04-05", "2025-04-10", "400",
     "Art. 82 GDPR", "Richter & Partner",
     "A misdirected email exposed claimant's order history to unrelated recipients."),
    ("Petra Lange", "petra.lange@example.de", "Leipzig, Germany", "FitLife Studios GmbH",
     "none", "Lost device",
     "name, address, health, membership", "2021-02-18", "2021-03-01", "1200",
     "Art. 82 GDPR", "Dr. Wolf Rechtsanwaelte",
     "An unencrypted laptop with member health data was stolen from a FitLife branch."),
    ("Oliver Schulz", "oliver.schulz@example.de", "Dresden, Germany", "TeleConnect GmbH",
     "CallCenter Plus", "Unauthorized access",
     "name, phone, call records", "2020-11-30", "2020-12-20", "1500",
     "Art. 82 GDPR", "Kanzlei Baum",
     "Call-record database accessed by an unauthorized third party several years ago."),
    ("Anna Keller", "anna.keller@example.de", "Berlin, Germany", "NordBank AG",
     "CloudHost EU, DataSys GmbH", "Unauthorized access",
     "name, address, financial, bank account", "2024-03-14", "2024-04-02", "2500",
     "Art. 82 GDPR", "Richter & Partner",
     "Duplicate intake submitted for the NordBank breach (same claimant and controller)."),
    ("Christian Meyer", "christian.meyer@example.de", "Bremen, Germany", "EduPortal e.V.",
     "LearnCloud Inc", "Data leak",
     "name, email, student records", "2024-10-02", "2024-10-18", "0",
     "Art. 82 GDPR", "",
     "Student records were exposed via a misconfigured EduPortal storage bucket."),
    ("Sophie Richter", "sophie.richter@example.de", "Berlin, Germany", "BerlinHealth Clinic",
     "MediServe GmbH", "Ransomware",
     "name, health, diagnosis, insurance ID", "2024-06-11", "2024-06-15", "5800",
     "Art. 82 GDPR", "Dr. Wolf Rechtsanwaelte",
     "Additional claimant in the BerlinHealth ransomware incident with exposed diagnoses."),
]


def _slug(name: str, i: int) -> str:
    base = "".join(c.lower() if c.isalnum() else "_" for c in name).strip("_")
    return f"claim_{i:02d}_{base}.pdf"


def sample_documents() -> list[tuple[str, str]]:
    docs: list[tuple[str, str]] = []
    for i, r in enumerate(_RECORDS, start=1):
        (name, email, juris, controller, processors, breach, categories, incident, notified,
         damages, legal, rep, summary) = r
        text = TEMPLATE.format(
            name=name, email=email or "(not provided)", jurisdiction=juris,
            controller=controller, processors=processors, breach=breach, categories=categories,
            incident=incident, notified=notified, damages=damages, legal=legal,
            rep=rep or "(unrepresented)", summary=summary,
        )
        docs.append((_slug(name, i), text))
    return docs


def write_pdfs(out_dir: str) -> list[str]:
    from fpdf import FPDF

    os.makedirs(out_dir, exist_ok=True)
    paths: list[str] = []
    for filename, text in sample_documents():
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("helvetica", size=11)
        for line in text.split("\n"):
            pdf.multi_cell(0, 6, line)
        path = os.path.join(out_dir, filename)
        pdf.output(path)
        paths.append(path)
    return paths


if __name__ == "__main__":
    here = os.path.dirname(__file__)
    out = os.path.join(here, "..", "sample_data")
    written = write_pdfs(out)
    print(f"Wrote {len(written)} sample PDFs to {os.path.abspath(out)}")
