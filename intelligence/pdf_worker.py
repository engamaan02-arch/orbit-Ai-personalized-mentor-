"""One bounded parser process. Reads bytes only, never resolves links."""

import io
import json
import resource
import sys

resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
if sys.platform.startswith("linux"):
    resource.setrlimit(resource.RLIMIT_AS, (384 << 20, 384 << 20))


def pages():
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(sys.stdin.buffer.read()), strict=True)
    if reader.is_encrypted or len(reader.pages) > 50:
        sys.exit(2)
    result = []
    for page in reader.pages:
        text = page.extract_text()
        if not text.strip():
            sys.exit(3)
        result.append(text)
        if sum(map(len, result)) > 100000:
            sys.exit(2)
    return result


print(json.dumps(pages()))
