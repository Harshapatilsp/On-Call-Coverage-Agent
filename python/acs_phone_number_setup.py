"""Utility script to search, purchase, list, update, and release Azure Communication Services phone numbers.

Prerequisites:
  pip install azure-communication-phonenumbers azure-identity

Configuration is now HARD-CODED (per request) instead of using environment variables.
WARNING: Do NOT commit real secrets in production code.

Usage examples:
  python acs_phone_number_setup.py search --country US --type TOLL_FREE --area-code 833
  python acs_phone_number_setup.py purchase --search-id <SEARCH_ID>
  python acs_phone_number_setup.py list
  python acs_phone_number_setup.py get --phone-number +18001234567
  python acs_phone_number_setup.py update --phone-number +18001234567 --calling OUTBOUND --sms OUTBOUND
  python acs_phone_number_setup.py release --phone-number +18001234567

Note: Purchasing / releasing incurs cost & is irreversible immediately; be sure before executing.
"""

from __future__ import annotations
import os  # retained if future dynamic path logic is needed
import argparse
from typing import Optional

from azure.communication.phonenumbers import (
    PhoneNumbersClient,
    PhoneNumberCapabilityType,
    PhoneNumberAssignmentType,
    PhoneNumberType,
    PhoneNumberCapabilities
)
from azure.identity import DefaultAzureCredential  # still imported if switching back to Entra ID

# HARD-CODED CONFIG (Replace with env-based approach for real deployments)
HARD_CODED = {
    "ACS_CONNECTION_STRING": "endpoint=https://example.communication.azure.com/;accesskey=HARDCODED_KEY"
    # If you wanted Entra ID instead, you'd add endpoint and credentials here.
}


def _get_client() -> PhoneNumbersClient:
    connection_string = HARD_CODED["ACS_CONNECTION_STRING"]
    return PhoneNumbersClient.from_connection_string(connection_string)


def search_numbers(country: str, number_type: str, assignment: str, calling: str, sms: str, area_code: Optional[str]) -> None:
    client = _get_client()
    capabilities = PhoneNumberCapabilities(
        calling=getattr(PhoneNumberCapabilityType, calling),
        sms=getattr(PhoneNumberCapabilityType, sms)
    )
    poller = client.begin_search_available_phone_numbers(
        country,
        getattr(PhoneNumberType, number_type),
        getattr(PhoneNumberAssignmentType, assignment),
        capabilities,
        area_code=area_code,
        polling=True
    )
    result = poller.result()
    print("Search id:", result.search_id)
    print("Reserved numbers:")
    for n in result.phone_numbers:
        print("  ", n)


def purchase_numbers(search_id: str) -> None:
    client = _get_client()
    poller = client.begin_purchase_phone_numbers(search_id, polling=True)
    poller.result()
    print("Purchase status:", poller.status())


def list_numbers() -> None:
    client = _get_client()
    numbers = client.list_purchased_phone_numbers()
    print("Purchased phone numbers:")
    for info in numbers:
        print(f"  {info.phone_number} | country={info.country_code} | assignment={info.assignment_type} | type={info.phone_number_type}")


def get_number(phone_number: str) -> None:
    client = _get_client()
    info = client.get_purchased_phone_number(phone_number)
    print(f"Phone number: {info.phone_number}\nCountry code: {info.country_code}\nAssignment: {info.assignment_type}\nType: {info.phone_number_type}")


def update_number(phone_number: str, calling: str, sms: str) -> None:
    client = _get_client()
    poller = client.begin_update_phone_number_capabilities(
        phone_number,
        getattr(PhoneNumberCapabilityType, calling),
        getattr(PhoneNumberCapabilityType, sms),
        polling=True
    )
    poller.result()
    print("Update status:", poller.status())


def release_number(phone_number: str) -> None:
    client = _get_client()
    poller = client.begin_release_phone_number(phone_number)
    poller.result()
    print("Release status:", poller.status())


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="ACS Phone Number Management")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("search", help="Search available phone numbers")
    s.add_argument("--country", default="US")
    s.add_argument("--type", default="TOLL_FREE", help="PhoneNumberType enum name")
    s.add_argument("--assignment", default="APPLICATION", help="PhoneNumberAssignmentType enum name")
    s.add_argument("--calling", default="INBOUND", help="PhoneNumberCapabilityType for calling")
    s.add_argument("--sms", default="INBOUND_OUTBOUND", help="PhoneNumberCapabilityType for sms")
    s.add_argument("--area-code")

    pch = sub.add_parser("purchase", help="Purchase reserved numbers from a search")
    pch.add_argument("--search-id", required=True)

    sub.add_parser("list", help="List purchased phone numbers")

    g = sub.add_parser("get", help="Get a single purchased phone number")
    g.add_argument("--phone-number", required=True)

    u = sub.add_parser("update", help="Update capabilities of a phone number")
    u.add_argument("--phone-number", required=True)
    u.add_argument("--calling", default="OUTBOUND")
    u.add_argument("--sms", default="OUTBOUND")

    r = sub.add_parser("release", help="Release a purchased phone number")
    r.add_argument("--phone-number", required=True)

    return p


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.command == "search":
            search_numbers(args.country, args.type, args.assignment, args.calling, args.sms, args.area_code)
        elif args.command == "purchase":
            purchase_numbers(args.search_id)
        elif args.command == "list":
            list_numbers()
        elif args.command == "get":
            get_number(args.phone_number)
        elif args.command == "update":
            update_number(args.phone_number, args.calling, args.sms)
        elif args.command == "release":
            release_number(args.phone_number)
    except Exception as ex:
        print("Exception:")
        print(ex)


if __name__ == "__main__":
    main()
