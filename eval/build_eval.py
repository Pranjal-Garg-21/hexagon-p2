#!/usr/bin/env python3
"""Source of truth for the evaluation set. Run: python eval/build_eval.py  -> eval/questions.jsonl

Gold labels are passage-level (doc_id, page, verbatim quote), not chunk IDs, so they stay
valid when chunk size changes. scripts/verify_eval.py checks every quote against the corpus.
"""
import json
from pathlib import Path

def G(doc, page, quote):
    return {"doc_id": doc, "page": page, "quote": quote}

Q = []
def add(qid, typ, question, answer, gold, **extra):
    Q.append({"id": qid, "type": typ, "answerable": True, "question": question,
              "reference_answer": answer, "gold": gold, **extra})

def unans(qid, typ, question, why, related, absence):
    Q.append({"id": qid, "type": typ, "answerable": False, "question": question,
              "reference_answer": None, "gold": [], "why_unanswerable": why,
              "related_docs": related, "absence_check": absence})

# ---------------- single-document, answerable ----------------
add("Q01", "list", "What are the major phases of the incident response process in NIST SP 800-61 Revision 2?",
    "Preparation; detection and analysis; containment, eradication and recovery; and post-incident activity.",
    [G("800-61r2", 31, "This section describes the major phases of the incident response process - preparation, detection and analysis, containment, eradication and recovery, and post-incident activity - in detail.")])
add("Q02", "list", "What criteria does SP 800-61r2 list for determining the appropriate containment strategy?",
    "Potential damage to and theft of resources; need for evidence preservation; service availability; time and resources needed; effectiveness of the strategy; and duration of the solution.",
    [G("800-61r2", 45, "Criteria for determining the appropriate strategy include: - Potential damage to and theft of resources - Need for evidence preservation - Service availability")])
add("Q03", "definition", "What does the second zero trust tenet in SP 800-207 say about network location?",
    "All communication is secured regardless of network location; network location alone does not imply trust.",
    [G("800-207", 15, "All communication is secured regardless of network location. Network location alone does not imply trust.")])
add("Q04", "list", "What are the six Functions of the NIST Cybersecurity Framework 2.0 Core?",
    "Govern, Identify, Protect, Detect, Respond, and Recover.",
    [G("CSF-2.0", 8, "The CSF Core Functions - GOVERN, IDENTIFY, PROTECT, DETECT, RESPOND, and RECOVER - organize cybersecurity outcomes at their highest level.")])
add("Q05", "list", "According to SP 800-61r3, which CSF 2.0 Functions help organizations prevent incidents and prepare to handle them?",
    "Govern, Identify, and Protect.",
    [G("800-61r3", 9, "Govern, Identify, and Protect help organizations prevent some incidents, prepare to handle incidents that do occur, reduce the impact of those incidents")])
add("Q06", "definition", "According to SP 800-88r1, what is the difference between the Purge and Destroy sanitization categories?",
    "Both render Target Data recovery infeasible using state of the art laboratory techniques, but Destroy also makes the media unusable for storing data afterwards.",
    [G("800-88r1", 18, "Purge applies physical or logical techniques that render Target Data recovery infeasible using state of the art laboratory techniques."),
     G("800-88r1", 18, "Destroy renders Target Data recovery infeasible using state of the art laboratory techniques and results in the subsequent inability to use the media for storage of data.")])
add("Q07", "list", "What are the phases of the forensic process described in SP 800-86?",
    "Collection, examination, analysis, and reporting.",
    [G("800-86", 25, "This section describes the basic phases of the forensic process: collection, examination, analysis, and reporting.")])
add("Q08", "numeric", "By what date does SP 800-52r2 require government TLS servers and clients to support TLS 1.3?",
    "January 1, 2024.",
    [G("800-52r2", 4, "requires support for TLS 1.3 by January 1, 2024.")])
add("Q09", "numeric", "Per SP 800-57 Part 1 Rev. 5, what is the maximum security strength in bits of a signature that uses SHA-256 with a 2048-bit RSA key?",
    "112 bits, because a 2048-bit RSA key cannot provide more than 112 bits of security strength.",
    [G("800-57p1r5", 71, "if SHA-256 is used with RSA and a 2048-bit key, the combination can provide no more than 112 bits of security")])
add("Q10", "list", "What are the four practice groups of the Secure Software Development Framework (SSDF) in SP 800-218?",
    "Prepare the Organization (PO), Protect the Software (PS), Produce Well-Secured Software (PW), and Respond to Vulnerabilities (RV).",
    [G("800-218", 13, "The practices are organized into four groups: 1. Prepare the Organization (PO)"),
     G("800-218", 13, "Protect the Software (PS)"),
     G("800-218", 13, "Produce Well-Secured Software (PW)"),
     G("800-218", 13, "Respond to Vulnerabilities (RV)")])
add("Q11", "list", "What are the four core functions of the NIST AI Risk Management Framework?",
    "Govern, Map, Measure, and Manage.",
    [G("AI-100-1", 5, "Functions organize AI risk management activities at their highest level to govern, map, measure, and manage AI risks.")])
add("Q12", "numeric", "In FIPS 203, which ML-KEM parameter set is associated with security category 3?",
    "ML-KEM-768.",
    [G("FIPS-203", 23, "ML-KEM-768 (security category 3)")])
add("Q13", "list", "Which classes of attacks against predictive AI (PredAI) systems does NIST AI 100-2 E2025 cover?",
    "Evasion, poisoning, and privacy attacks.",
    [G("AI-100-2e2025", 15, "Evasion, poisoning, and privacy attacks for PredAI systems")])
add("Q14", "list", "What are the primary classes of detection methodologies used by IDPS technologies in SP 800-94?",
    "Signature-based, anomaly-based, and stateful protocol analysis.",
    [G("800-94", 17, "signature-based, anomaly-based, and stateful protocol analysis")])
add("Q15", "definition", "In SP 800-122, what does the 'identifiability' factor mean when determining the PII confidentiality impact level?",
    "How easily PII can be used to identify specific individuals; for example an SSN uniquely identifies a person whereas a telephone area code identifies a set of people.",
    [G("800-122", 8, "Identifiability. Organizations should evaluate how easily PII can be used to identify specific individuals.")])
add("Q16", "numeric", "Into how many families are the controls in SP 800-53 Rev. 5 organized?",
    "20 families.",
    [G("800-53r5", 35, "controls are organized into 20 families.")])
add("Q17", "control-lookup", "What must the incident handling capability required by control IR-4 in SP 800-53 Rev. 5 include?",
    "It must be consistent with the incident response plan and include preparation, detection and analysis, containment, eradication, and recovery.",
    [G("800-53r5", 179, "Implement an incident handling capability for incidents that is consistent with the incident response plan and includes preparation, detection and analysis, containment, eradication, and recovery;")])
add("Q18", "control-lookup", "When must system media be sanitized according to control MP-6 in SP 800-53 Rev. 5?",
    "Prior to disposal, release out of organizational control, or release for reuse.",
    [G("800-53r5", 201, "Sanitize [Assignment: organization-defined system media] prior to disposal, release out of organizational control, or release for reuse")])
add("Q19", "control-lookup", "What does the AC-2 account management control in SP 800-53 Rev. 5 require regarding the types of accounts allowed and account managers?",
    "Define and document the types of accounts allowed and specifically prohibited for use within the system, and assign account managers.",
    [G("800-53r5", 46, "Define and document the types of accounts allowed and specifically prohibited for use within the system; b. Assign account managers;")])
add("Q20", "definition", "Which concepts does SP 800-63-3 use in place of a single 'level of assurance' (LOA)?",
    "Separate levels for identity assurance (IAL), authenticator assurance (AAL), and federation assurance (FAL), selected as distinct options.",
    [G("800-63-3", 8, "agencies will select IAL, AAL, and FAL as distinct options")])
add("Q21", "definition", "How does SP 800-63-4 characterize the confidence provided by Authenticator Assurance Level 3 (AAL3)?",
    "Very high confidence that the claimant controls authenticators bound to the subscriber account; based on proof of possession of a key via a cryptographic protocol plus an activation factor or password.",
    [G("800-63-4", 46, "AAL3 provides very high confidence that the claimant controls authenticators that are bound to the subscriber account.")])
add("Q22", "list", "What are the first four steps of the contingency planning process in SP 800-34r1?",
    "1. Develop the contingency planning policy; 2. Conduct the business impact analysis (BIA); 3. Identify preventive controls; 4. Create contingency strategies.",
    [G("800-34r1", 27, "The seven steps in the process are: 1. Develop the contingency planning policy; 2. Conduct the business impact analysis (BIA); 3. Identify preventive controls; 4. Create contingency strategies;")])
add("Q23", "numeric", "How many steps does the Risk Management Framework in SP 800-37r2 have, and how does the first step differ from the rest?",
    "Seven steps: a preparatory step to ensure organizations are ready to execute the process, plus six main steps.",
    [G("800-37r2", 27, "There are seven steps in the RMF; a preparatory step to ensure that organizations are ready to execute the process and six main steps.")])
add("Q24", "numeric", "How many families of security requirements does SP 800-171 Rev. 3 define?",
    "17 families.",
    [G("800-171r3", 13, "The security requirements are organized into 17 families")])
add("Q25", "definition", "What is the difference between log retention and log preservation in SP 800-92?",
    "Retention is archiving logs on a regular basis as standard operations; preservation is keeping logs that would normally be discarded because they record activity of particular interest.",
    [G("800-92", 29, "Log retention is archiving logs on a regular basis as part of standard operational activities. Log preservation is keeping logs that normally would be discarded")])
add("Q26", "definition", "What is a 'maintenance group' in SP 800-40r4?",
    "A set of assets with similar characteristics that generally have the same software maintenance needs for each risk response scenario.",
    [G("800-40r4", 19, "A maintenance group is a set of assets with similar characteristics that generally have the same software maintenance needs for each risk response scenario.")])
add("Q27", "list", "What two modes does the IPsec ESP protocol operate in, according to SP 800-77r1?",
    "Transport mode and tunnel mode.",
    [G("800-77r1", 54, "ESP has two modes: transport and tunnel.")])
add("Q28", "list", "What three types of storage encryption solutions does SP 800-111 describe?",
    "Full disk encryption, volume and virtual disk encryption, and file/folder encryption.",
    [G("800-111", 6, "This publication describes three types of solutions - full disk encryption, volume and virtual disk encryption, and file/folder encryption")])
add("Q29", "list", "Which cloud service models does SP 800-146 describe?",
    "Software as a Service (SaaS), Platform as a Service (PaaS), and Infrastructure as a Service (IaaS).",
    [G("800-146", 9, "(the Software as a Service, or SaaS, service model)"),
     G("800-146", 9, "(the Platform as a Service, or PaaS, service model)"),
     G("800-146", 9, "(the Infrastructure as a Service, or IaaS, service model)")])

# ---------------- multi-document, answerable ----------------
add("Q30", "multi-doc", "How does the incident response life cycle model in SP 800-61r3 differ from the one in SP 800-61r2?",
    "SP 800-61r2 uses four phase groups (preparation; detection and analysis; containment, eradication and recovery; post-incident activity). SP 800-61r3 proposes a new life cycle model based on the six CSF 2.0 Functions.",
    [G("800-61r2", 31, "preparation, detection and analysis, containment, eradication and recovery, and post-incident activity"),
     G("800-61r3", 12, "proposes a new life cycle model based on CSF 2.0 Functions")])
add("Q31", "multi-doc", "Which SP 800-53 control requires media sanitization before disposal, and which sanitization categories does SP 800-88r1 define?",
    "Control MP-6 (Media Sanitization); SP 800-88r1 defines Clear, Purge, and Destroy.",
    [G("800-53r5", 201, "Sanitize [Assignment: organization-defined system media] prior to disposal"),
     G("800-88r1", 18, "Clear, Purge, and Destroy are actions that can be taken to sanitize media.")])
add("Q32", "multi-doc", "What phases must the incident handling capability in control IR-4 cover, and how do they compare with the phases of the incident response process in SP 800-61r2?",
    "IR-4 requires preparation, detection and analysis, containment, eradication, and recovery. SP 800-61r2 has the same activities plus post-incident activity, grouping containment, eradication and recovery as one phase.",
    [G("800-53r5", 179, "includes preparation, detection and analysis, containment, eradication, and recovery;"),
     G("800-61r2", 31, "preparation, detection and analysis, containment, eradication and recovery, and post-incident activity")])
add("Q33", "multi-doc", "How many requirement families does SP 800-171 Rev. 3 define compared with the number of control families in SP 800-53 Rev. 5?",
    "SP 800-171r3 has 17 families; SP 800-53r5 has 20 families.",
    [G("800-171r3", 13, "The security requirements are organized into 17 families"),
     G("800-53r5", 35, "controls are organized into 20 families.")])
add("Q34", "multi-doc", "Which framework's Functions does SP 800-61r3 map incident response onto, and what are all of that framework's Functions?",
    "The NIST Cybersecurity Framework 2.0; its Functions are Govern, Identify, Protect, Detect, Respond, and Recover.",
    [G("800-61r3", 9, "All six NIST Cybersecurity Framework (CSF) 2.0 Functions play vital roles in incident response"),
     G("CSF-2.0", 8, "The CSF Core Functions - GOVERN, IDENTIFY, PROTECT, DETECT, RESPOND, and RECOVER")])
add("Q35", "multi-doc", "SP 800-34r1 and SP 800-37r2 both describe seven-step processes. What is the first step of each?",
    "SP 800-34r1: develop the contingency planning policy. SP 800-37r2: Prepare to execute the RMF.",
    [G("800-34r1", 27, "1. Develop the contingency planning policy;"),
     G("800-37r2", 27, "Prepare to execute the RMF from an organization")])

# ---------------- unanswerable ----------------
unans("Q36", "unanswerable-nearmiss", "What is the maximum administrative fine under the GDPR for a serious data breach?",
      "GDPR is cited only as a reference in SP 800-124r2 (pp.56, 59); no fine amounts appear anywhere.", ["800-124r2"],
      [r"(GDPR|General Data Protection Regulation).{0,400}(\bfines?\b|penalt|million|€)", r"(\bfines?\b|penalt|million|€).{0,400}(GDPR|General Data Protection Regulation)"])
unans("Q37", "unanswerable-nearmiss", "How many months of audit log retention does PCI DSS require?",
      "PCI DSS is mentioned (e.g., in SP 800-92) but no retention period is given.", ["800-92"],
      [r"(PCI DSS|PCI-DSS).{0,400}(\bmonths?\b|\b\d+ days)"])
unans("Q38", "unanswerable-nearmiss", "How many controls are listed in Annex A of ISO/IEC 27001?",
      "ISO 27001 is referenced for mappings (e.g., IR 8374) but the Annex A control count is not stated.", ["IR-8374"],
      [r"Annex A.{0,150}\b(93|114)\b", r"\b(93|114) controls"])
unans("Q39", "unanswerable-nearmiss", "Which MITRE ATT&CK technique ID covers malicious PowerShell execution?",
      "ATT&CK is mentioned (SP 800-82r3) but no technique IDs appear.", ["800-82r3"],
      [r"\bT1\d{3}\b", r"PowerShell"])
unans("Q40", "unanswerable-nearmiss", "Within how many days must a HIPAA-covered entity notify affected individuals of a breach?",
      "HIPAA is discussed in several publications but no breach-notification deadline is given.", ["800-122", "800-92"],
      [r"HIPAA.{0,300}(60 days|sixty)", r"(60 days|sixty).{0,300}HIPAA", r"breach notification.{0,100}days"])
unans("Q41", "unanswerable-nearmiss", "What are the three Pod Security Standards profiles in Kubernetes?",
      "SP 800-190 mentions Kubernetes briefly but does not describe Pod Security Standards.", ["800-190"],
      [r"Pod Security", r"restricted profile", r"baseline profile"])
unans("Q42", "unanswerable-nearmiss", "What are the five pillars of CISA's Zero Trust Maturity Model?",
      "SP 800-207 covers zero trust architecture but CISA's maturity model is not in the corpus.", ["800-207"],
      [r"Zero Trust Maturity Model", r"\bZTMM\b"])
unans("Q43", "unanswerable-absent", "What is the CVSS base score of the Log4Shell vulnerability (CVE-2021-44228)?",
      "No document mentions Log4Shell or this CVE.", [],
      [r"CVE-2021-44228", r"Log4Shell", r"Log4j"])
unans("Q44", "unanswerable-absent", "What are the five Trust Services Criteria evaluated in a SOC 2 audit?",
      "SOC 2 is not mentioned in the corpus.", [], [r"\bSOC 2\b", r"Trust Services Criteria"])
unans("Q45", "unanswerable-absent", "What was the timeline of the SolarWinds supply chain compromise?",
      "SolarWinds is not mentioned in the corpus.", [], [r"SolarWinds", r"SUNBURST"])
unans("Q46", "unanswerable-absent", "What new Functions were added in NIST CSF 3.0?",
      "False premise: the corpus contains CSF 2.0 only; there is no CSF 3.0.", ["CSF-2.0"],
      [r"CSF 3\.0", r"Framework 3\.0"])
unans("Q47", "unanswerable-absent", "What is the average cost of a ransomware attack on a US company?",
      "No cost statistics appear in the corpus.", ["IR-8374"],
      [r"average cost", r"average ransom", r"ransom payment.{0,40}\$"])

out = Path(__file__).with_name("questions.jsonl")
out.write_text("\n".join(json.dumps(q, ensure_ascii=False) for q in Q) + "\n")
n_un = sum(not q["answerable"] for q in Q); n_multi = sum(q["type"] == "multi-doc" for q in Q)
print(f"wrote {len(Q)} questions -> {out}  (unanswerable={n_un}, multi-doc={n_multi}, single-doc={len(Q)-n_un-n_multi})")
