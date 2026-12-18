"""Runs the contract logic on a PC with a fake genlayer module.  python tests/test_contract.py"""
import json, sys, types, pathlib

page = {"text": "", "fail": False}
clock = {"datetime": "2026-12-16T12:00:00Z"}


def render(url, **kw):
    if page["fail"]:
        raise Exception("down")
    return page["text"]


class _Public:
    write = staticmethod(lambda f: f)
    view = staticmethod(lambda f: f)


gl = types.SimpleNamespace(
    Contract=object,
    public=_Public,
    message_raw=clock,
    nondet=types.SimpleNamespace(web=types.SimpleNamespace(render=render)),
    eq_principle=types.SimpleNamespace(strict_eq=lambda f: f()),
)
fake = types.ModuleType("genlayer")
fake.gl, fake.u256, fake.TreeMap = gl, int, dict
fake.__all__ = ["gl", "u256", "TreeMap"]
sys.modules["genlayer"] = fake

src = pathlib.Path(__file__).parent.parent / "contract" / "charity_check.py"
ns = {}
exec(compile(src.read_text(encoding="utf-8"), str(src), "exec"), ns)

c = ns["CharityCheck"].__new__(ns["CharityCheck"])
c.records, c.keys = {}, {}
c.__init__(600)

NZ = "This is the charity information for: CCF Foundation Limited.\nRegistration number:\nCC10769\nCurrent Status:\n{}\n"
SC = "Home\n# North East Mountain Trust\nSC008783Registered charity from 06 June 1980\nCharity Status: {}\n"


def raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


def rec(r, n):
    return json.loads(c.get_record(r, n))


page["text"] = NZ.format("Deregistered"); c.check("NZ", "CC10769")
assert rec("NZ", "CC10769")["verdict"] == "NOT_ACTIVE"
page["text"] = SC.format("Active"); c.check("scot", " sc008783 ")
assert rec("SCOT", "SC008783")["verdict"] == "VERIFIED"
assert rec("SCOT", "SC008783")["name"] == "North East Mountain Trust"
assert c.name_matches("SCOT", "SC008783", "the north east mountain trust") == "MATCH"
assert c.name_matches("SCOT", "SC008783", "North East Trust") == "MISMATCH"
page["text"] = SC.format("Removed"); c.check("SCOT", "SC008783")
assert rec("SCOT", "SC008783")["verdict"] == "LAPSED"
page["text"] = SC.format("Inactive"); c.check("SCOT", "SC008783")
assert rec("SCOT", "SC008783")["verdict"] == "LAPSED"

before = c.get_record("SCOT", "SC008783")
page["fail"] = True
assert raises(lambda: c.check("SCOT", "SC008783"))
page["fail"] = False
page["text"] = "Sorry, page not found"
assert raises(lambda: c.check("SCOT", "SC008783"))
page["text"] = SC.format("Active")
assert raises(lambda: c.check("SCOT", "SC000001"))  # page shows another charity
assert c.get_record("SCOT", "SC008783") == before

AU = ("Current details for ABN 50 169 561 394\nEntity name:\tAUSTRALIAN RED CROSS SOCIETY\n"
      "ABN status:\t{} from 01 Jul 2000\n{}\n")
ACNC = "AUSTRALIAN RED CROSS SOCIETY is registered with the Australian Charities and Not-for-profits Commission (ACNC)"
abn = "50169561394"
page["text"] = AU.format("Active", ACNC); c.check("AU", abn)
assert rec("AU", abn)["verdict"] == "VERIFIED"
assert c.name_matches("AU", abn, "Australian Red Cross Society") == "MATCH"
page["text"] = AU.format("Active", ""); c.check("AU", abn)
assert rec("AU", abn)["verdict"] == "LAPSED"
page["text"] = AU.format("Cancelled", ACNC); c.check("AU", abn)
assert rec("AU", abn)["status"] == "Cancelled" and rec("AU", abn)["verdict"] == "LAPSED"

for bad in [("IN", "CC1"), ("NZ", "CC1/../x"), ("NZ", "CC1?a=1"), ("SCOT", "SC12")]:
    assert raises(lambda: c.check(*bad))
assert c.get_total() == 3 and len(json.loads(c.get_recent())) == 3
print("ALL TESTS PASSED")
