"""Experimental utterance grouping and timing planner.

This module is deliberately independent of the production notebook. It performs
no audio rendering, video retiming, or speed changes.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence


@dataclass(frozen=True)
class Sentence:
    index: int
    speaker: str
    start: float
    end: float
    text: str


@dataclass(frozen=True)
class Utterance:
    utterance_id: str
    speaker: str
    start: float
    end: float
    text: str
    sentence_indices: tuple[int, ...]


@dataclass(frozen=True)
class TimelineItem:
    utterance_id: str
    speaker: str
    start: float
    end: float
    audio_duration: float
    available_until: float
    overlap_s: float
    status: str


def _finite_number(value: Any, field: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be a finite number") from exc
    if number != number or number in (float("inf"), float("-inf")):
        raise ValueError(f"{field} must be a finite number")
    return number


def load_sentences(document: Mapping[str, Any]) -> list[Sentence]:
    """Read the project's turns[].sentences[] timed-translation structure."""
    turns = document.get("turns")
    if not isinstance(turns, list):
        raise ValueError("document must contain a 'turns' list")

    result: list[Sentence] = []
    for turn in turns:
        if not isinstance(turn, Mapping):
            raise ValueError("each turn must be an object")
        for raw in turn.get("sentences", []):
            if not isinstance(raw, Mapping):
                raise ValueError("each sentence must be an object")
            speaker = str(raw.get("speaker") or turn.get("speaker") or "").strip()
            text = str(raw.get("translated_text_hr") or "").strip()
            if not speaker:
                raise ValueError("sentence is missing speaker")
            if not text:
                raise ValueError("sentence is missing translated_text_hr")
            start = _finite_number(raw.get("start"), "start")
            end = _finite_number(raw.get("end"), "end")
            if start < 0 or end <= start:
                raise ValueError("sentence timing must satisfy 0 <= start < end")
            index = int(raw.get("index", len(result) + 1))
            result.append(Sentence(index, speaker, start, end, text))

    result.sort(key=lambda item: (item.start, item.end, item.speaker))
    for previous, current in zip(result, result[1:]):
        if current.start < previous.start:
            raise ValueError("sentences are not chronologically ordered")
    return result


def group_utterances(
    sentences: Sequence[Sentence],
    *,
    max_join_gap_s: float = 0.35,
    max_chars: int = 180,
    max_source_duration_s: float = 12.0,
) -> list[Utterance]:
    """Conservatively join nearby sentences from the same speaker."""
    if max_join_gap_s < 0 or max_chars < 1 or max_source_duration_s <= 0:
        raise ValueError("grouping limits must be positive (gap may be zero)")

    ordered = sorted(sentences, key=lambda item: (item.start, item.end))
    groups: list[list[Sentence]] = []
    for sentence in ordered:
        if not groups:
            groups.append([sentence])
            continue

        current = groups[-1]
        previous = current[-1]
        combined_chars = sum(len(part.text) for part in current) + len(sentence.text)
        combined_duration = sentence.end - current[0].start
        gap = sentence.start - previous.end
        can_join = (
            sentence.speaker == previous.speaker
            and gap >= 0
            and gap <= max_join_gap_s
            and combined_chars <= max_chars
            and combined_duration <= max_source_duration_s
        )
        if can_join:
            current.append(sentence)
        else:
            groups.append([sentence])

    utterances: list[Utterance] = []
    for number, group in enumerate(groups, start=1):
        utterances.append(
            Utterance(
                utterance_id=f"utt_{number:04d}",
                speaker=group[0].speaker,
                start=group[0].start,
                end=group[-1].end,
                text=" ".join(part.text for part in group),
                sentence_indices=tuple(part.index for part in group),
            )
        )
    return utterances


def plan_rendered_timeline(
    utterances: Sequence[Utterance],
    rendered_durations: Mapping[str, float],
    *,
    video_duration_s: float,
    collision_tolerance_s: float = 0.02,
) -> list[TimelineItem]:
    """Place rendered clips at source starts and report, never hide, collisions.

    No clip is sped up, shifted over another speaker, or used to retime the
    original video. A caller must decide how to resolve items marked REVIEW.
    """
    video_duration = _finite_number(video_duration_s, "video_duration_s")
    if video_duration <= 0:
        raise ValueError("video_duration_s must be positive")
    if collision_tolerance_s < 0:
        raise ValueError("collision_tolerance_s cannot be negative")

    ordered = sorted(utterances, key=lambda item: (item.start, item.end))
    output: list[TimelineItem] = []
    for index, utterance in enumerate(ordered):
        if utterance.utterance_id not in rendered_durations:
            raise ValueError(f"missing rendered duration: {utterance.utterance_id}")
        duration = _finite_number(
            rendered_durations[utterance.utterance_id],
            f"duration for {utterance.utterance_id}",
        )
        if duration <= 0:
            raise ValueError("rendered audio durations must be positive")

        available_until = (
            ordered[index + 1].start if index + 1 < len(ordered) else video_duration
        )
        rendered_end = utterance.start + duration
        overlap = max(0.0, rendered_end - available_until)
        status = (
            "REVIEW"
            if overlap > collision_tolerance_s or rendered_end > video_duration + collision_tolerance_s
            else "OK"
        )
        output.append(
            TimelineItem(
                utterance_id=utterance.utterance_id,
                speaker=utterance.speaker,
                start=utterance.start,
                end=rendered_end,
                audio_duration=duration,
                available_until=available_until,
                overlap_s=round(overlap, 6),
                status=status,
            )
        )
    return output
