import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import NAMESPACE_DNS, UUID, uuid5

from argon2 import PasswordHasher
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.crm import CrmNotes, Customers, Orders, Orderstatus
from app.models.document import Classification, Documents
from app.models.user import Department, Users

_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65_536,  # 64 MiB
    parallelism=4,
    hash_len=32,
    salt_len=16,
)

_DUMMY_HASH = _hasher.hash("nordic123")
SEED_NAMESPACE = uuid5(NAMESPACE_DNS, "entops.local.seed")


def seed_uuid(key: str) -> UUID:
    return uuid5(SEED_NAMESPACE, key)


def seed_users(session: Session) -> None:
    rows = [
        {
            "id": seed_uuid("user:astrid"),
            "email": "astrid@nordicworks.example",
            "full_name": "Astrid Lindqvist",
            "password_hash": _DUMMY_HASH,
            "department": Department.SALES,
            "roles": ["employee", "sales"],
        },
        {
            "id": seed_uuid("user:bjorn"),
            "email": "bjorn@nordicworks.example",
            "full_name": "Björn Gustafsson",
            "password_hash": _DUMMY_HASH,
            "department": Department.HR,
            "roles": ["employee", "hr"],
        },
        {
            "id": seed_uuid("user:freja"),
            "email": "freja@nordicworks.example",
            "full_name": "Freja Lindström",
            "password_hash": _DUMMY_HASH,
            "department": Department.ENGINEERING,
            "roles": ["employee", "engineering"],
        },
        {
            "id": seed_uuid("user:soren"),
            "email": "soren@nordicworks.example",
            "full_name": "Søren Lindholm",
            "password_hash": _DUMMY_HASH,
            "department": Department.SUPPORT,
            "roles": ["employee", "support"],
        },
        {
            "id": seed_uuid("user:ingrid"),
            "email": "ingrid@nordicworks.example",
            "full_name": "Ingrid Solberg",
            "password_hash": _DUMMY_HASH,
            "department": Department.MANAGEMENT,
            "roles": [
                "employee",
                "management",
                "sales",
                "hr",
                "engineering",
                "support",
            ],
        },
    ]

    stmt = (
        pg_insert(Users)
        .values(rows)
        .on_conflict_do_nothing(index_elements=[Users.email])
    )

    session.execute(stmt)
    session.flush()


def seed_customers(session: Session) -> None:
    astrid_id = seed_uuid("user:astrid")

    rows = [
        {
            "id": seed_uuid("customer:balticgrid"),
            "account_code": "ACC-SE-101",
            "name": "BalticGrid AB",
            "region": "Sweden",
            "tier": "Strategic",
            "assigned_sales_user_id": astrid_id,
        },
        {
            "id": seed_uuid("customer:oslo-marine"),
            "account_code": "ACC-NO-102",
            "name": "Oslo Marine Systems",
            "region": "Norway",
            "tier": "Enterprise",
            "assigned_sales_user_id": astrid_id,
        },
        {
            "id": seed_uuid("customer:helsinki-timber"),
            "account_code": "ACC-FI-103",
            "name": "Helsinki Timber Tech",
            "region": "Finland",
            "tier": "Growth",
            "assigned_sales_user_id": None,
        },
        {
            "id": seed_uuid("customer:copenhagen-wind"),
            "account_code": "ACC-DK-104",
            "name": "Copenhagen Wind Energy",
            "region": "Denmark",
            "tier": "Strategic",
            "assigned_sales_user_id": None,
        },
    ]

    stmt = (
        pg_insert(Customers)
        .values(rows)
        .on_conflict_do_nothing(index_elements=[Customers.account_code])
    )

    session.execute(stmt)
    session.flush()


def seed_orders(session: Session) -> None:
    balticgrid_id = seed_uuid("customer:balticgrid")
    oslo_marine_id = seed_uuid("customer:oslo-marine")
    helsinki_timber_id = seed_uuid("customer:helsinki-timber")
    copenhagen_wind_id = seed_uuid("customer:copenhagen-wind")

    rows = [
        {
            "id": seed_uuid("order:ORD-2026-1001"),
            "order_number": "ORD-2026-1001",
            "customer_id": balticgrid_id,
            "order_status": Orderstatus.DELIVERED,
            "amount_eur": Decimal("279000.00"),
            "order_date": datetime(2026, 2, 14, 9, 30, tzinfo=UTC),
            "notes": "6x SKU-ND-X400-W offshore wind drives delivered to Bothnian array.",  # noqa: E501
        },
        {
            "id": seed_uuid("order:ORD-2026-1002"),
            "order_number": "ORD-2026-1002",
            "customer_id": balticgrid_id,
            "order_status": Orderstatus.SHIPPED,
            "amount_eur": Decimal("93000.00"),
            "order_date": datetime(2026, 9, 20, 11, 0, tzinfo=UTC),
            "notes": "2x SKU-ND-X400-W spares + ArcticPlatinum SLA renewal batch.",
        },
        {
            "id": seed_uuid("order:ORD-2026-1003"),
            "order_number": "ORD-2026-1003",
            "customer_id": oslo_marine_id,
            "order_status": Orderstatus.DELIVERED,
            "amount_eur": Decimal("181600.00"),
            "order_date": datetime(2026, 4, 5, 14, 15, tzinfo=UTC),
            "notes": "4x SKU-ND-X400-M marine drives + 4x SKU-NS-G1-LTE telemetry gateways.",  # noqa: E501
        },
        {
            "id": seed_uuid("order:ORD-2026-1004"),
            "order_number": "ORD-2026-1004",
            "customer_id": helsinki_timber_id,
            "order_status": Orderstatus.DELAYED,
            "amount_eur": Decimal("111000.00"),
            "order_date": datetime(2026, 10, 2, 8, 45, tzinfo=UTC),
            "notes": "6x SKU-AP-S2-STD pumps delayed 3 weeks due to cast-housing QA rework.",  # noqa: E501
        },
        {
            "id": seed_uuid("order:ORD-2026-1005"),
            "order_number": "ORD-2026-1005",
            "customer_id": oslo_marine_id,
            "order_status": Orderstatus.PENDING,
            "amount_eur": Decimal("84000.00"),
            "order_date": datetime(2026, 11, 10, 10, 0, tzinfo=UTC),
            "notes": "2x SKU-ND-X400-M for Q4 vessel retrofit; awaiting PO deposit.",
        },
        {
            "id": seed_uuid("order:ORD-2026-1006"),
            "order_number": "ORD-2026-1006",
            "customer_id": copenhagen_wind_id,
            "order_status": Orderstatus.SHIPPED,
            "amount_eur": Decimal("228000.00"),
            "order_date": datetime(2026, 10, 18, 13, 20, tzinfo=UTC),
            "notes": "10x SKU-AP-S2-HD high-pressure pumps; FAT witnessed at SE-GOT-01.",  # noqa: E501
        },
        {
            "id": seed_uuid("order:ORD-2026-1007"),
            "order_number": "ORD-2026-1007",
            "customer_id": copenhagen_wind_id,
            "order_status": Orderstatus.DELAYED,
            "amount_eur": Decimal("186000.00"),
            "order_date": datetime(2026, 11, 1, 16, 0, tzinfo=UTC),
            "notes": "4x SKU-ND-X400-W held pending NordOS v4.2.9-LTS firmware validation.",  # noqa: E501
        },
    ]

    stmt = (
        pg_insert(Orders)
        .values(rows)
        .on_conflict_do_nothing(index_elements=[Orders.order_number])
    )

    session.execute(stmt)
    session.flush()


def seed_crm_notes(session: Session) -> None:
    rows = [
        {
            "id": seed_uuid("crm_note:1"),
            "customer_id": seed_uuid("customer:balticgrid"),
            "author_user_id": seed_uuid("user:astrid"),
            "content": (
                "Confirmed BalticGrid AB qualifies for the 1.5% early renewal uplift cap "  # noqa: E501
                "on ArcticPlatinum 24/7 if signed before Sept 1. Fleet units #11-#14 scheduled "  # noqa: E501
                "for NordOS v4.2.9-LTS maintenance window."
            ),
        },
        {
            "id": seed_uuid("crm_note:2"),
            "customer_id": seed_uuid("customer:oslo-marine"),
            "author_user_id": seed_uuid("user:astrid"),
            "content": (
                "Oslo Marine Systems is reviewing our quote for 2x SKU-ND-X400-M (ORD-2026-1005) "  # noqa: E501
                "and requested an upgrade comparison from ArcticGold to ArcticPlatinum 24/7 "  # noqa: E501
                "ahead of their Q4 vessel retrofit."
            ),
        },
        {
            "id": seed_uuid("crm_note:3"),
            "customer_id": seed_uuid("customer:helsinki-timber"),
            "author_user_id": seed_uuid("user:soren"),
            "content": (
                "Logged recurring ERR-608 seal heater warning on Pump Unit #03. Staged "
                "replacement SKU-SPR-HG2-KIT for next field visit and updated customer on "  # noqa: E501
                "ORD-2026-1004 delivery delay."
            ),
        },
        {
            "id": seed_uuid("crm_note:4"),
            "customer_id": seed_uuid("customer:copenhagen-wind"),
            "author_user_id": seed_uuid("user:ingrid"),
            "content": (
                "Copenhagen Wind Energy completed FAT witnessing at SE-GOT-01 for ORD-2026-1006. "  # noqa: E501
                "Grandfathered Net-60 payment terms confirmed for upcoming Nov 15 renewal."  # noqa: E501
            ),
        },
    ]

    stmt = (
        pg_insert(CrmNotes)
        .values(rows)
        .on_conflict_do_nothing(index_elements=[CrmNotes.id])
    )

    session.execute(stmt)
    session.flush()


def seed_documents(session: Session) -> None:
    manifest_path = (
        Path(__file__).resolve().parents[3] / "data" / "documents" / "manifest.json"
    )
    entries = json.loads(manifest_path.read_text(encoding="utf-8"))

    rows = [
        {
            "id": seed_uuid(f"document:{entry['source_path']}"),
            "title": entry["title"],
            "source_path": entry["source_path"],
            "department": Department(entry["department"]),
            "classification": Classification(entry["classification"]),
            "allowed_roles": entry["allowed_roles"],
        }
        for entry in entries
    ]

    stmt = pg_insert(Documents).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=[Documents.source_path],
        set_={
            "title": stmt.excluded.title,
            "department": stmt.excluded.department,
            "classification": stmt.excluded.classification,
            "allowed_roles": stmt.excluded.allowed_roles,
        },
    )

    session.execute(stmt)
    session.flush()


def run_seed() -> None:
    with SessionLocal() as session:
        seed_users(session)
        seed_customers(session)
        seed_orders(session)
        seed_crm_notes(session)
        seed_documents(session)
        session.commit()
    print("Seed completed successfully.")


if __name__ == "__main__":
    run_seed()
