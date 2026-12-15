"""Confirm connectivity to an LLM deployed in Microsoft Foundry.

Check 1 - CrewAI:  builds a crewai.LLM pointed at the Foundry deployment and
                   sends a one-line prompt (this is the path your crews will use).
Check 2 - Foundry: (optional) connects with the azure-ai-projects SDK via the
                   project endpoint + Entra ID, and calls the same deployment.

Configure values in .env, then run:
    .venv\\Scripts\\python.exe test_foundry_connection.py
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv(override=True)

PROMPT = "Reply with exactly: Connection OK"


def require(*names: str) -> bool:
    missing = [n for n in names if not os.getenv(n)]
    if missing:
        print(f"  ! Missing in .env: {', '.join(missing)}")
        return False
    return True


def check_crewai() -> bool:
    print("\n[1] CrewAI -> Foundry deployment")
    if not require("AZURE_ENDPOINT", "AZURE_API_KEY", "AZURE_DEPLOYMENT_NAME"):
        return False

    from crewai import LLM

    deployment = os.environ["AZURE_DEPLOYMENT_NAME"]
    print(f"  endpoint:   {os.environ['AZURE_ENDPOINT']}")
    print(f"  deployment: {deployment}")
    try:
        # Reasoning models (o-series, gpt-5) reject non-default temperature,
        # so leave it unset.
        llm = LLM(model=f"azure/{deployment}")
        reply = llm.call(PROMPT)
        print(f"  model said: {str(reply).strip()}")
        print("  PASS")
        return True
    except Exception as e:  # noqa: BLE001 - surface any connection/auth error
        print(f"  FAIL: {type(e).__name__}: {e}")
        return False


def check_foundry_sdk() -> bool | None:
    print("\n[2] azure-ai-projects SDK -> Foundry project")
    endpoint = os.getenv("FOUNDRY_PROJECT_ENDPOINT")
    if not endpoint:
        print("  SKIPPED (FOUNDRY_PROJECT_ENDPOINT not set)")
        return None
    if not require("AZURE_DEPLOYMENT_NAME"):
        return False

    from azure.ai.projects import AIProjectClient
    from azure.identity import DefaultAzureCredential

    print(f"  project:    {endpoint}")
    try:
        with AIProjectClient(endpoint=endpoint, credential=DefaultAzureCredential()) as project:
            client = project.get_openai_client()
            resp = client.chat.completions.create(
                model=os.environ["AZURE_DEPLOYMENT_NAME"],
                messages=[{"role": "user", "content": PROMPT}],
            )
        print(f"  model said: {resp.choices[0].message.content.strip()}")
        print("  PASS")
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  FAIL: {type(e).__name__}: {e}")
        return False


if __name__ == "__main__":
    results = [check_crewai(), check_foundry_sdk()]
    ran = [r for r in results if r is not None]
    ok = bool(ran) and all(ran)
    print("\nRESULT:", "all checks passed" if ok else "connection check failed")
    sys.exit(0 if ok else 1)
