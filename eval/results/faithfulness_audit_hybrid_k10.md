# Faithfulness audit sample (for MANUAL verification of the LLM judge)

Check each verdict against the retrieved text. Mark where you disagree.


## Q21: How does SP 800-63-4 characterize the confidence provided by Authenticator Assurance Level 3 (AAL3)?
**Answer:** SP 800-63-4 characterizes AAL3 as providing very high confidence that the claimant controls authenticators bound to the subscriber account, based on proof of possession of a key through a cryptographic protocol and either an activation factor or a password, using a public-key cryptographic authenticator with a non-exportable private key that provides phishing resistance [2].

**Judge correctness:** correct | **reason:** All key facts from the reference are present in the answer and supported by the cited source.

- claim: SP 800-63-4 characterizes AAL3 as providing very high confidence that the claimant controls authenticators bound to the subscriber account | cited=[2] | supported_by_cited=True | supported_by_any=True
- claim: AAL3 is based on proof of possession of a key through a cryptographic protocol and either an activation factor or a password | cited=[2] | supported_by_cited=True | supported_by_any=True
- claim: AAL3 uses a public-key cryptographic authenticator with a non-exportable private key that provides phishing resistance | cited=[2] | supported_by_cited=True | supported_by_any=True

## Q10: What are the four practice groups of the Secure Software Development Framework (SSDF) in SP 800-218?
**Answer:** The four practice groups of the SSDF are: 1. Prepare the Organization (PO), 2. Protect the Software (PS), 3. Produce Well-Secured Software (PW), and 4. Respond to Vulnerabilities (RV) [1][6].

**Judge correctness:** correct | **reason:** The answer correctly lists all four SSDF practice groups with their abbreviations, matching the reference exactly.

- claim: The four practice groups of the SSDF are: 1. Prepare the Organization (PO), 2. Protect the Software (PS), 3. Produce Well-Secured Software (PW), and 4. Respond to Vulnerabilities (RV) | cited=[1, 6] | supported_by_cited=True | supported_by_any=True

## Q26: What is a 'maintenance group' in SP 800-40r4?
**Answer:** A maintenance group is a set of assets with similar characteristics that generally have the same software maintenance needs for each risk response scenario, defined using software inventories, technical and business/mission characteristics, and risk response scenarios [1][3].

**Judge correctness:** correct | **reason:** The answer accurately captures the definition of a maintenance group from the sources, including the key elements of similar characteristics, same software maintenance needs per risk response scenario, and the factors used to define them.

- claim: A maintenance group is a set of assets with similar characteristics that generally have the same software maintenance needs for each risk response scenario | cited=[1, 3] | supported_by_cited=True | supported_by_any=True
- claim: defined using software inventories, technical and business/mission characteristics, and risk response scenarios | cited=[1, 3] | supported_by_cited=True | supported_by_any=True

## Q04: What are the six Functions of the NIST Cybersecurity Framework 2.0 Core?
**Answer:** The six Functions of the NIST Cybersecurity Framework 2.0 Core are Govern, Identify, Protect, Detect, Respond, and Recover [4][7].

**Judge correctness:** correct | **reason:** The answer lists all six Functions exactly as stated in the reference and supported by the cited sources.

- claim: The six Functions of the NIST Cybersecurity Framework 2.0 Core are Govern, Identify, Protect, Detect, Respond, and Recover | cited=[4, 7] | supported_by_cited=True | supported_by_any=True

## Q03: What does the second zero trust tenet in SP 800-207 say about network location?
**Answer:** The second zero trust tenet states that all communication is secured regardless of network location, and network location alone does not imply trust, requiring enterprise-owned network infrastructure access requests to meet the same security requirements as any other nonenterprise-owned network [2][5].

**Judge correctness:** correct | **reason:** The answer accurately captures the key points of the second tenet from source 1, though it cites sources 2 and 5 which do not contain the tenet text.

- claim: The second zero trust tenet states that all communication is secured regardless of network location | cited=[2, 5] | supported_by_cited=False | supported_by_any=True
- claim: Network location alone does not imply trust | cited=[2, 5] | supported_by_cited=False | supported_by_any=True
- claim: Enterprise-owned network infrastructure access requests must meet the same security requirements as any other nonenterprise-owned network | cited=[2, 5] | supported_by_cited=False | supported_by_any=True

## Q27: What two modes does the IPsec ESP protocol operate in, according to SP 800-77r1?
**Answer:** The IPsec ESP protocol operates in transport mode and tunnel mode [3][8].

**Judge correctness:** correct | **reason:** The answer correctly identifies both ESP modes (transport and tunnel) as stated in the reference and supported by the cited sources.

- claim: The IPsec ESP protocol operates in transport mode and tunnel mode | cited=[3, 8] | supported_by_cited=True | supported_by_any=True

## Q18: When must system media be sanitized according to control MP-6 in SP 800-53 Rev. 5?
**Answer:** System media must be sanitized prior to disposal, prior to release from organizational control, and prior to release for reuse [2][3].

**Judge correctness:** correct | **reason:** The answer correctly identifies all three conditions under which MP-6 requires media sanitization, matching the reference answer.

- claim: System media must be sanitized prior to disposal | cited=[2, 3] | supported_by_cited=True | supported_by_any=True
- claim: System media must be sanitized prior to release from organizational control | cited=[2, 3] | supported_by_cited=True | supported_by_any=True
- claim: System media must be sanitized prior to release for reuse | cited=[2, 3] | supported_by_cited=True | supported_by_any=True

## Q32: What phases must the incident handling capability in control IR-4 cover, and how do they compare with the phases of the incident response process in SP 800-61r2?
**Answer:** The IR-4 control requires the incident handling capability to include preparation, detection and analysis, containment, eradication, and recovery [4], which aligns with the five phases of the incident response process in SP 800-61r2: preparation, detection and analysis, containment, eradication, and recovery [9].

**Judge correctness:** partial | **reason:** The answer correctly identifies the IR-4 phases and SP 800-61r2 phases but omits the post-incident activity phase from SP 800-61r2 and the grouping difference noted in the reference.

- claim: The IR-4 control requires the incident handling capability to include preparation, detection and analysis, containment, eradication, and recovery | cited=[4] | supported_by_cited=True | supported_by_any=True
- claim: The five phases of the incident response process in SP 800-61r2 are preparation, detection and analysis, containment, eradication, and recovery | cited=[9] | supported_by_cited=True | supported_by_any=True
- claim: The IR-4 phases align with the five phases of the incident response process in SP 800-61r2 | cited=[4, 9] | supported_by_cited=True | supported_by_any=True

## Q12: In FIPS 203, which ML-KEM parameter set is associated with security category 3?
**Answer:** ML-KEM-768 is associated with security category 3 [5].

**Judge correctness:** correct | **reason:** The answer correctly identifies ML-KEM-768 as the parameter set associated with security category 3, matching the reference.

- claim: ML-KEM-768 is associated with security category 3 | cited=[5] | supported_by_cited=True | supported_by_any=True

## Q19: What does the AC-2 account management control in SP 800-53 Rev. 5 require regarding the types of accounts allowed and account managers?
**Answer:** The AC-2 account management control requires defining and documenting the types of accounts allowed and specifically prohibited for use within the system, and assigning account managers [1].

**Judge correctness:** correct | **reason:** The answer accurately captures the two key requirements from AC-2 control parts a and b as stated in the reference.

- claim: The AC-2 account management control requires defining and documenting the types of accounts allowed and specifically prohibited for use within the system | cited=[1] | supported_by_cited=True | supported_by_any=True
- claim: The AC-2 account management control requires assigning account managers | cited=[1] | supported_by_cited=True | supported_by_any=True

## Q02: What criteria does SP 800-61r2 list for determining the appropriate containment strategy?
**Answer:** SP 800-61r2 lists the following criteria for determining the appropriate containment strategy: potential damage to and theft of resources, need for evidence preservation, service availability, time and resources needed to implement the strategy, effectiveness of the strategy, and duration of the solution [1].

**Judge correctness:** correct | **reason:** The answer matches the reference exactly, listing all six criteria from source 1.

- claim: SP 800-61r2 lists the following criteria for determining the appropriate containment strategy: potential damage to and theft of resources, need for evidence preservation, service availability, time and resources needed to implement the strategy, effectiveness of the strategy, and duration of the solution | cited=[1] | supported_by_cited=True | supported_by_any=True

## Q17: What must the incident handling capability required by control IR-4 in SP 800-53 Rev. 5 include?
**Answer:** The incident handling capability required by IR-4 must include preparation, detection and analysis, containment, eradication, and recovery; coordination with contingency planning activities; incorporation of lessons learned into procedures, training, and testing; and comparable and predictable rigor, intensity, scope, and results across the organization [9][10].

**Judge correctness:** correct | **reason:** The answer accurately captures all key components of IR-4 from the sources, matching the reference's core requirements while including additional mandated elements from the control text.

- claim: The incident handling capability required by IR-4 must include preparation, detection and analysis, containment, eradication, and recovery | cited=[9, 10] | supported_by_cited=True | supported_by_any=True
- claim: The incident handling capability must coordinate incident handling activities with contingency planning activities | cited=[9, 10] | supported_by_cited=True | supported_by_any=True
- claim: The incident handling capability must incorporate lessons learned from ongoing incident handling activities into incident response procedures, training, and testing, and implement the resulting changes accordingly | cited=[9, 10] | supported_by_cited=True | supported_by_any=True
- claim: The incident handling capability must ensure the rigor, intensity, scope, and results of incident handling activities are comparable and predictable across the organization | cited=[9, 10] | supported_by_cited=True | supported_by_any=True
