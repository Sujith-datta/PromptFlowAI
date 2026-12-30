import sys
from pathlib import Path
from threading import Event
from app.services.models import Models
from app.ai.embeddings import Embedder

embed = Embedder(Models(Path(sys.argv[1])))
stop = Event()
query = embed.encode(
    "Build a Python application for a dental receptionist.", stop, True
)
for text in [
    "Python dental appointment booking application for clinics",
    "Create a cinematic photograph of a mountain",
    "दंत चिकित्सालय के लिए अपॉइंटमेंट बुकिंग सॉफ्टवेयर",
    "దంత వైద్యశాల కోసం అపాయింట్‌మెంట్ బుకింగ్ సాఫ్ట్‌వేర్",
]:
    print(text.encode("ascii", "replace")[:22], float(query @ embed.encode(text, stop)))
