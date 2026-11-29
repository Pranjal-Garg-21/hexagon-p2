# Faithfulness audit sample (for MANUAL verification of the LLM judge)

Check each verdict against the retrieved text. Mark where you disagree.


## Q21: How does SP 800-63-4 characterize the confidence provided by Authenticator Assurance Level 3 (AAL3)?
**Answer:** SP 800-63-4 characterizes AAL3 as providing very high confidence that the claimant controls authenticators bound to the subscriber account, based on proof of possession of a key through a cryptographic protocol and either an activation factor or a password, using a public-key cryptographic authenticator with a non-exportable private key that provides phishing resistance [2].

**Judge correctness:** correct | **reason:** All key facts from the reference are present in the answer and supported by source [2].

- claim: SP 800-63-4 characterizes AAL3 as providing very high confidence that the claimant controls authenticators bound to the subscriber account | cited=[2] | supported_by_cited=True | supported_by_any=True
- claim: AAL3 is based on proof of possession of a key through a cryptographic protocol and either an activation factor or a password | cited=[2] | supported_by_cited=True | supported_by_any=True
- claim: AAL3 uses a public-key cryptographic authenticator with a non-exportable private key that provides phishing resistance | cited=[2] | supported_by_cited=True | supported_by_any=True

## Q10: What are the four practice groups of the Secure Software Development Framework (SSDF) in SP 800-218?
**Answer:** The four practice groups of the SSDF are: 1. Prepare the Organization (PO), 2. Protect the Software (PS), 3. Produce Well-Secured Software (PW), and 4. Respond to Vulnerabilities (RV) [1].

**Judge correctness:** correct | **reason:** The answer lists all four practice groups exactly as stated in the reference and source 1.

- claim: The four practice groups of the SSDF are: 1. Prepare the Organization (PO), 2. Protect the Software (PS), 3. Produce Well-Secured Software (PW), and 4. Respond to Vulnerabilities (RV) | cited=[1] | supported_by_cited=True | supported_by_any=True

## Q26: What is a 'maintenance group' in SP 800-40r4?
**Answer:** A maintenance group is a set of assets with similar characteristics that generally have the same software maintenance needs for each risk response scenario, including patching requirements, outage restrictions, existing mitigations, and the level of impact to the organization if compromised [1][3].

**Judge correctness:** correct | **reason:** The answer accurately captures the definition from the reference and adds supporting details explicitly present in the cited sources.

- claim: A maintenance group is a set of assets with similar characteristics that generally have the same software maintenance needs for each risk response scenario | cited=[1, 3] | supported_by_cited=True | supported_by_any=True
- claim: Maintenance needs include patching requirements, outage restrictions, existing mitigations, and the level of impact to the organization if compromised | cited=[1, 3] | supported_by_cited=True | supported_by_any=True

## Q04: What are the six Functions of the NIST Cybersecurity Framework 2.0 Core?
**Answer:** The six Functions of the NIST Cybersecurity Framework 2.0 Core are GOVERN, IDENTIFY, PROTECT, DETECT, RESPOND, and RECOVER [1][4].

**Judge correctness:** correct | **reason:** The answer lists all six CSF 2.0 Core Functions exactly as stated in the reference and supported by the cited sources.

- claim: The six Functions of the NIST Cybersecurity Framework 2.0 Core are GOVERN, IDENTIFY, PROTECT, DETECT, RESPOND, and RECOVER | cited=[1, 4] | supported_by_cited=True | supported_by_any=True

## Q03: What does the second zero trust tenet in SP 800-207 say about network location?
**Answer:** The second zero trust tenet states that all communication is secured regardless of network location, and network location alone does not imply trust, as access requests from assets on enterprise-owned network infrastructure must meet the same security requirements as those from non-enterprise-owned networks [2][5].

**Judge correctness:** correct | **reason:** The answer accurately captures all key elements of the second zero trust tenet from the source document.

- claim: The second zero trust tenet states that all communication is secured regardless of network location | cited=[2, 5] | supported_by_cited=False | supported_by_any=True
- claim: Network location alone does not imply trust | cited=[2, 5] | supported_by_cited=False | supported_by_any=True
- claim: Access requests from assets on enterprise-owned network infrastructure must meet the same security requirements as those from non-enterprise-owned networks | cited=[2, 5] | supported_by_cited=False | supported_by_any=True

## Q27: What two modes does the IPsec ESP protocol operate in, according to SP 800-77r1?
**Answer:** The IPsec ESP protocol operates in transport mode and tunnel mode [3][4].

**Judge correctness:** correct | **reason:** Answer correctly identifies both ESP modes as stated in the reference and supported by sources 3 and 4.

- claim: The IPsec ESP protocol operates in transport mode and tunnel mode | cited=[3, 4] | supported_by_cited=True | supported_by_any=True

## Q18: When must system media be sanitized according to control MP-6 in SP 800-53 Rev. 5?
**Answer:** System media must be sanitized prior to disposal, release from organizational control, and release for reuse [2][3].

**Judge correctness:** correct | **reason:** The answer correctly identifies all three sanitization triggers specified in MP-6 and matches the reference answer.

- claim: System media must be sanitized prior to disposal | cited=[2, 3] | supported_by_cited=True | supported_by_any=True
- claim: System media must be sanitized prior to release from organizational control | cited=[2, 3] | supported_by_cited=True | supported_by_any=True
- claim: System media must be sanitized prior to release for reuse | cited=[2, 3] | supported_by_cited=True | supported_by_any=True

## Q32: What phases must the incident handling capability in control IR-4 cover, and how do they compare with the phases of the incident response process in SP 800-61r2?
**Answer:** The incident handling capability in control IR-4 must cover preparation, detection and analysis, containment, eradication, and recovery [4], which aligns with the incident response process in SP 800-61r2 that includes the same phases of preparation, detection and analysis, containment, eradication, and recovery [3].

**Judge correctness:** partial | **reason:** The answer correctly identifies IR-4 phases but incorrectly states SP 800-61r2 has the same phases; the reference notes SP 800-61r2 includes post-incident activity and groups containment, eradication, recovery as one phase.

- claim: The incident handling capability in control IR-4 must cover preparation, detection and analysis, containment, eradication, and recovery | cited=[4] | supported_by_cited=True | supported_by_any=True
- claim: The incident response process in SP 800-61r2 includes the same phases of preparation, detection and analysis, containment, eradication, and recovery | cited=[3] | supported_by_cited=False | supported_by_any=False

## Q12: In FIPS 203, which ML-KEM parameter set is associated with security category 3?
**Answer:** ML-KEM-768 is associated with security category 3 [5].

**Judge correctness:** correct | **reason:** The answer correctly identifies ML-KEM-768 as the parameter set associated with security category 3, matching the reference.

- claim: ML-KEM-768 is associated with security category 3 | cited=[5] | supported_by_cited=True | supported_by_any=True

## Q19: What does the AC-2 account management control in SP 800-53 Rev. 5 require regarding the types of accounts allowed and account managers?
**Answer:** The AC-2 account management control requires defining and documenting the types of accounts allowed and specifically prohibited for use within the system, and assigning account managers [1][2].

**Judge correctness:** correct | **reason:** The answer accurately captures the two key requirements from AC-2 (defining/documenting account types and assigning account managers) as stated in the reference and supported by source 1.

- claim: The AC-2 account management control requires defining and documenting the types of accounts allowed and specifically prohibited for use within the system. | cited=[1, 2] | supported_by_cited=True | supported_by_any=True
- claim: The AC-2 account management control requires assigning account managers. | cited=[1, 2] | supported_by_cited=True | supported_by_any=True

## Q02: What criteria does SP 800-61r2 list for determining the appropriate containment strategy?
**Answer:** SP 800-61r2 lists the following criteria for determining the appropriate containment strategy: potential damage to and theft of resources, need for evidence preservation, service availability, time and resources needed to implement the strategy, effectiveness of the strategy, and duration of the solution [1].

**Judge correctness:** correct | **reason:** The answer matches the reference exactly, listing all six criteria from source 1.

- claim: SP 800-61r2 lists the following criteria for determining the appropriate containment strategy: potential damage to and theft of resources, need for evidence preservation, service availability, time and resources needed to implement the strategy, effectiveness of the strategy, and duration of the solution | cited=[1] | supported_by_cited=True | supported_by_any=True

## Q17: What must the incident handling capability required by control IR-4 in SP 800-53 Rev. 5 include?
**Answer:** The incident handling capability required by control IR-4 in SP 800-53 Rev. 5 includes automated tracking, data collection, and analysis of incidents, as well as coordination with external organizations and insider threat intra-organization coordination, and must incorporate information correlation and automatic disabling of systems [1][3][4].

**Judge correctness:** incorrect | **reason:** The answer lists enhancement features from IR-4 enhancements and IR-5/IR-6 controls rather than the core IR-4 incident handling capability phases (preparation, detection and analysis, containment, eradication, recovery) described in the reference.

- claim: The incident handling capability required by control IR-4 in SP 800-53 Rev. 5 includes automated tracking, data collection, and analysis of incidents | cited=[1, 3, 4] | supported_by_cited=False | supported_by_any=False
- claim: The incident handling capability required by control IR-4 in SP 800-53 Rev. 5 includes coordination with external organizations | cited=[1, 3, 4] | supported_by_cited=False | supported_by_any=False
- claim: The incident handling capability required by control IR-4 in SP 800-53 Rev. 5 includes insider threat intra-organization coordination | cited=[1, 3, 4] | supported_by_cited=False | supported_by_any=False
- claim: The incident handling capability required by control IR-4 in SP 800-53 Rev. 5 must incorporate information correlation | cited=[1, 3, 4] | supported_by_cited=False | supported_by_any=False
- claim: The incident handling capability required by control IR-4 in SP 800-53 Rev. 5 must incorporate automatic disabling of systems | cited=[1, 3, 4] | supported_by_cited=False | supported_by_any=False
