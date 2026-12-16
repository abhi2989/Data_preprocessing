
import re


DOCUMENT_RULES = {
    "NOTICE_INVITING_TENDER": {
        "role": "BUYER_TENDER_DOCUMENT",
        "strong": [
            "notice inviting tender",
            "invitation for bids",
            "invites sealed bids",
            "online bids are invited",
            "tender notice"
        ]
    },

    "REQUEST_FOR_PROPOSAL": {
        "role": "BUYER_TENDER_DOCUMENT",
        "strong": [
            "request for proposal",
            "invitation for proposal",
            "proposals are invited"
        ]
    },

    "REQUEST_FOR_QUOTATION": {
        "role": "BUYER_TENDER_DOCUMENT",
        "strong": [
            "request for quotation",
            "quotation are invited",
            "quotations are invited"
        ]
    },

    "TECHNICAL_SPECIFICATION": {
        "role": "BUYER_TENDER_REQUIREMENT",
        "strong": [
            "technical specifications",
            "technical specification",
            "technical requirements",
            "scope of technical requirements"
        ]
    },

    "BILL_OF_QUANTITIES": {
        "role": "BUYER_TENDER_REQUIREMENT",
        "strong": [
            "bill of quantities",
            "schedule of quantities",
            "item description and quantity"
        ]
    },

    "ADDITIONAL_TERMS_AND_CONDITIONS": {
        "role": "BUYER_TENDER_REQUIREMENT",
        "strong": [
            "additional terms and conditions",
            "additional terms & conditions"
        ]
    },

    "GENERAL_CONDITIONS_OF_CONTRACT": {
        "role": "BUYER_TENDER_REQUIREMENT",
        "strong": [
            "general conditions of contract",
            "general conditions of the contract"
        ]
    },

    "SPECIAL_CONDITIONS_OF_CONTRACT": {
        "role": "BUYER_TENDER_REQUIREMENT",
        "strong": [
            "special conditions of contract",
            "special conditions of the contract"
        ]
    },

    "ANNUAL_TURNOVER_CERTIFICATE": {
        "role": "BIDDER_SUBMISSION_DOCUMENT",
        "strong": [
            "annual turnover certificate",
            "certificate of annual turnover",
            "average annual turnover"
        ]
    },

    "REQUEST_FOR_INFORMATION": {
        "role": "BUYER_TENDER_DOCUMENT",
        "strong": [
            "request for information"
        ]
    },

    "EXPRESSION_OF_INTEREST": {
        "role": "BUYER_TENDER_DOCUMENT",
        "strong": [
            "expression of interest",
            "invitation for expression of interest"
        ]
    },

    "OFFICE_MEMORANDUM": {
        "role": "GENERAL_GOVERNMENT_DOCUMENT",
        "strong": [
            "office memorandum",
            "office memorrandum"
        ]
    },

    "GENERAL_FINANCIAL_RULES": {
        "role": "GOVERNMENT_PROCUREMENT_POLICY",
        "strong": [
            "general financial rules",
            "gfr 2017",
            "gfr 2025"
        ]
    },

    "MAKE_IN_INDIA_ORDER": {
        "role": "GOVERNMENT_PROCUREMENT_POLICY",
        "strong": [
            "public procurement (preference to make in india)",
            "make in india order"
        ]
    },

    "WORKS_PROCUREMENT_MANUAL": {
        "role": "PROCUREMENT_REFERENCE",
        "strong": [
            "manual for procurement of works",
            "works procurement manual"
        ]
    },

    "FINANCIAL_STATEMENT": {
        "role": "FINANCIAL_REFERENCE",
        "strong": [
            "statement of profit and loss",
            "balance sheet",
            "cash flow statement",
            "financial statements"
        ]
    },

    "CONTRACT_AGREEMENT": {
        "role": "POST_AWARD_DOCUMENT",
        "strong": [
            "agreement between the purchaser",
            "contract agreement",
            "agreement executed between"
        ]
    }
}


def normalize_text(text):
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text


# def classify_document(text):

#     if not text or not text.strip():
#         return {
#             "document_type": "UNKNOWN",
#             "document_role": "UNKNOWN",
#             "classification_status": "UNREADABLE",
#             "classification_evidence": []
#         }

#     content = normalize_text(text)

#     matches = []

#     for document_type, rule in DOCUMENT_RULES.items():

#         evidence = []

#         for keyword in rule["strong"]:

#             if keyword in content:
#                 evidence.append(keyword)

#         if evidence:
#             matches.append({
#                 "document_type": document_type,
#                 "document_role": rule["role"],
#                 "evidence": evidence
#             })

#     if not matches:
#         return {
#             "document_type": "UNCLASSIFIED",
#             "document_role": "UNKNOWN",
#             "classification_status": "PENDING_REVIEW",
#             "classification_evidence": []
#         }

#     # Multiple document types may legitimately exist
#     # in a combined tender package.
#     if len(matches) > 1:
#         return {
#             "document_type": "MULTIPLE_OR_COMBINED",
#             "document_role": "MULTIPLE_OR_REVIEW",
#             "classification_status": "PENDING_REVIEW",
#             "classification_evidence": matches
#         }

#     result = matches[0]

#     return {
#         "document_type": result["document_type"],
#         "document_role": result["document_role"],
#         "classification_status": "PENDING_REVIEW",
#         "classification_evidence": result["evidence"]
#     }






def classify_document(text):
    text_lower = normalize_text(text)

    if not text_lower.strip():
        return {
            "primary_document_type": "UNKNOWN",
            "document_role": "UNKNOWN",
            "components": [],
            "classification_status": "UNREADABLE"
        }

    # Inspect the beginning of the document for its main purpose.
    first_pages = "\n".join(text.split("--- Page ")[:6])
    opening = normalize_text(first_pages)

    primary_type = "UNCLASSIFIED"
    document_role = "UNKNOWN"
    evidence = []

    # Priority 1: Combined bidding document
    if (
        "bidding document" in opening
        and (
            "following documents are enclosed" in opening
            or "form part of the bidding documents" in opening
        )
    ):
        primary_type = "COMBINED_BIDDING_DOCUMENT"
        document_role = "BUYER_TENDER_DOCUMENT"
        evidence.append(
            "BIDDING DOCUMENT with enclosed tender sections"
        )

    # Priority 2: Other primary document types
    elif "notice inviting tender" in opening:
        primary_type = "NOTICE_INVITING_TENDER"
        document_role = "BUYER_TENDER_DOCUMENT"
        evidence.append("Notice Inviting Tender in opening pages")

    elif "request for proposal" in opening:
        primary_type = "REQUEST_FOR_PROPOSAL"
        document_role = "BUYER_TENDER_DOCUMENT"
        evidence.append("Request for Proposal in opening pages")

    elif "request for quotation" in opening:
        primary_type = "REQUEST_FOR_QUOTATION"
        document_role = "BUYER_TENDER_DOCUMENT"
        evidence.append("Request for Quotation in opening pages")

    # Identify supporting components separately.
    component_rules = {
        "NOTICE_INVITING_TENDER": [
            "notice inviting tender",
            "invitation for bids"
        ],
        "INSTRUCTIONS_TO_BIDDERS": [
            "instructions to bidders",
            "instruction to bidders"
        ],
        "TECHNICAL_SPECIFICATION": [
            "technical specifications",
            "technical specification"
        ],
        "GENERAL_CONDITIONS_OF_CONTRACT": [
            "general conditions of contract"
        ],
        "SPECIAL_CONDITIONS_OF_CONTRACT": [
            "special conditions of contract"
        ],
        "ADDITIONAL_TERMS_AND_CONDITIONS": [
            "additional terms and conditions"
        ],
        "BILL_OF_QUANTITIES": [
            "bill of quantities",
            "schedule of quantities"
        ],
        "BIDDER_DECLARATION": [
            "bidder's declaration",
            "bidder's undertaking",
            "self-declaration"
        ],
        "CONTRACT_GUARANTEE_PROFORMA": [
            "contract-cum-performance bank guarantee",
            "bank guarantee for advance payment"
        ]
    }

    components = []

    for component, phrases in component_rules.items():
        if any(phrase in text_lower for phrase in phrases):
            components.append(component)

    return {
        "primary_document_type": primary_type,
        "document_role": document_role,
        "components": components,
        "classification_evidence": evidence,
        "classification_method": "CONTENT_BASED",
        "classification_status": "PENDING_REVIEW"
    }
