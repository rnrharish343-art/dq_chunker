import unittest

from pydantic import ValidationError

from main import ChunkRequest, chunk_text, create_chunks


class ChunkTextTests(unittest.TestCase):
    def test_overlapping_chunks_include_original_indexes(self):
        chunks = chunk_text("alpha beta gamma delta", chunk_size=10, overlap=4)

        self.assertEqual(
            chunks,
            [
                {
                    "chunk_id": 0,
                    "text": "alpha beta",
                    "start_index": 0,
                    "end_index": 10,
                },
                {
                    "chunk_id": 1,
                    "text": "beta gamma",
                    "start_index": 6,
                    "end_index": 16,
                },
                {
                    "chunk_id": 2,
                    "text": "delta",
                    "start_index": 17,
                    "end_index": 22,
                },
            ],
        )

    def test_zero_overlap_does_not_repeat_words(self):
        chunks = chunk_text("one two three four", chunk_size=7, overlap=0)

        self.assertEqual(
            chunks,
            [
                {
                    "chunk_id": 0,
                    "text": "one two",
                    "start_index": 0,
                    "end_index": 7,
                },
                {
                    "chunk_id": 1,
                    "text": "three",
                    "start_index": 8,
                    "end_index": 13,
                },
                {
                    "chunk_id": 2,
                    "text": "four",
                    "start_index": 14,
                    "end_index": 18,
                },
            ],
        )

    def test_indexes_and_chunk_text_preserve_original_whitespace(self):
        source_text = "one \n two three"
        chunks = chunk_text(source_text, chunk_size=9, overlap=3)

        self.assertEqual(
            chunks,
            [
                {
                    "chunk_id": 0,
                    "text": "one \n two",
                    "start_index": 0,
                    "end_index": 9,
                },
                {
                    "chunk_id": 1,
                    "text": "two three",
                    "start_index": 6,
                    "end_index": 15,
                },
            ],
        )
        for chunk in chunks:
            self.assertEqual(
                source_text[chunk["start_index"]:chunk["end_index"]],
                chunk["text"],
            )

    def test_empty_input_returns_no_chunks(self):
        self.assertEqual(chunk_text("", chunk_size=10, overlap=2), [])

    def test_long_word_is_kept_whole_without_looping(self):
        chunks = chunk_text("extraordinary word", chunk_size=5, overlap=2)

        self.assertEqual(
            chunks,
            [
                {
                    "chunk_id": 0,
                    "text": "extraordinary",
                    "start_index": 0,
                    "end_index": 13,
                },
                {
                    "chunk_id": 1,
                    "text": "word",
                    "start_index": 14,
                    "end_index": 18,
                },
            ],
        )

    def test_invalid_request_parameters_are_rejected(self):
        invalid_requests = [
            {"text": "words", "chunk_size": 0, "overlap": 0},
            {"text": "words", "chunk_size": 10, "overlap": -1},
            {"text": "words", "chunk_size": 10, "overlap": 10},
        ]

        for request_data in invalid_requests:
            with self.subTest(request_data=request_data):
                with self.assertRaises(ValidationError):
                    ChunkRequest(**request_data)

    def test_endpoint_includes_overlap_in_response(self):
        response = create_chunks(
            ChunkRequest(text="one two three", chunk_size=7, overlap=0)
        )

        self.assertEqual(
            response,
            {
                "total_chunks": 2,
                "chunk_size": 7,
                "overlap": 0,
                "chunks": [
                    {
                        "chunk_id": 0,
                        "text": "one two",
                        "start_index": 0,
                        "end_index": 7,
                    },
                    {
                        "chunk_id": 1,
                        "text": "three",
                        "start_index": 8,
                        "end_index": 13,
                    },
                ],
            },
        )


if __name__ == "__main__":
    unittest.main()
