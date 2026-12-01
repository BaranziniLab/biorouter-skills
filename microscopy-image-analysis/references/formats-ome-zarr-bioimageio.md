# Image formats, OME-Zarr and bioimage.io models

Written for Biorouter from the public specifications and documentation of OME-TIFF, OME-NGFF
(OME-Zarr), Bio-Formats and the bioimage.io model format, in original wording. Versions of these
specifications move; check the version a writer produced before assuming a reader supports it.

## Reading microscopy files

- Vendor and proprietary formats (CZI, LIF, ND2, OIB and others) are read through Bio-Formats
  or a Python wrapper such as bioio. Convert once to an open format, keep the original file, and
  record the reader, its version and the series and resolution you picked. Files with several
  series or resolution levels silently give you only one unless you choose.
- Read the physical metadata (pixel size, z step, frame interval, channel names, bit depth)
  from the file and compare it with what the acquisition notes say. Missing or default pixel
  sizes (1 micrometre, or none) are a common cause of wrong areas.
- Treat the axes explicitly: a stack may be (T, C, Z, Y, X) or (Z, C, Y, X). A wrong axis order
  produces plausible but meaningless segmentation.
- 16-bit data from a 12-bit camera uses only the low range; the storage maximum is not the
  detector's saturation point. Know the real ceiling for saturation checks.

## OME-TIFF

A TIFF with OME-XML metadata that describes dimensions, channels, physical sizes and positions.
It is the practical interchange format for single-machine work and for exports from OMERO.
Large multi-file datasets use a companion file. Prefer it over plain TIFF for anything that
needs units and channel names to survive.

## OME-Zarr (OME-NGFF)

A chunked, multiscale, cloud-friendly layout: an image is stored as a pyramid of resolution
levels, each a chunked array, with metadata that names the axes, units and the scale and
translation of each level. Use it when images are too large for memory, are read in parts, are
shared through object storage, or need a viewer such as napari or a web viewer.

- Versions differ: the 0.4 specification sits on Zarr format 2, and 0.5 sits on Zarr format 3.
  A reader must support the version the writer used.
- Choose chunking to match access. Tile chunks in Y and X (for example a few hundred pixels per
  side) suit 2D viewing and tiled segmentation; add Z for 3D processing.
- Keep the physical scale in the metadata at every level, so measurements are in micrometres
  whatever level you read.
- Segment on the highest-resolution level that carries the detail you need; use a lower level
  only for previews. A measurement taken on a downsampled level has its own pixel size and its
  own blur.
- Labels have their own convention: an integer label image stored beside the image, with its
  own multiscale pyramid, so labels and pixels stay registered.
- Typical tools: ome-zarr-py for reading and writing, bioformats2raw and raw2ometiff for
  conversion from proprietary files and back, and napari with an OME-Zarr plugin for viewing.
  Check each tool's documentation for the specification version it writes.
- Write to a new store; never overwrite the only copy of acquired data. Verify a converted
  store by reading back a few regions and comparing them with the source.

## Pretrained models: bioimage.io

bioimage.io is a repository of shareable models, datasets and notebooks. A model is a package
with a resource description file (rdf.yaml) that names its inputs and outputs, axes, expected
normalisation, weights files in one or more frameworks, training data, authors and licence. The
`bioimageio.core` library loads such a description, checks it, and runs a prediction; command-line
and desktop front ends (for example the BioImage.IO tools, ilastik, and deepImageJ in Fiji)
use the same format. Check the library's documentation for current function names.

Using one well:

1. Read the description before running anything: input axes and size, required normalisation,
   the training data, the licence and the authors. A model trained on other cells or another
   stain may not transfer.
2. Run the model's own test inputs and outputs, which a well-formed package includes, to confirm
   your environment reproduces them.
3. Match the preprocessing exactly. Many bad results come from a different normalisation or pixel
   size than the model expects.
4. Treat the output as a prediction to validate on your own annotated crops
   ([segmentation-qc.md](segmentation-qc.md)), not as a result.
5. Record the model identifier, version or DOI, the weights format and the tool version.

Model weights and loaders are code-adjacent. Weights stored in pickle-based formats can execute
code when loaded. Prefer weights in non-executable formats (ONNX, TorchScript, or safetensors-style
tensors) from authors you can identify, load them in an environment without credentials, and do
not run a model's custom pre- or postprocessing code without reading it. Never run a package from
an unknown source on private images.

## Choosing between them

| Task | Use |
|---|---|
| One field on one machine | TIFF or OME-TIFF |
| Many fields or a screen with metadata to keep | OME-TIFF files plus a manifest, or a Zarr plate layout |
| A volume or a mosaic that does not fit in memory | OME-Zarr, chunked |
| Images on a shared server | OMERO ([omero-image-servers.md](omero-image-servers.md)) |
| Reusing someone's segmentation model | bioimage.io package, validated first |
