"""Generate realistic, slightly messy voter datasets under Spark/data/ for PySpark SME practice."""

import csv
import json
import os
import random
from datetime import date, datetime, timedelta
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

COUNTIES = {
    "King": ["D-01", "D-02", "D-03"],
    "Pierce": ["D-04", "D-05"],
    "Snohomish": ["D-06", "D-07"],
    "Spokane": ["D-08", "D-09"],
}

PARTIES = ["DEM", "REP", "IND", "LIB", "GRN", "UNA"]
PARTY_WEIGHTS = [0.36, 0.28, 0.22, 0.04, 0.03, 0.07]

INDIAN_FIRST_NAMES = [
    "Aarav", "Ananya", "Arun", "Arjun", "Deepak", "Divya", "Harish", "Ishaan",
    "Kavya", "Kiran", "Meera", "Neha", "Nikhil", "Pooja", "Pranav", "Priya",
    "Rahul", "Rohan", "Sanjay", "Shreya", "Siddharth", "Sneha", "Vikram", "Vivek",
]
INDIAN_LAST_NAMES = [
    "Sharma", "Patel", "Iyer", "Nair", "Reddy", "Kulkarni", "Deshmukh", "Rao",
    "Menon", "Gupta", "Joshi", "Verma", "Subramanian", "Krishnamurthy", "Bhat", "Agarwal",
]

AMERICAN_FIRST_NAMES = [
    "Alice", "Benjamin", "Charlotte", "Daniel", "Emily", "Frank", "Grace", "Hannah",
    "Jacob", "Katherine", "Liam", "Madison", "Noah", "Olivia", "Parker", "Quinn",
    "Rachel", "Samuel", "Taylor", "Victoria", "William", "Zachary",
]
AMERICAN_LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Wilson",
    "Anderson", "Taylor", "Thomas", "Moore", "Jackson", "Martin", "Clark", "Lewis",
]

ELECTIONS = [
    ("2022-GEN", date(2022, 11, 8)),
    ("2024-PRI", date(2024, 8, 6)),
    ("2024-GEN", date(2024, 11, 5)),
]


def generate_precincts(rng: random.Random) -> list[dict]:
    precincts = []
    idx = 1
    for county, districts in COUNTIES.items():
        for district in districts:
            for sub in range(1, 4):
                precincts.append(
                    {
                        "precinct_id": f"P-{idx:03d}",
                        "county": county,
                        "district": district,
                        "polling_location": f"{county} Community Center #{sub}",
                        "registered_target": rng.randint(400, 1200),
                    }
                )
                idx += 1
    return precincts


def generate_voters(
    rng: random.Random, precincts: list[dict], num_voters: int = 5000
) -> list[dict]:
    precinct_ids = [p["precinct_id"] for p in precincts]
    rows = []

    for i in range(1, num_voters + 1):
        voter_id = f"V-{100000 + i}"
        if rng.random() < 0.45:
            first = rng.choice(INDIAN_FIRST_NAMES)
            last = rng.choice(INDIAN_LAST_NAMES)
        else:
            first = rng.choice(AMERICAN_FIRST_NAMES)
            last = rng.choice(AMERICAN_LAST_NAMES)
        birth_year = rng.randint(1940, 2008)
        age = 2024 - birth_year
        reg_date = date(2016, 1, 1) + timedelta(days=rng.randint(0, 3100))
        updated_at = datetime.combine(reg_date, datetime.min.time()) + timedelta(
            days=rng.randint(0, 365)
        )
        precinct_id = rng.choice(precinct_ids)
        party = rng.choices(PARTIES, weights=PARTY_WEIGHTS, k=1)[0]
        status = rng.choices(["ACTIVE", "INACTIVE", "PENDING"], weights=[0.84, 0.12, 0.04], k=1)[0]

        # Inject realistic data quality issues (~4% of rows)
        roll = rng.random()
        if roll < 0.01:
            # Underage / bad age
            age = rng.choice([15, 16, -3, 150])
        elif roll < 0.02:
            # Whitespace & casing messiness
            first = f"  {first.lower()} "
            party = f" {party.lower()} "
        elif roll < 0.03:
            # Missing precinct
            precinct_id = ""
        elif roll < 0.035:
            # Missing voter_id
            voter_id = ""

        row = {
            "voter_id": voter_id,
            "first_name": first,
            "last_name": last,
            "age": age,
            "party": party,
            "precinct_id": precinct_id,
            "status": status,
            "registration_date": reg_date.isoformat(),
            "updated_at": updated_at.isoformat(sep=" "),
        }
        rows.append(row)

        # Inject ~5% duplicate registrations (e.g., address/party updates)
        if voter_id and rng.random() < 0.05:
            newer_update = updated_at + timedelta(days=rng.randint(10, 400))
            dup_row = dict(row)
            dup_row["precinct_id"] = rng.choice(precinct_ids)
            dup_row["party"] = rng.choices(PARTIES, weights=PARTY_WEIGHTS, k=1)[0]
            dup_row["updated_at"] = newer_update.isoformat(sep=" ")
            rows.append(dup_row)

    rng.shuffle(rows)
    return rows


def generate_ballot_events(
    rng: random.Random, voters: list[dict]
) -> list[dict]:
    valid_voters = [v for v in voters if v["voter_id"]]
    seen_ids = set()
    unique_voters = []
    for v in valid_voters:
        if v["voter_id"] not in seen_ids:
            seen_ids.add(v["voter_id"])
            unique_voters.append(v)

    events = []
    event_seq = 1
    for election_id, election_date in ELECTIONS:
        turnout_rate = 0.72 if election_id == "2024-GEN" else (0.58 if election_id == "2022-GEN" else 0.35)
        for v in unique_voters:
            if rng.random() > turnout_rate:
                continue

            cast_offset = rng.randint(-14, 1)  # mail-in before election day or 1 day late
            cast_dt = datetime.combine(election_date, datetime.min.time()) + timedelta(
                days=cast_offset, hours=rng.randint(7, 20), minutes=rng.randint(0, 59)
            )
            channel = rng.choices(["MAIL", "IN_PERSON", "DROP_BOX"], weights=[0.55, 0.30, 0.15], k=1)[0]
            ballot_status = rng.choices(
                ["ACCEPTED", "PROVISIONAL", "REJECTED", "CURED"],
                weights=[0.93, 0.03, 0.02, 0.02],
                k=1,
            )[0]

            events.append(
                {
                    "event_id": f"B-{event_seq:07d}",
                    "voter_id": v["voter_id"],
                    "election_id": election_id,
                    "precinct_id": v["precinct_id"] or "P-001",
                    "channel": channel,
                    "ballot_status": ballot_status,
                    "cast_timestamp": cast_dt.isoformat(),
                }
            )
            event_seq += 1

            # Inject ~0.4% duplicate-ballot anomalies for fraud/data-quality detection
            if rng.random() < 0.004:
                dup_dt = cast_dt + timedelta(hours=rng.randint(1, 5))
                events.append(
                    {
                        "event_id": f"B-{event_seq:07d}",
                        "voter_id": v["voter_id"],
                        "election_id": election_id,
                        "precinct_id": v["precinct_id"] or "P-001",
                        "channel": "IN_PERSON",
                        "ballot_status": "ACCEPTED",
                        "cast_timestamp": dup_dt.isoformat(),
                    }
                )
                event_seq += 1

    return events


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(2026)

    precincts = generate_precincts(rng)
    voters = generate_voters(rng, precincts, num_voters=5000)
    ballot_events = generate_ballot_events(rng, voters)

    precincts_path = DATA_DIR / "precincts.json"
    with precincts_path.open("w", encoding="utf-8") as f:
        json.dump(precincts, f, indent=2)

    voters_path = DATA_DIR / "voters.csv"
    with voters_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "voter_id",
                "first_name",
                "last_name",
                "age",
                "party",
                "precinct_id",
                "status",
                "registration_date",
                "updated_at",
            ],
        )
        writer.writeheader()
        writer.writerows(voters)

    ballots_path = DATA_DIR / "ballot_events.jsonl"
    with ballots_path.open("w", encoding="utf-8") as f:
        for ev in ballot_events:
            f.write(json.dumps(ev) + "\n")

    print(f"Generated {len(precincts)} precincts -> {precincts_path}")
    print(f"Generated {len(voters)} voter rows -> {voters_path}")
    print(f"Generated {len(ballot_events)} ballot events -> {ballots_path}")


if __name__ == "__main__":
    main()
