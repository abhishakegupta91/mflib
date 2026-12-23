"""Fund houses whose sites refuse automated requests, checked in December 2026."""

from __future__ import annotations

from mflib.amcs.base import ManualAmc


class AdityaBirla(ManualAmc):
    """Aditya Birla Sun Life Mutual Fund."""

    code = "ABSL"
    name = "Aditya Birla Sun Life Mutual Fund"
    page = "https://mutualfund.adityabirlacapital.com/forms-and-downloads/portfolio"


class Axis(ManualAmc):
    """Axis Mutual Fund."""

    code = "AXIS"
    name = "Axis Mutual Fund"
    page = "https://www.axismf.com/statutory-disclosures"


class Hdfc(ManualAmc):
    """HDFC Mutual Fund."""

    code = "HDFC"
    name = "HDFC Mutual Fund"
    page = "https://www.hdfcfund.com/statutory-disclosure/portfolio/monthly-portfolio"


class Icici(ManualAmc):
    """ICICI Prudential Mutual Fund. Its link on AMFI's list is dead, so this is the home page."""

    code = "ICICI"
    name = "ICICI Prudential Mutual Fund"
    page = "https://www.icicipruamc.com/"


class Kotak(ManualAmc):
    """Kotak Mahindra Mutual Fund."""

    code = "KOTAK"
    name = "Kotak Mahindra Mutual Fund"
    page = "https://www.kotakmf.com/Information/forms-and-downloads"


class Nippon(ManualAmc):
    """Nippon India Mutual Fund."""

    code = "NIPPON"
    name = "Nippon India Mutual Fund"
    page = (
        "https://mf.nipponindiaim.com/investor-service/downloads/"
        "factsheet-portfolio-and-other-disclosures"
    )


class Tata(ManualAmc):
    """Tata Mutual Fund."""

    code = "TATA"
    name = "Tata Mutual Fund"
    page = "https://www.tatamutualfund.com/schemes-related"
