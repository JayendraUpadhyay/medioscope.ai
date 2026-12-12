"""Trusted-source search target planning."""

from urllib.parse import quote_plus

TRUSTED_SITES = [
    {"name": "PubMed", "template": "https://pubmed.ncbi.nlm.nih.gov/?term={q}"},
    {"name": "MedlinePlus", "template": "https://medlineplus.gov/?query={q}"},
    {"name": "Mayo Clinic", "template": "https://www.mayoclinic.org/search/search-results?q={q}"},
    {"name": "WHO", "template": "https://www.who.int/search?query={q}"},
]


def build_targets(query: str, limit: int) -> list[dict[str, str]]:
    """Create encoded search URLs for the requested number of trusted sources."""
    encoded_query = quote_plus(query)
    return [
        {"name": site["name"], "url": site["template"].format(q=encoded_query)}
        for site in TRUSTED_SITES[: max(0, limit)]
    ]
