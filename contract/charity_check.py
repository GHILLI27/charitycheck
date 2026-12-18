# v0.2.16
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *

import json
import re
from datetime import datetime

# Only these three government registers are read. Callers never supply a URL:
# the contract builds it from a strictly validated registration number.
REGISTERS = {
    "NZ": {
        "number": r"CC[0-9]{1,7}",
        "url": "https://register.charities.govt.nz/Charity/{}",
        "active": "Registered",
    },
    "SCOT": {
        "number": r"SC[0-9]{6}",
        "url": "https://www.oscr.org.uk/about-charities/search-the-register/charity-details?number={}",
        "active": "Active",
    },
    "AU": {
        "number": r"[0-9]{11}",
        "url": "https://abr.business.gov.au/ABN/View/{}",
        "active": "Registered",
    },
}


def clean_key(register: str, number: str) -> tuple:
    register = register.strip().upper()
    number = number.strip().upper()
    if register not in REGISTERS:
        raise Exception("register must be NZ, SCOT or AU")
    if not re.fullmatch(REGISTERS[register]["number"], number):
        raise Exception("registration number has the wrong format")
    return register, number


def norm_name(name: str) -> str:
    text = name.casefold().replace("&", " and ")
    words = "".join(c if c.isalnum() else " " for c in text).split()
    if words and words[0] == "the":
        words = words[1:]
    return " ".join(words)


def parse_page(register: str, number: str, page: str):
    """Return (official_name, status) or None. Plain code, no AI judgement."""
    text = page.replace("\r", "").replace("*", "").replace("\xa0", " ")
    if register == "AU":
        num = re.search(r"details for ABN\s*([0-9][0-9 ]{9,15}[0-9])", text, re.I)
        abn = re.search(r"ABN status:\s*([A-Za-z]+)", text, re.I)
        name = re.search(r"Entity name:\s*([^\n]+?)\s*(?:\n|ABN status|$)", text, re.I)
        if not (num and abn and name) or num.group(1).replace(" ", "") != number:
            return None
        charity = re.search(
            r"is registered with the\s+Australian Charities and Not-for-profits Commission",
            text,
            re.I,
        )
        official = name.group(1).strip(" .#\t")
        if not official or len(official) > 200:
            return None
        if abn.group(1).capitalize() != "Active":
            return official, abn.group(1).capitalize()
        return official, "Registered" if charity else "Unlisted"
    if register == "NZ":
        num = re.search(r"Registration number:\s*(CC[0-9]+)", text, re.I)
        status = re.search(r"Current Status:\s*([A-Za-z]+)", text, re.I)
        name = re.search(
            r"charity information for:\s*([^\n]+?)\s*(?:\n|Registration number|Current Status|$)",
            text,
            re.I,
        )
        if not (num and status and name) or num.group(1).upper() != number:
            return None
        official = name.group(1)
    else:
        num = re.search(number + r"\s*Registered charity", text, re.I)
        status = re.search(r"Charity Status:\s*([A-Za-z]+)", text, re.I)
        if not (num and status):
            return None
        before = [l.strip(" #\t") for l in text[: num.start()].split("\n")]
        before = [l for l in before if l]
        if not before:
            return None
        official = before[-1]
    official = official.strip(" .#\t")
    if not official or len(official) > 200:
        return None
    return official, status.group(1).capitalize()


class CharityCheck(gl.Contract):
    fresh_seconds: u256
    total: u256
    records: TreeMap[str, str]
    keys: TreeMap[str, str]

    def __init__(self, fresh_seconds: int):
        if fresh_seconds < 60:
            raise Exception("fresh_seconds must be at least 60")
        self.fresh_seconds = u256(fresh_seconds)
        self.total = u256(0)

    def _now(self) -> int:
        stamp = gl.message_raw["datetime"].replace("Z", "+00:00")
        return int(datetime.fromisoformat(stamp).timestamp())

    @gl.public.write
    def check(self, register: str, number: str) -> None:
        register, number = clean_key(register, number)
        url = REGISTERS[register]["url"].format(number)

        def read_register() -> str:
            try:
                page = gl.nondet.web.render(url, mode="text", wait_after_loaded="3s")
            except Exception:
                return "UNREADABLE"
            found = parse_page(register, number, page)
            if found is None:
                print("Could not parse register page. Start of page:", page[:1500])
                return "UNREADABLE"
            return json.dumps({"name": found[0], "status": found[1]}, sort_keys=True)

        agreed = gl.eq_principle.strict_eq(read_register)
        if agreed == "UNREADABLE":
            # Nothing is written, so a site outage can never change a record.
            raise Exception("register page could not be read; nothing was changed")

        data = json.loads(agreed)
        key = register + ":" + number
        old = None
        if key in self.records:
            old = json.loads(self.records[key])
        else:
            self.keys[str(int(self.total))] = key
            self.total = u256(int(self.total) + 1)

        if data["status"] == REGISTERS[register]["active"]:
            verdict = "VERIFIED"
        elif old is not None and old["verdict"] in ("VERIFIED", "LAPSED"):
            verdict = "LAPSED"
        else:
            verdict = "NOT_ACTIVE"

        self.records[key] = json.dumps(
            {
                "register": register,
                "number": number,
                "name": data["name"],
                "status": data["status"],
                "verdict": verdict,
                "checked_at": self._now(),
                "checks": 1 if old is None else old["checks"] + 1,
                "source": url,
            },
            sort_keys=True,
        )

    @gl.public.view
    def get_record(self, register: str, number: str) -> str:
        register, number = clean_key(register, number)
        key = register + ":" + number
        if key not in self.records:
            return ""
        return self.records[key]

    @gl.public.view
    def name_matches(self, register: str, number: str, claimed_name: str) -> str:
        register, number = clean_key(register, number)
        key = register + ":" + number
        if key not in self.records:
            return "UNCHECKED"
        official = json.loads(self.records[key])["name"]
        return "MATCH" if norm_name(official) == norm_name(claimed_name) else "MISMATCH"

    @gl.public.view
    def get_total(self) -> int:
        return int(self.total)

    @gl.public.view
    def get_fresh_seconds(self) -> int:
        return int(self.fresh_seconds)

    @gl.public.view
    def get_recent(self) -> str:
        out = []
        last = int(self.total)
        for i in range(last - 1, max(last - 11, -1), -1):
            out.append(json.loads(self.records[self.keys[str(i)]]))
        return json.dumps(out)
