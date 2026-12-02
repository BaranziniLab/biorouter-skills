# OMERO and other image servers

<!-- Adapted for Biorouter from K-Dense-AI/scientific-agent-skills (skills/omero-integration, commit c21d13b3cc28), MIT, Copyright (c) 2025 K-Dense Inc. Changes: condensed from SKILL.md and the connection, data-access, metadata and advanced references into one guide for image analysis; wording rewritten; version pins and examples reduced to the parts a segmentation workflow needs; the bundled configuration check is merged into scripts/omero_check_config.py. See ../LICENSE-UPSTREAM. -->

Use this route when the images to analyse are held on an OMERO server (OME's image management
platform). OMERO data often include unpublished images, identifiers, annotations, original files
and derived measurements, so the rules below keep the scope small and the writes deliberate.
Other image servers (for example a lab's own web storage) follow the same rules: name the host,
bound every read, keep credentials out of commands and output.

## Operating contract

1. Validate locally first. Do not connect until the person has chosen the host, the group, the
   object type, the IDs and a result limit. `scripts/omero_check_config.py` checks the named
   settings and contacts nothing.
2. Read credentials only from the named variables `OMERO_HOST`, `OMERO_PORT` (default 4064),
   `OMERO_USER`, `OMERO_PASSWORD`, `OMERO_SESSION_KEY` and `OMERO_SECURE` (default true). Never
   search parent folders or load `.env` files.
3. Never put a password or session key in a command argument, source file, output file, log,
   traceback or chat. A session key is a bearer credential.
4. Keep secure transport on. Encryption of the login alone does not protect the data and session
   that follow, and secure mode does not by itself prove the server's certificate matches its
   host name.
5. Bound every list, page, ROI, annotation, table row, pixel plane and local file scan. A request
   for one dataset is not permission to read a whole group or several groups.
6. Treat every write separately: creating annotations or links, saving rendering settings,
   creating images, importing, uploading scripts, writing tables, changing ownership or groups,
   and deleting. Each needs an exact, reviewed target and its own approval.
7. Close the connection and every stateful service (tables, raw stores, thumbnail stores,
   rendering engines) in a `finally` block, even after a partial failure.
8. Never connect to a real server just to test an example.

## Choose the interface

- **BlitzGateway (omero-py):** the main Python client for objects, pixels, annotations, ROIs
  and rendering.
- **OMERO command line:** sessions, import, OME-TIFF or XML export, scripts. Most commands are
  remote; import also needs the matching server-side libraries.
- **OMERO.web JSON API and WebGateway:** the web interfaces OME documents as public. They are
  version-discovered and cover fewer objects than the Python client.
- **Server-side scripts:** code uploaded to and run by the server. Different from the local
  helpers in this skill, and a write.

Versions: the server, omero-py, OMERO.web and the Ice bindings have separate version numbers.
Install the client release that OME lists as tested with the server's version, with the matching
ZeroC Ice 3.6 binding wheel (Ice 3.7 is not supported by OMERO 5.6), in a clean environment.
Look up the current tested pairing in OME's version history before installing. omero-py is
GPL-2.0-or-later: it is a separate install and is not distributed with this skill.

## Connect, read a bounded page, close

Set the variables in the calling environment or a secret manager, then read a small page of
images in the session's current group:

```python
import os
from omero.gateway import BlitzGateway

conn = None
try:
    conn = BlitzGateway(
        os.environ["OMERO_USER"], os.environ["OMERO_PASSWORD"],
        host=os.environ["OMERO_HOST"],
        port=int(os.environ.get("OMERO_PORT", "4064")),
        secure=True,
    )
    if not conn.connect():
        raise RuntimeError("OMERO connection failed")
    for image in conn.getObjects("Image", opts={"limit": 25, "offset": 0, "order_by": "obj.id"}):
        print(image.getId())          # do not print names unless asked
finally:
    if conn is not None:
        conn.close()
```

This reads only the session's current group. An empty answer there does not mean the object is
absent from other groups. Check the group context before widening to another group, and widen
only on explicit request, with a cap and the group IDs in the output.

To reuse an existing session instead of a password, join it with the session key and close with
care: closing a joined session can end it for its original owner.

## Getting pixels into a segmentation workflow

- Fetch the exact images or planes needed, not a whole dataset. For one image, read the pixel
  size, channel names and dimensions first, and pull planes or tiles with the pixels service.
- Pulled planes are raw data. Save them with the image ID and pixel size to a new local folder,
  or convert to OME-TIFF or OME-Zarr ([formats-ome-zarr-bioimageio.md](formats-ome-zarr-bioimageio.md)).
- Prefer the server's export to OME-TIFF for a handful of images, and a planned, bounded
  per-image export for more. Never download original files or pixels in bulk to answer a
  question about metadata.
- Channel handling: OMERO renders with per-channel colours and windows; those are display
  settings, not measurement settings. Measure on raw pixel values.
- Group permissions (private, read-only, read-annotate, read-write) set what a user may do; read
  the permission flags of an object instead of guessing, and never use impersonation or
  cross-group access to get around a permission error.

## Writing results back

Writing a segmentation back as ROIs, a table, a map annotation or a file attachment is a
write. Show the person the exact target IDs and what will be created, create nothing that
overwrites, name annotations with a namespace you control, and keep a local copy of the label
image and parameters. Bound the size of tables and ROI sets, and close table handles after use.
Deleting objects, changing ownership or groups, publishing data through public links, and
uploading server scripts are high-risk and need separate, explicit approval each time.

## Failure checklist

Wrong port (the SSL router is 4064, not the web port), a name that resolves differently inside
a VPN, a client and server pairing that does not match, a missing Ice wheel for the Python
version, a session already closed, and the wrong group context cause most failures. Report the
error type without echoing hosts or credentials, and fix the environment before retrying.

## Check the settings without connecting

```bash
OMERO_HOST=omero.example.org OMERO_SESSION_KEY=placeholder python3 -I scripts/omero_check_config.py --json
```

A user name needs a password (`OMERO_USER` with `OMERO_PASSWORD`); otherwise set `OMERO_SESSION_KEY`.
A user without either is rejected with exit code 2.

It validates the host, port and secure flag, reports which named variables are present, and shows
the authentication mode. It never prints a credential and contacts no server; `--resolve-host`
adds a DNS lookup only.
