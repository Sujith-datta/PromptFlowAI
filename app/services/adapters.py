import json


def approved(folder):
    result = {}
    for path in (folder / "adapters").glob("*/validation.json"):
        version = path.parent.name
        binary = path.parent / "adapter.gguf"
        if (
            not version.isdigit()
            or not binary.is_file()
            or binary.resolve().parent.parent != folder.resolve() / "adapters"
        ):
            continue
        try:
            if json.loads(path.read_bytes()).get("accepted") is True:
                result[version] = binary
        except (ValueError, AttributeError):
            continue
    return result
