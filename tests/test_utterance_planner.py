import unittest

from src.experimental.utterance_planner import (
    Sentence,
    group_utterances,
    plan_rendered_timeline,
)


class UtterancePlannerTests(unittest.TestCase):
    def test_joins_nearby_sentences_for_same_speaker(self):
        items = [
            Sentence(1, "A", 0.0, 1.0, "Prva rečenica."),
            Sentence(2, "A", 1.2, 2.0, "Druga rečenica."),
            Sentence(3, "B", 2.1, 3.0, "Drugi govornik."),
        ]
        result = group_utterances(items)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0].sentence_indices, (1, 2))
        self.assertEqual(result[1].speaker, "B")

    def test_does_not_join_across_large_gap(self):
        items = [
            Sentence(1, "A", 0.0, 1.0, "Prva."),
            Sentence(2, "A", 1.5, 2.0, "Druga."),
        ]
        self.assertEqual(len(group_utterances(items)), 2)

    def test_timeline_flags_overlap_without_speeding_audio(self):
        items = [
            # Explicitly constructed as if already grouped.
            group_utterances([Sentence(1, "A", 0.0, 1.0, "Prva.")])[0],
            group_utterances([Sentence(2, "B", 1.5, 2.0, "Druga.")])[0],
        ]
        result = plan_rendered_timeline(
            items,
            {"utt_0001": 2.0, "utt_0001": 2.0},
            video_duration_s=5.0,
        )
        self.assertEqual(result[0].status, "REVIEW")
        self.assertAlmostEqual(result[0].overlap_s, 0.5)
        self.assertEqual(result[0].end, 2.0)


if __name__ == "__main__":
    unittest.main()
