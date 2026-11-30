# Contributing

Thank you for considering a contribution. This repository spans embedded firmware, backend services, smart contracts, mobile and web applications, and monitoring infrastructure. Please keep changes scoped to a component and state any cross-component assumptions.

## Current project status

This repository is a multi-component prototype. Production network operation, real-device deployment, live reward transactions, and claimed latency/throughput targets are not considered verified solely because code or architecture documentation exists. Review the [current Actions results](https://github.com/shreyashjagtap157/decentralized-iot-network/actions) and reproduce the relevant workflow before making claims.

## Before starting

1. Read the root README and the component-specific documentation.
2. Check open issues and pull requests for existing work.
3. For changes that affect device identity, network relaying, payment/reward logic, authentication, firmware updates or data collection, open an issue first to agree on the threat model and design.
4. Do not use real funds, production devices, personal data or public network infrastructure for tests without explicit authorization and a safe test plan.

## Component validation

Run the checks appropriate to the component you change and report exact commands and results. Examples from the existing project guide:

```bash
# Smart contracts
cd smart-contracts
npm ci
npm test

# Backend
cd ../backend-services
python -m pip install -r requirements.txt
pytest

# Web dashboard
cd ../web-dashboard
npm ci
npm test
```

Firmware and mobile validation depend on the supported board/toolchain and Flutter setup. Record hardware, firmware, toolchain and emulator/device versions. Do not claim end-to-end validation unless the complete path was exercised.

## Security and safety

- Never commit private keys, wallet seeds, API tokens, device credentials or production secrets.
- Treat device telemetry and user/network metadata as potentially sensitive.
- Validate device identity, authorization, message integrity, replay resistance and update authenticity.
- Treat smart-contract code and reward logic as security-critical. Require local-chain tests and independent review before any real-value deployment.
- Do not connect test builds to production wallets, contracts or infrastructure.
- Report vulnerabilities privately through GitHub Security Advisories if enabled; otherwise contact the repository owner privately. Do not publish exploit details before a fix is coordinated.

## Pull requests

- Keep changes focused and link the relevant issue.
- Include tests and exact validation evidence.
- Describe firmware/backend/API/contract compatibility and migration impact.
- Include threat-model changes for security-sensitive behavior.
- Document limitations and any unverified deployment assumptions.
- Do not claim production readiness based on a partial component test.

## AI-assisted contributions

AI-assisted research, design, code, tests and documentation are permitted when disclosed. Contributors remain responsible for every submitted line and claim.

In the pull request description, state whether generative AI or coding agents were used, identify tools/models and versions where practical, describe the assisted areas, and summarize human review and independent validation. Contributors must understand and explain their changes, verify provenance and licence compatibility, run relevant tests, inspect security implications and respond personally to review feedback.

Do not submit autonomous bulk changes, unverified generated code, fabricated test evidence, secrets or material with unknown provenance. If no generative AI was used, say: "AI assistance: none."
