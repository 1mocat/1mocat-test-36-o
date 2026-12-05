#!/usr/bin/env python3
"""Build organization.json from the organization CSV files."""

from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUTPUT = ROOT / "organization.json"


def read_csv(filename: str) -> list[dict[str, str]]:
    with (DATA / filename).open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source))


def build_organization() -> dict:
    departments = read_csv("departments.csv")
    employees = read_csv("employees.csv")
    projects = read_csv("projects.csv")

    employees_by_department: dict[str, list[dict]] = {}
    employee_names: dict[str, str] = {}
    for row in employees:
        employee = {
            "id": row["id"],
            "name": row["name"],
            "position": row["position"],
            "skills": [skill.strip() for skill in row["skills"].split(";") if skill.strip()],
            "years_of_service": int(row["years_of_service"]),
        }
        employees_by_department.setdefault(row["department_id"], []).append(employee)
        employee_names[row["id"]] = row["name"]

    projects_by_department: dict[str, list[dict]] = {}
    for row in projects:
        projects_by_department.setdefault(row["department_id"], []).append(
            {
                "name": row["name"],
                "status": row["status"],
                "members": [
                    employee_names[member_id]
                    for member_id in row["member_ids"].split(";")
                    if member_id in employee_names
                ],
                "deadline": row["deadline"],
            }
        )

    department_data = [
        {
            "id": row["id"],
            "name": row["name"],
            "budget": float(row["budget"]),
            "employees": employees_by_department.get(row["id"], []),
            "projects": projects_by_department.get(row["id"], []),
        }
        for row in departments
    ]
    all_employees = [person for dept in department_data for person in dept["employees"]]
    skill_distribution = Counter(
        skill for person in all_employees for skill in person["skills"]
    )
    status_distribution = Counter(
        project["status"] for dept in department_data for project in dept["projects"]
    )

    return {
        "metadata": {
            "version": "1.0.0",
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "generator": "orgjson/generate.py",
        },
        "organization": {
            "name": "Example Organization",
            "founded": "2000-01-01",
            "departments": department_data,
        },
        "statistics": {
            "averageDepartmentBudget": sum(dept["budget"] for dept in department_data)
            / len(department_data),
            "totalEmployees": len(all_employees),
            "skillDistribution": dict(sorted(skill_distribution.items())),
            "departmentSizes": {
                dept["name"]: len(dept["employees"]) for dept in department_data
            },
            "projectStatusDistribution": dict(sorted(status_distribution.items())),
            "averageYearsOfService": sum(
                person["years_of_service"] for person in all_employees
            )
            / len(all_employees),
        },
    }


def main() -> None:
    OUTPUT.write_text(json.dumps(build_organization(), indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
