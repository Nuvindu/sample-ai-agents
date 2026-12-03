"""Upload the HHM Consulting documents to Google Drive through the Drive API.

    export GOOGLE_DRIVE_CLIENT_ID=<oauth client id> GOOGLE_DRIVE_CLIENT_SECRET=<oauth client secret>
    export GOOGLE_DRIVE_REFRESH_TOKEN=<refresh token with the drive scope>
    python3 google-drive/load_drive.py            # upload into "HHM Consulting/Client Documents" and "/Policies"
    python3 google-drive/load_drive.py --delete   # delete the "HHM Consulting" folder and everything in it

It creates a folder named "HHM Consulting" in My Drive when there is none, with the folders here under it
(Client Documents, Meeting Notes with one folder per client, Policies), and uploads each PDF into its
folder. A file is named as names.json says, such as a meeting's notes after the meeting, or else by its
file name. A file that is already there by name gets its content replaced, so running it again adds no
copies. It prints the "HHM Consulting"
folder id, which the google.drive integration takes as `folderId`: the integration syncs the folder's
whole subtree. The refresh token needs the `drive` scope; the integration itself only reads.
Standard library only.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
API = "https://www.googleapis.com/drive/v3"
UPLOAD = "https://www.googleapis.com/upload/drive/v3"
ROOT = "HHM Consulting"
FOLDER = "application/vnd.google-apps.folder"


def env(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f"Set {name}.")
    return value


def call(method, url, token=None, body=None, form=None, data=None, content_type=None):
    headers = {"Authorization": "Bearer " + token} if token else {}
    if body is not None:
        data, content_type = json.dumps(body).encode(), "application/json"
    elif form is not None:
        data = urllib.parse.urlencode(form).encode()
    if content_type:
        headers["Content-Type"] = content_type
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers=headers)) as r:
            raw = r.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {url.split('?')[0]} failed ({e.code}): {e.read().decode()}")


def access_token():
    return call("POST", "https://oauth2.googleapis.com/token", form={
        "client_id": env("GOOGLE_DRIVE_CLIENT_ID"), "client_secret": env("GOOGLE_DRIVE_CLIENT_SECRET"),
        "refresh_token": env("GOOGLE_DRIVE_REFRESH_TOKEN"), "grant_type": "refresh_token"})["access_token"]


def find(token, name, parent=None, mime=None):
    terms = [f"name = '{name.replace(chr(39), chr(92) + chr(39))}'", "trashed = false",
             f"'{parent}' in parents" if parent else "'root' in parents"]
    if mime:
        terms.append(f"mimeType = '{mime}'")
    q = urllib.parse.quote(" and ".join(terms))
    files = call("GET", f"{API}/files?q={q}&fields=files(id,name)", token)["files"]
    return files[0]["id"] if files else None


def folder(token, name, parent=None):
    existing = find(token, name, parent, FOLDER)
    if existing:
        return existing
    body = {"name": name, "mimeType": FOLDER, **({"parents": [parent]} if parent else {})}
    return call("POST", f"{API}/files?fields=id", token, body)["id"]


def upload(token, path, parent, name):
    with open(path, "rb") as fh:
        content = fh.read()
    existing = find(token, name, parent)
    if existing:
        call("PATCH", f"{UPLOAD}/files/{existing}?uploadType=media", token, data=content, content_type="application/pdf")
        return "replaced"
    boundary = uuid.uuid4().hex
    meta = json.dumps({"name": name, "parents": [parent], "mimeType": "application/pdf"}).encode()
    data = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode() + meta
            + f"\r\n--{boundary}\r\nContent-Type: application/pdf\r\n\r\n".encode() + content
            + f"\r\n--{boundary}--\r\n".encode())
    call("POST", f"{UPLOAD}/files?uploadType=multipart&fields=id", token, data=data,
         content_type=f"multipart/related; boundary={boundary}")
    return "uploaded"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--delete", action="store_true", help=f'delete the "{ROOT}" folder and everything in it')
    args = parser.parse_args()

    token = access_token()
    if args.delete:
        root = find(token, ROOT, mime=FOLDER)
        if root:
            call("DELETE", f"{API}/files/{root}", token)
            print(f'Deleted "{ROOT}".')
        else:
            print(f'There is no "{ROOT}" folder.')
        return

    names_file = os.path.join(HERE, "names.json")
    names = json.load(open(names_file)) if os.path.exists(names_file) else {}
    root, folders = folder(token, ROOT), {}
    for here, subdirs, files in os.walk(HERE):
        subdirs[:] = sorted(d for d in subdirs if not d.startswith("__"))
        rel = os.path.relpath(here, HERE)
        if rel == ".":
            continue
        parent = root
        for depth, part in enumerate(rel.split(os.sep)):
            key = os.sep.join(rel.split(os.sep)[:depth + 1])
            if key not in folders:
                folders[key] = folder(token, part, parent)
            parent = folders[key]
        for file in sorted(f for f in files if f.endswith(".pdf")):
            path = f"{rel}/{file}".replace(os.sep, "/")
            name = names.get(path, file)
            print(f"{upload(token, os.path.join(here, file), parent, name)}: {rel}/{name}")
    print(f'"{ROOT}" folder id: {root}')


if __name__ == "__main__":
    main()
