#!/usr/bin/env python3
"""AgentPay Guard: policy-checked AI-agent payments on Stellar testnet.

An autonomous agent proposes payments; a deterministic policy engine checks
allowlist, per-payment cap, daily cap and memo requirement before anything
is signed. Approved payments settle on Stellar testnet with an audit memo.
Rejected proposals never touch the network.
"""
import json, os, sys, urllib.request
from dataclasses import dataclass, field
from stellar_sdk import Keypair, Network, Server, TransactionBuilder, Asset

HORIZON = "https://horizon-testnet.stellar.org"
STATE = os.path.expanduser("~/.stellar-hacks/state.json")

@dataclass
class Policy:
    allowlist: set
    max_per_payment_xlm: float = 5.0
    max_daily_xlm: float = 12.0
    require_memo: bool = True
    spent_today: float = 0.0
    def check(self, dest, amount, memo):
        reasons = []
        if dest not in self.allowlist: reasons.append("destination not allowlisted")
        if amount <= 0: reasons.append("amount must be positive")
        if amount > self.max_per_payment_xlm: reasons.append(f"over per-payment cap {self.max_per_payment_xlm} XLM")
        if self.spent_today + amount > self.max_daily_xlm: reasons.append(f"over daily cap {self.max_daily_xlm} XLM")
        if self.require_memo and not memo: reasons.append("audit memo required")
        return reasons

def load_or_create():
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    if os.path.exists(STATE):
        return json.load(open(STATE))
    agent, vendor = Keypair.random(), Keypair.random()
    for kp in (agent, vendor):
        req = urllib.request.Request(f"https://friendbot.stellar.org?addr={kp.public_key}", headers={"User-Agent": "Mozilla/5.0"})
        urllib.request.urlopen(req, timeout=30).read()
    state = {"agent_secret": agent.secret, "agent": agent.public_key, "vendor": vendor.public_key}
    json.dump(state, open(STATE, "w")); os.chmod(STATE, 0o600)
    return state

def pay(server, source_kp, dest, amount, memo):
    acct = server.load_account(source_kp.public_key)
    tx = (TransactionBuilder(acct, Network.TESTNET_NETWORK_PASSPHRASE, base_fee=100)
          .append_payment_op(dest, Asset.native(), f"{amount:.7f}")
          .add_text_memo(memo[:28]).set_timeout(30).build())
    tx.sign(source_kp)
    return server.submit_transaction(tx)["hash"]

def main():
    state = load_or_create()
    server = Server(HORIZON)
    policy = Policy(allowlist={state["vendor"]})
    stranger = Keypair.random().public_key
    proposals = [
        ("pay vendor for API credits", state["vendor"], 2.5, "api-credits-dec"),
        ("pay unknown address", stranger, 1.0, "mystery"),
        ("pay vendor huge amount", state["vendor"], 500.0, "too-big"),
        ("pay vendor second invoice", state["vendor"], 3.0, "invoice-2"),
        ("pay vendor no memo", state["vendor"], 1.0, ""),
    ]
    results = []
    for label, dest, amount, memo in proposals:
        reasons = policy.check(dest, amount, memo)
        if reasons:
            results.append({"proposal": label, "decision": "REJECTED", "reasons": reasons})
            print(f"REJECTED  {label}: {'; '.join(reasons)}")
        else:
            h = pay(server, Keypair.from_secret(state["agent_secret"]), dest, amount, memo)
            policy.spent_today += amount
            results.append({"proposal": label, "decision": "PAID", "amount_xlm": amount, "tx": h})
            print(f"PAID      {label}: {amount} XLM tx={h}")
    json.dump({"agent": state["agent"], "vendor": state["vendor"], "results": results},
              open("results.json", "w"), indent=2)
    print("agent:", state["agent"]); print("vendor:", state["vendor"])

if __name__ == "__main__":
    main()
