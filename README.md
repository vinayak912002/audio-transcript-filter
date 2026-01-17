# Backchannel Filtering in Diarized Transcripts

## 1. What problem this project solves

This project addresses a common issue in speaker-diarized audio-to-text transcription:

When two people are speaking, one speaker often produces short acknowledgements or interruptions like:
- "yeah"
- "mm-hm"
- "okay"
- "and"
- "right"
- silence fragments, etc.

These utterances:
- Are not real conversational turns
- Do not carry semantic content
- Do not claim the conversational floor
- Are often artifacts of diarization + ASR segmentation

However, they appear as independent segments in diarization output and pollute downstream tasks like:
- transcript readability
- summarization
- topic segmentation
- turn-based analysis

**This project identifies and labels such segments as `BACKCHANNEL` vs `TURN`.**

---

## 2. What is a backchannel (important concept)

A **backchannel** is a conversational signal produced by a listener to show:
- attention
- understanding
- agreement
- encouragement

### Key properties of backchannels:
- Short duration
- Low lexical content
- Often overlap with another speaker
- Do **NOT** cause the other speaker to stop talking
- Do **NOT** introduce new information

### Examples:
- "yeah"
- "uh-huh"
- "mm"
- "right"
- incomplete fragments like "and", "and then"
- diarization/ASR artifacts (empty or partial text)

### Counter-examples (NOT backchannel):
- "Yes." (after a pause, answering a question)
- "No, I don't think so."
- Any utterance that takes the conversational floor

> **This distinction cannot be solved by keywords alone.**

---

## 3. High-level system design

The project uses two independent labeling pipelines:
1. **Text-based backchannel filter**
2. **Audio-based backchannel filter**

These pipelines:
- Run in parallel
- Are completely independent
- Do **NOT** share features
- Output labels keyed by segment `id`

A final **merge/resolution** step combines their outputs.

> This design is intentional and production-safe.

---

## 4. Input data format

All logic assumes a diarization + ASR JSON format like:

```json
{
  "id": 3,
  "start": 19.58,
  "end": 19.94,
  "speaker": "SPEAKER_00",
  "transcript": "and",
  "sentiment": null,
  "ser": null
}
```

### Important:
- There is **no `duration` field**
- Duration is always derived as: `duration = end - start`
- `id` is the primary join key across pipelines

---

## 5. Text-based backchannel filter

### 5.1 What it uses
- Transcript text
- Segment timing
- Speaker overlap / embedding
- Turn continuation behavior

### 5.2 What it explicitly does NOT use
- LLMs
- Semantic understanding
- Intent detection
- Keyword lists

### 5.3 Text-based scoring logic (summary)

Each segment gets a score, built from simple, explainable heuristics:

#### Timing-based
- Short duration → higher backchannel score
- Fully embedded inside another speaker's turn → higher score
- Overlap with another speaker → higher score
- Other speaker continues speaking → higher score
- Long silence after → reduces score (protects real turns)

#### Text-structure–based (not semantic)
- Empty transcript → higher score
- Very low token count → higher score
- No verb-like structure → higher score

**The final rule is:**
```
if score >= threshold → BACKCHANNEL
else → TURN
```

### 5.4 Why this works
- Backchannels are structurally small
- Fragmented ASR output is easy to detect
- Real turns usually have pauses and structure

### 5.5 Limitations
- Depends on ASR quality
- Cannot detect prosodic cues
- May misclassify short but meaningful answers if timing is ambiguous

---

## 6. Audio-based backchannel filter

### 6.1 What it uses
- Raw audio waveform
- Segment timestamps
- Speaker identity

### 6.2 Audio features extracted
- **Duration** (derived from timestamps)
- **Energy (RMS)** – how loud the segment is
- **Pitch variance** – how flat or expressive the intonation is

Features are normalized **per speaker**, not globally.

### 6.3 Audio-based scoring logic (summary)

Each segment is scored based on:

#### Temporal
- Very short duration → strong backchannel signal

#### Prosodic
- Lower energy than speaker baseline → backchannel signal
- Flat pitch (low variance) → backchannel signal

#### Turn-taking
- If another speaker continues speaking through the segment → higher score

**Final rule:**
```
if audio_score >= threshold → BACKCHANNEL
else → TURN
```

### 6.4 Why audio sometimes labels empty transcript as TURN

**Important behavior:**

Audio does **not** know the transcript is empty.

An empty transcript may still contain:
- speech
- breathy voice
- overlapping speech
- ASR failure

From audio alone, such segments can sound like real turns.

> This is expected and correct behavior.

### 6.5 Limitations
- Cannot detect linguistic fragments
- Sensitive to background noise
- Requires access to raw audio
- Slightly heavier compute than text-based filter

---

## 7. Why text and audio disagree (and why this is good)

Disagreement between `label_text` and `label_audio` is **not a bug**.

Each pipeline captures different failure modes:

| Pipeline | Strong at | Weak at |
|----------|-----------|---------|
| **Text** | Fragment detection, ASR artifacts | Prosody |
| **Audio** | Prosody, acknowledgements | Linguistic structure |

> This is why labels are merged **late**, not early.

---

## 8. Label merging strategy

Both pipelines write labels back to the original JSON by `id`:

```json
"label_text": "BACKCHANNEL",
"label_audio": "TURN"
```

A **resolver** step produces the final label.

### Recommended resolver (high recall)
```
If either text OR audio says BACKCHANNEL → BACKCHANNEL
Else → TURN
```

### Alternative resolver (high precision)
```
If both text AND audio say BACKCHANNEL → BACKCHANNEL
Else → TURN
```

Choice depends on downstream tolerance for false positives.

---

## 9. Why id-based merging is critical

### Never merge by:
- list index
- time ordering
- speaker label

### Always merge by:
- `segment["id"]`

This allows:
- parallel processing
- fault isolation
- partial pipeline failures
- reproducibility

---

## 10. What this project intentionally avoids

- Keyword filtering
- Language-specific rules
- LLM-based classification
- Semantic understanding
- Black-box models

**Everything is:**
- deterministic
- explainable
- debuggable
- production-safe

---

## 11. Key takeaways (for future you)

- Backchannels are **interaction signals**, not content
- Timing and turn-taking matter more than words
- Audio and text should be treated independently
- Disagreement between pipelines is valuable signal
- Late fusion is the correct architecture

---

## 12. Possible future extensions

- Confidence-weighted fusion
- Statistical threshold tuning
- Visualization of disputed segments
- Streaming / real-time processing
- Learning thresholds from labeled data

---

## If you read only one sentence later, remember this:

> **Backchannel detection is about conversational dynamics, not vocabulary.**

That principle drives every design choice in this project.