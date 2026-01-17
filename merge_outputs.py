import json

# Paths
ORIGINAL_JSON = "test.json"
TEXT_LABELS_JSON = "test_text_labeled.json"
AUDIO_LABELS_JSON = "test_audio_labeled.json"
OUTPUT_JSON = "test_merged_labeled.json"

# Load files
with open(ORIGINAL_JSON, "r") as f:
    original = json.load(f)

with open(TEXT_LABELS_JSON, "r") as f:
    text_labeled = json.load(f)

with open(AUDIO_LABELS_JSON, "r") as f:
    audio_labeled = json.load(f)

# Build lookup tables: id -> label
text_label_map = {
    seg["id"]: seg["label"]
    for seg in text_labeled
}

audio_label_map = {
    seg["id"]: seg["label"]
    for seg in audio_labeled
}

# Merge labels into original JSON
merged = []

for seg in original:
    seg_id = seg["id"]

    merged_seg = {
        **seg,
        "label_text": text_label_map.get(seg_id),
        "label_audio": audio_label_map.get(seg_id),
    }

    merged.append(merged_seg)

# Save merged result
with open(OUTPUT_JSON, "w") as f:
    json.dump(merged, f, indent=4)

OUTPUT_JSON
