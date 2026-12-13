# Icon theme development guidance

Read [README.md](README.md) and [the composition pipeline](icon/PIPELINE.md).
This is the canonical artwork repository; applications consume its pinned pack
through libinfiniui rather than duplicating artwork or runtime type detection.

Keep reviewed SVGs and the alias/override CSVs authoritative. New review batches
contain twelve images in drafts; missing sources log and continue. Match the
existing color/gradient/object-outline style. Preserve tight source bounds and
only the documented face-centering/aspect spacing. Composition supplies the
independent white outline and alpha values; do not bake them into base drawings.
Keep badges separate from category/place source art.

Use the shared catalog/compositor rather than separate legacy generation paths.
Keep production packaging deterministic and draft-free, and run the Python
checks described by the pipeline guide. Do not claim a source/packaging check
proves on-device icon appearance. The central ecosystem map is generated from
its owning manifest. Preserve attribution and do not infer a license for artwork
from its presence in this repository.
