import { createClient } from "https://esm.sh/genlayer-js@2.1.0";
import { studionet } from "https://esm.sh/genlayer-js@2.1.0/chains";

const $ = (id) => document.getElementById(id);
const address = window.CONTRACT_ADDRESS;
const ready = /^0x[0-9a-fA-F]{40}$/.test(address);
const reader = createClient({ chain: studionet });
const providers = [];
let writer = null;
let freshSeconds = 0;

const note = (text) => { $("note").textContent = text; };
const read = (functionName, args = []) => reader.readContract({ address, functionName, args });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

window.addEventListener("eip6963:announceProvider", (e) => {
  if (!providers.some((p) => p.info.uuid === e.detail.info.uuid)) providers.push(e.detail);
});
window.dispatchEvent(new Event("eip6963:requestProvider"));

async function useWallet(provider) {
  const [account] = await provider.request({ method: "eth_requestAccounts" });
  const chainId = "0x" + studionet.id.toString(16);
  try {
    await provider.request({ method: "wallet_switchEthereumChain", params: [{ chainId }] });
  } catch {
    await provider.request({
      method: "wallet_addEthereumChain",
      params: [{ chainId, chainName: studionet.name, rpcUrls: studionet.rpcUrls.default.http, nativeCurrency: studionet.nativeCurrency }],
    });
  }
  writer = createClient({ chain: studionet, account, provider });
  $("connect").textContent = account.slice(0, 6) + "…" + account.slice(-4);
  $("wallets").hidden = true;
  note("Wallet connected.");
}

$("connect").onclick = () => {
  const list = providers.length
    ? providers
    : window.ethereum ? [{ info: { name: "Browser wallet" }, provider: window.ethereum }] : [];
  if (!list.length) return note("No wallet found. Saved results can be read without one.");
  $("wallets").replaceChildren(...list.map((p) => {
    const b = document.createElement("button");
    b.className = "ghost";
    b.textContent = p.info.name;
    b.onclick = () => useWallet(p.provider).catch((e) => note("Wallet: " + (e.shortMessage || e.message)));
    return b;
  }));
  $("wallets").hidden = false;
};

function input() {
  const register = document.querySelector("input[name=register]:checked").value;
  const number = $("number").value.replace(/\s/g, "").toUpperCase();
  const name = $("name").value.trim();
  const [pattern, hint] = {
    NZ: [/^CC[0-9]{1,7}$/, "A New Zealand number looks like CC10769."],
    SCOT: [/^SC[0-9]{6}$/, "A Scottish number looks like SC008783."],
    AU: [/^[0-9]{11}$/, "An Australian ABN has 11 digits, like 50169561394."],
  }[register];
  if (!pattern.test(number)) throw new Error(hint);
  if (!name) throw new Error("Type the name the fundraiser gave you.");
  return { register, number, name };
}

async function getRecord(register, number) {
  const raw = await read("get_record", [register, number]);
  return raw ? JSON.parse(raw) : null;
}

function element(tag, text, cls) {
  const el = document.createElement(tag);
  el.textContent = text;
  if (cls) el.className = cls;
  return el;
}

async function show({ register, number, name }) {
  const rec = await getRecord(register, number);
  const box = $("result");
  if (!rec) {
    box.hidden = true;
    note("No saved result for this number yet. Use “Check the register now”.");
    return;
  }
  const match = await read("name_matches", [register, number, name]);
  const old = Date.now() / 1000 - rec.checked_at > freshSeconds;
  let [stamp, colour] = {
    VERIFIED: ["VERIFIED", "var(--ok)"],
    LAPSED: ["LAPSED", "var(--bad)"],
    NOT_ACTIVE: ["NOT ACTIVE", "var(--bad)"],
  }[rec.verdict];
  if (rec.verdict === "VERIFIED" && old) [stamp, colour] = ["RECHECK", "var(--warn)"];
  if (match !== "MATCH") [stamp, colour] = ["NAME DIFFERS", "var(--bad)"];
  const link = element("a", "Open the official register page");
  link.href = rec.source;
  link.target = "_blank";
  link.rel = "noopener";
  box.style.setProperty("--c", colour);
  box.replaceChildren(
    element("div", stamp, "stamp"),
    element("h3", rec.name),
    element("div", `${rec.number} · register status: ${rec.status}`),
    element("div", match === "MATCH"
      ? "The name you typed matches the registered name."
      : "The name you typed is NOT the name registered under this number. Do not rely on this number.", "match"),
    element("div", `Read on ${new Date(rec.checked_at * 1000).toLocaleString()} · checked ${rec.checks} time(s)${old ? " · this reading is old, check again" : ""}`),
    link,
  );
  box.hidden = false;
  note("");
}

async function recent() {
  if (!ready) return;
  const rows = JSON.parse(await read("get_recent"));
  if (!rows.length) return;
  $("recent").replaceChildren(...rows.map((r) => {
    const li = document.createElement("li");
    li.append(element("span", `${r.name} (${r.number})`), element("b", r.verdict.replace("_", " ")));
    return li;
  }));
}

function busy(on) {
  for (const b of document.querySelectorAll(".desk button")) b.disabled = on;
}

$("look").onclick = async () => {
  try {
    if (!ready) throw new Error("The contract address is not set yet.");
    const data = input();
    busy(true);
    note("Reading the saved result…");
    await show(data);
  } catch (e) {
    note(e.shortMessage || e.message);
  } finally {
    busy(false);
  }
};

$("form").onsubmit = async (event) => {
  event.preventDefault();
  let tick;
  try {
    if (!ready) throw new Error("The contract address is not set yet.");
    const data = input();
    if (!writer) throw new Error("Connect your wallet first (top right).");
    busy(true);
    $("result").hidden = true;
    const args = [data.register, data.number];
    const before = (await getRecord(...args))?.checks ?? 0;
    const started = Date.now();
    $("timer").hidden = false;
    $("stage").textContent = "Confirm in wallet";
    tick = setInterval(() => { $("secs").textContent = Math.floor((Date.now() - started) / 1000); }, 500);
    const estimate = await writer.estimateTransactionFeesForWrite({ address, functionName: "check", args, value: 0n });
    await writer.writeContract({
      address, functionName: "check", args, value: 0n,
      fees: { distribution: estimate.distribution, feeValue: estimate.feeValue },
    });
    $("stage").textContent = "Validators reading";
    note("Validators are reading the government page. This can take a few minutes.");
    let done = false;
    for (let i = 0; i < 60 && !done; i++) {
      await sleep(5000);
      done = ((await getRecord(...args))?.checks ?? 0) > before;
    }
    if (!done) throw new Error("No new result was recorded. The register page may not have been readable, or the network is slow. Nothing was changed.");
    $("stage").textContent = "Transaction Success";
    await show(data);
    await recent();
  } catch (e) {
    $("stage").textContent = "Not completed";
    note(e.shortMessage || e.message);
  } finally {
    clearInterval(tick);
    busy(false);
    setTimeout(() => { $("timer").hidden = true; }, 4000);
  }
};

if (ready) {
  read("get_fresh_seconds").then((n) => { freshSeconds = Number(n); }).then(recent).catch(() => note("Could not reach the contract. Refresh the page."));
}
