from pathlib import Path

from app.main import app

OUTPUT_PATH = Path(__file__).resolve().parents[3] / "docs" / "gemini_api.md"


def build_markdown() -> str:
    schema = app.openapi()
    lines = [
        "# GeminiAI API Context",
        "",
        "This file is generated automatically from the FastAPI OpenAPI schema.",
        "",
        f"API title: {schema.get('info', {}).get('title', 'Unknown')}",
        f"API version: {schema.get('info', {}).get('version', 'Unknown')}",
        "",
        "## Endpoints",
        "",
    ]

    for path, methods in schema.get("paths", {}).items():
        for method, details in methods.items():
            lines.append(f"### {method.upper()} {path}")
            lines.append("")
            lines.append(
                details.get("summary") or details.get("operationId", "No summary available")
            )
            lines.append("")
            if details.get("description"):
                lines.append(details["description"])
                lines.append("")
            responses = details.get("responses", {})
            if responses:
                lines.append("Responses:")
                for status_code, response in responses.items():
                    lines.append(
                        f"- {status_code}: {response.get('description', 'No description')}"
                    )
                lines.append("")

    return "\n".join(lines).strip() + "\n"


def main() -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(build_markdown(), encoding="utf-8")
    print(f"Generated GeminiAI documentation at {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
