# AgentPay Guard — policy-checked AI agent payments on Stellar

AI agents are starting to pay for APIs, data and compute on their own. The
risk is obvious: a buggy or manipulated agent can drain a wallet in one
transaction. AgentPay Guard puts a deterministic policy engine between the
agent's payment proposals and the Stellar network.

## How it works
1. The agent proposes a payment (destination, amount, memo).
2. The policy engine checks: destination allowlist, per-payment cap,
   daily cap, and a required audit memo.
3. Approved payments settle on Stellar (testnet here) with the memo as an
   on-chain audit trail. Rejected proposals never touch the network and
   return machine-readable reasons the agent can act on.

## Live testnet run (18 Dec 2026)
- Agent account: `GDWYURJGEJ3WSCDALLIQIGZI54EUCKH6Q66QFE7YSWGF44AKYKEA7TFE`
- Vendor account: `GCOAH5AQDCHLQLXV352WDXVST4TS2NQ5JJTMSBC7JSGSYYYKCUXGJ52H`
- PAID 2.5 XLM (API credits) — tx `3b48e8d052c3ff08aeabb36803ec81b7222c4c7005649494750a3b8db95710f1`
- REJECTED unknown address — not allowlisted
- REJECTED 500 XLM — over per-payment and daily caps
- PAID 3.0 XLM (invoice 2) — tx `65f77338144392bb12311351b9eeb0a0a9b317f571881808bf8eaa381dea88bc`
- REJECTED no-memo payment — audit memo required

Verify on Stellar Expert (testnet): https://stellar.expert/explorer/testnet

## Run it
```
pip install stellar-sdk
python agent_pay_guard.py
```
First run creates fresh testnet accounts via Friendbot and stores the agent
key locally (0600, never committed). Results land in `results.json`.

## Why Stellar
Fast, cheap, final payments with native memos make the audit trail free.
The same policy layer works unchanged on mainnet with USDC.
