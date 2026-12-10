"""Demo data for the local fake: projects, modules, cases, runs, results, defects.

Everything here is invented and deterministic, so two runs of the demo show the
same keys and the same numbers. The shapes follow what the real API answers:
case keys are short opaque strings, case codes are ``TR0001`` and so on.
"""

from __future__ import annotations

import typing

from pyqatouch.fake.store import Store

STATUSES = [
    (1, "Passed"),
    (2, "Untested"),
    (3, "Blocked"),
    (4, "Retest"),
    (5, "Failed"),
    (6, "Not Applicable"),
    (7, "In Progress"),
]

USERS = [
    ("U1", "Amira Hassan", "amira@example.test"),
    ("U2", "Jonas Weber", "jonas@example.test"),
    ("U3", "Priya Nair", "priya@example.test"),
    ("U4", "Omar Khalil", "omar@example.test"),
]

DEFECT_META = {
    "status": ["Open", "In Progress", "Resolved", "Closed"],
    "severity": ["Critical", "Major", "Minor", "Trivial"],
    "issueType": ["Bug", "Improvement", "Task"],
    "environment": ["Production", "Staging", "QA"],
    "priority": ["High", "Medium", "Low"],
}

# project key -> (name, [(module name, [(title, mode, tags, priority)])])
PROJECTS: dict[str, tuple[str, list[tuple[str, list[tuple[str, str, str, str]]]]]] = {
    "PAY": (
        "Payments",
        [
            (
                "Checkout",
                [
                    ("Checkout with a saved card", "automation", "smoke,checkout", "High"),
                    ("Checkout with a new card", "automation", "smoke,checkout", "High"),
                    ("Checkout rejects an expired card", "automation", "checkout", "Medium"),
                    ("Checkout applies a discount code", "automation", "checkout,promo", "Medium"),
                    ("Checkout totals include VAT", "automation", "checkout,tax", "High"),
                    ("Checkout with a guest account", "manual", "checkout", "Low"),
                    ("Checkout survives a page reload", "manual", "checkout", "Medium"),
                    ("Checkout shows the 3-D Secure frame", "automation", "checkout,3ds", "High"),
                    ("Checkout in a right-to-left locale", "manual", "checkout,i18n", "Low"),
                    (
                        "Checkout with an empty basket is blocked",
                        "automation",
                        "checkout",
                        "Medium",
                    ),
                ],
            ),
            (
                "Refunds",
                [
                    ("Full refund of a captured payment", "automation", "smoke,refund", "High"),
                    ("Partial refund keeps the balance", "automation", "refund", "High"),
                    ("Refund above the captured amount is refused", "automation", "refund", "High"),
                    ("Refund email is sent once", "automation", "refund,email", "Medium"),
                    ("Refund after a chargeback is refused", "manual", "refund", "Medium"),
                    ("Refund shows in the ledger", "automation", "refund,ledger", "High"),
                    ("Refund of a cancelled order", "manual", "refund", "Low"),
                ],
            ),
            (
                "Cards",
                [
                    ("Add a card", "automation", "cards,smoke", "High"),
                    ("Remove a card", "automation", "cards", "Medium"),
                    ("Set a default card", "automation", "cards", "Medium"),
                    ("Card number is masked in the list", "automation", "cards,security", "High"),
                    ("Card is rejected by the issuer", "automation", "cards", "Medium"),
                    ("Card expiry reminder is queued", "manual", "cards,email", "Low"),
                ],
            ),
            (
                "Webhooks",
                [
                    ("Signature is verified", "automation", "webhooks,security", "High"),
                    ("Replayed event is ignored", "automation", "webhooks", "High"),
                    ("Failed delivery is retried with backoff", "automation", "webhooks", "Medium"),
                    ("Event order is preserved per payment", "automation", "webhooks", "Medium"),
                    ("Endpoint can be rotated", "manual", "webhooks", "Low"),
                    ("Dead letters are listed", "automation", "webhooks", "Low"),
                ],
            ),
        ],
    ),
    "SHOP": (
        "Shop app",
        [
            (
                "Catalogue",
                [
                    ("Search finds a product by name", "automation", "smoke,search", "High"),
                    ("Search handles a typo", "automation", "search", "Medium"),
                    ("Filter by price range", "automation", "filter", "Medium"),
                    ("Sort by newest", "automation", "filter", "Low"),
                    ("Product page shows stock", "manual", "product", "Medium"),
                ],
            ),
            (
                "Basket",
                [
                    ("Add an item", "automation", "smoke,basket", "High"),
                    ("Change a quantity", "automation", "basket", "Medium"),
                    ("Remove an item", "automation", "basket", "Medium"),
                    ("Basket survives a login", "automation", "basket,auth", "High"),
                    ("Out-of-stock item is flagged", "manual", "basket", "Medium"),
                ],
            ),
            (
                "Account",
                [
                    ("Sign up with an email", "automation", "smoke,auth", "High"),
                    ("Login with a valid password", "automation", "smoke,auth", "High"),
                    ("Login is blocked after 5 attempts", "automation", "auth,security", "High"),
                    ("Password reset email arrives", "manual", "auth,email", "Medium"),
                    ("Delete the account", "manual", "auth", "Low"),
                ],
            ),
        ],
    ),
    "MOB": (
        "Mobile app",
        [
            (
                "Onboarding",
                [
                    ("First launch shows the welcome screen", "manual", "smoke", "High"),
                    ("Push permission prompt appears once", "manual", "push", "Medium"),
                    ("Skip onboarding", "manual", "", "Low"),
                ],
            ),
            (
                "Offline",
                [
                    ("Orders queue while offline", "manual", "offline,smoke", "High"),
                    ("Queue flushes on reconnect", "manual", "offline", "High"),
                ],
            ),
        ],
    ),
}

STEP_TEMPLATES = [
    ("Open the page under test", "The page loads without errors"),
    ("Perform the action described in the title", "The action completes"),
    ("Check the result on screen and in the API", "Both agree"),
]


def seed_demo(store: Store) -> Store:
    """Fill ``store`` with the demo data and return it."""
    store.statuses = [{"id": i, "status": name} for i, name in STATUSES]
    store.users = [{"user_key": k, "name": n, "email": e} for k, n, e in USERS]
    store.defect_meta = {
        k: [{"id": i + 1, "name": n} for i, n in enumerate(v)] for k, v in DEFECT_META.items()
    }
    store.workspaces = [{"workspace_key": "WS1", "name": "Acme QA"}]

    for pkey, (pname, modules) in PROJECTS.items():
        store.add_project(pkey, pname)
        for module_name, cases in modules:
            module = store.add_module(pkey, module_name)
            for title, mode, tags, priority in cases:
                store.add_case(
                    pkey,
                    module["module_key"],
                    title,
                    mode=mode,
                    tags=tags,
                    priority=priority,
                    steps=[{"steps": s, "expected_result": e} for s, e in STEP_TEMPLATES],
                    description=f"{title}. Covers the {module_name.lower()} flow end to end.",
                )

    # PAY gets enough extra cases that listings paginate (the API pages at 50).
    for index in range(1, 41):
        store.add_case(
            "PAY",
            store.modules["PAY"][0]["module_key"],
            f"Checkout currency rounding, case {index}",
            mode="automation",
            tags="checkout,rounding",
            priority="Low",
            steps=[
                {
                    "steps": "Pay in a currency with 3 decimals",
                    "expected_result": "Rounds per ISO 4217",
                }
            ],
            description="Generated rounding matrix.",
        )

    for pkey in ("PAY", "SHOP"):
        store.add_release(pkey, "2.3.0", "Released", "2026-10-01", "2026-10-31")
        store.add_release(pkey, "2.4.0", "In Progress", "2026-11-15", "2026-12-20")
    store.add_release("MOB", "1.0", "In Progress", "2026-11-01", "2026-12-31")

    store.add_plan("PAY", "Release 2.4 sign-off")
    store.add_plan("PAY", "Quarterly security pass")
    store.add_plan("SHOP", "Holiday traffic readiness")

    doc = store.add_document(
        "PAY", store.releases["PAY"][1]["milestone_key"], "Payments 2.4 requirements"
    )
    store.add_requirement(
        "PAY",
        doc["document_key"],
        "Refunds up to the captured amount",
        "Refund API refuses more than was captured.",
    )
    store.add_requirement(
        "PAY", doc["document_key"], "Webhooks are signed", "Every event carries an HMAC signature."
    )
    store.add_requirement(
        "PAY",
        doc["document_key"],
        "Cards are masked",
        "Only the last four digits appear in any list.",
    )

    store.add_defect(
        "PAY",
        "High",
        "3-D Secure frame does not resize on small screens",
        status="Open",
        severity="Major",
    )
    store.add_defect(
        "PAY",
        "High",
        "Refund above captured amount returns 500",
        status="In Progress",
        severity="Critical",
    )
    store.add_defect(
        "PAY",
        "Medium",
        "Webhook retry waits 2 minutes, not 30 seconds",
        status="Open",
        severity="Minor",
    )
    store.add_defect(
        "SHOP", "Low", "Sort by newest ignores timezone", status="Resolved", severity="Trivial"
    )

    # Runs with results worth looking at: green, red, and still in flight.
    pay_cases = store.cases["PAY"]
    smoke = [c for c in pay_cases if "smoke" in c["tags"]]
    auto = [c for c in pay_cases if c["mode"] == "automation"]
    release_24 = store.releases["PAY"][1]["milestone_key"]

    green = store.add_run(
        "PAY",
        "Nightly 2026-12-08",
        [c["case_key"] for c in auto],
        milestone_key=release_24,
        assigned_to="Amira Hassan",
    )
    store.set_statuses(
        "PAY",
        green,
        {c["case_key"]: "passed" for c in auto},
        comments="nightly build 1184",
    )

    red = store.add_run(
        "PAY",
        "Nightly 2026-12-09",
        [c["case_key"] for c in auto],
        milestone_key=release_24,
        assigned_to="Jonas Weber",
    )
    failing = {
        "Refund above the captured amount is refused",
        "Webhook retry waits",
        "Failed delivery is retried with backoff",
        "Checkout shows the 3-D Secure frame",
    }
    outcome = {}
    for case in auto:
        if any(case["title"].startswith(f) for f in failing):
            outcome[case["case_key"]] = "failed"
        elif case["title"].startswith("Card is rejected"):
            outcome[case["case_key"]] = "blocked"
        else:
            outcome[case["case_key"]] = "passed"
    store.set_statuses("PAY", red, outcome, comments="nightly build 1191")
    # a retest history on one case, so `results history` has something to show
    first_failed = next(c["case_key"] for c in auto if c["title"].startswith("Refund above"))
    store.set_statuses("PAY", red, {first_failed: "passed"}, comments="fixed in 8f3c1d2, retested")
    store.set_statuses("PAY", red, {first_failed: "failed"}, comments="regressed on the next merge")

    manual = [c for c in pay_cases if c["mode"] == "manual"]
    reg = store.add_run(
        "PAY",
        "Release 2.4 regression",
        [c["case_key"] for c in smoke + manual],
        milestone_key=release_24,
        assigned_to="Priya Nair",
    )
    done = {c["case_key"]: "passed" for c in (smoke + manual)[: max(1, len(smoke + manual) // 2)]}
    store.set_statuses("PAY", reg, done, comments="manual pass, build 2.4.0-rc2")

    shop_cases = store.cases["SHOP"]
    shop_run = store.add_run(
        "SHOP",
        "Smoke 2026-12-09",
        [c["case_key"] for c in shop_cases if "smoke" in c["tags"]],
        assigned_to="Omar Khalil",
    )
    store.set_statuses(
        "SHOP",
        shop_run,
        {c["case_key"]: "passed" for c in shop_cases if "smoke" in c["tags"]},
        comments="smoke",
    )

    return store


def build() -> Store:
    """A fresh store with the demo data in it."""
    return seed_demo(Store())


__all__: typing.Final = ["STATUSES", "build", "seed_demo"]
