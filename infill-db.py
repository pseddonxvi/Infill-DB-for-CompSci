import os
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from tinydb import TinyDB, Query

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

infillDB = TinyDB(os.path.join(BASE_DIR, "infill.json"))
Infill = Query()
INFILL_TYPES = ["Grid", "Gyroid", "Adaptive Cubic"]

if len(infillDB) == 0:
    infillDB.insert_multiple([
        {
            "type": "Grid",
            "Qualities": {
                "Isotropic": "No",
                "Intersecting Toolpaths": "Yes",
                "Speed": "Fast",
                "Peter's Score": "Abhorrent"
            }
        },
        {
            "type": "Gyroid",
            "Qualities": {
                "Isotropic": "Yes",
                "Intersecting Toolpaths": "No",
                "Speed": "Medium",
                "Peter's Score": "Excellent"
            }
        },
        {
            "type": "Adaptive Cubic",
            "Qualities": {
                "Isotropic": "Yes",
                "Intersecting Toolpaths": "Sorta kinda",
                "Speed": "Fast",
                "Peter's Score": "Excellent"
            }
        }
    ])


def update_infill(tool_name, new_score):
    infill = infillDB.get(Infill.type == tool_name)
    if not infill:
        return "infill not here"

    infill.setdefault("Qualities", {})["Peter's Score"] = new_score
    infillDB.update(infill, doc_ids=[infill.doc_id])
    return f"Updated {infill['type']} ({tool_name} -> {new_score})"


def add_infill(infill_type, qualities, score):
    if not isinstance(infill_type, str) or not infill_type.strip():
        return "Please enter an infill type"
    if not isinstance(qualities, str) or not isinstance(score, str):
        return "Please enter qualities and a score"

    infill_type = infill_type.strip()
    if infillDB.contains(Infill.type == infill_type):
        return "Infill already exists"

    quality_data = {}
    for quality in qualities.split(","):
        if ":" not in quality:
            return "Enter qualities as name: value pairs, separated by commas"
        name, value = quality.split(":", 1)
        name = name.strip()
        value = value.strip()
        if not name or not value:
            return "Enter qualities as name: value pairs, separated by commas"
        quality_data[name] = value
    if not score.strip():
        return "Please enter a score"
    quality_data["Peter's Score"] = score.strip()

    infillDB.insert({"type": infill_type, "Qualities": quality_data})
    if infill_type not in INFILL_TYPES:
        INFILL_TYPES.append(infill_type)
    return f"Added {infill_type}"


def delete_infill(infill_type):
    removed = infillDB.remove(Infill.type == infill_type)
    if not removed:
        return "infill not here"
    if infill_type in INFILL_TYPES:
        INFILL_TYPES.remove(infill_type)
    return f"Removed {infill_type}"


class RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            html_path = os.path.join(BASE_DIR, "infill_db.html")
            with open(html_path, "rb") as f:
                webpage = f.read()
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(webpage)

    def do_POST(self):
        content_length = int(self.headers["Content-Length"])
        raw_text = self.rfile.read(content_length).decode("utf8")
        data = json.loads(raw_text)

        action = data.get("action", "")
        value = data.get("value", {})

        rData = {}

        if action == "getInfills":
            rData["item"] = "refreshTable"
            rData["status"] = "Loaded infill database."
            rData["infill"] = infillDB.all()
            rData["tools"] = INFILL_TYPES

        elif action == "addInfillType":
            msg = add_infill(
                value.get("type"),
                value.get("qualities"),
                value.get("score")
            )
            rData["item"] = "refreshTable"
            rData["status"] = msg
            rData["infill"] = infillDB.all()
            rData["tools"] = INFILL_TYPES

        elif action == "deleteInfill":
            infill_type = value.get("type")
            msg = delete_infill(infill_type)
            rData["item"] = "refreshTable"
            rData["status"] = msg
            rData["infill"] = infillDB.all()
            rData["tools"] = INFILL_TYPES
        else:
            self.send_error(400, "Unknown action")
            return

        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(rData).encode("utf8"))


if __name__ == "__main__":
    port = 8000
    server = HTTPServer(("localhost", port), RequestHandler)
    print(f"Listening on http://localhost:{port}")
    server.serve_forever()
