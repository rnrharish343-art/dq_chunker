from io import BytesIO
import unittest
from unittest.mock import Mock, patch

from google.genai.errors import APIError
from fastapi.testclient import TestClient
from pydantic import ValidationError
from pypdf import PdfWriter

from main import ChunkRequest, app, chunk_text, create_chunks

client = TestClient(app)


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


class PdfChunkEndpointTests(unittest.TestCase):
    def create_pdf(self, page_count=0):
        writer = PdfWriter()
        for _ in range(page_count):
            writer.add_blank_page(width=72, height=72)
        output = BytesIO()
        writer.write(output)
        return output.getvalue()

    def upload_pdf(self, pdf_bytes, params=None):
        return client.post(
            "/chunk/pdf",
            files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
            params=params,
        )

    @patch("main.PdfReader")
    def test_extracts_each_page_and_attaches_page_numbers(self, pdf_reader):
        first_page = Mock()
        first_page.extract_text.return_value = "alpha beta gamma"
        second_page = Mock()
        second_page.extract_text.return_value = "delta epsilon"
        pdf_reader.return_value.pages = [first_page, second_page]
        pdf_reader.return_value.is_encrypted = False

        response = self.upload_pdf(
            b"%PDF-1.4\nmock document",
            params={"chunk_size": 10, "overlap": 4},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "total_chunks": 4,
                "chunk_size": 10,
                "overlap": 4,
                "chunks": [
                    {
                        "chunk_id": 0,
                        "text": "alpha beta",
                        "start_index": 0,
                        "end_index": 10,
                        "page_number": 1,
                    },
                    {
                        "chunk_id": 1,
                        "text": "beta gamma",
                        "start_index": 6,
                        "end_index": 16,
                        "page_number": 1,
                    },
                    {
                        "chunk_id": 2,
                        "text": "delta",
                        "start_index": 0,
                        "end_index": 5,
                        "page_number": 2,
                    },
                    {
                        "chunk_id": 3,
                        "text": "epsilon",
                        "start_index": 6,
                        "end_index": 13,
                        "page_number": 2,
                    },
                ],
            },
        )
        first_page.extract_text.assert_called_once_with()
        second_page.extract_text.assert_called_once_with()

    def test_empty_pdf_returns_no_chunks(self):
        response = self.upload_pdf(self.create_pdf())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total_chunks"], 0)
        self.assertEqual(response.json()["chunks"], [])

    def test_pdf_with_no_extractable_text_returns_no_chunks(self):
        response = self.upload_pdf(self.create_pdf(page_count=1))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total_chunks"], 0)
        self.assertEqual(response.json()["chunks"], [])

    def test_non_pdf_upload_is_rejected(self):
        response = self.upload_pdf(b"plain text, not a PDF")

        self.assertEqual(response.status_code, 415)

    def test_unreadable_pdf_is_rejected(self):
        response = self.upload_pdf(b"%PDF-1.4\nnot a valid PDF structure")

        self.assertEqual(response.status_code, 400)

    def test_invalid_chunk_parameters_are_rejected(self):
        response = self.upload_pdf(
            b"%PDF-1.4\nmock document",
            params={"chunk_size": 10, "overlap": 10},
        )

        self.assertEqual(response.status_code, 422)


class FrontendServingTests(unittest.TestCase):
    def test_homepage_serves_frontend_html_and_root_relative_assets(self):
        response = client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers["content-type"])
        self.assertIn("DQ Chunker", response.text)
        self.assertIn('href="/styles.css"', response.text)
        self.assertIn('src="/app.js"', response.text)
        self.assertIn('src="/hero-scene.js"', response.text)

    def test_frontend_assets_are_served(self):
        assets = [
            ("/styles.css", "text/css"),
            ("/app.js", "javascript"),
            ("/hero-scene.js", "javascript"),
        ]

        for path, expected_content_type in assets:
            with self.subTest(path=path):
                response = client.get(path)

                self.assertEqual(response.status_code, 200)
                self.assertIn(expected_content_type, response.headers["content-type"])
                self.assertTrue(response.content)

    def test_health_endpoint_remains_available(self):
        response = client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "healthy"})

    def test_text_chunk_endpoint_remains_available(self):
        response = client.post(
            "/chunk",
            json={"text": "one two three", "chunk_size": 7, "overlap": 0},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total_chunks"], 2)


class SummarizeEndpointTests(unittest.TestCase):
    @patch("main.gemini_client")
    def test_summarize_uses_gemini_and_defaults_to_medium(self, gemini_client):
        gemini_client.models.generate_content.return_value.text = "  A clear summary.  "

        response = client.post("/summarize", json={"text": "Source text."})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"summary": "A clear summary."})
        call = gemini_client.models.generate_content.call_args
        self.assertEqual(call.kwargs["model"], "gemini-3.5-flash-lite")
        self.assertIn("one balanced paragraph", call.kwargs["contents"])

    @patch("main.gemini_client")
    def test_summary_lengths_select_matching_instructions(self, gemini_client):
        gemini_client.models.generate_content.return_value.text = "Summary."
        length_instructions = {
            "short": "1-2 sentences",
            "medium": "one balanced paragraph",
            "detailed": "detailed summary",
        }

        for summary_length, expected_instruction in length_instructions.items():
            with self.subTest(summary_length=summary_length):
                response = client.post(
                    "/summarize",
                    json={"text": "Source text.", "summary_length": summary_length},
                )

                self.assertEqual(response.status_code, 200)
                prompt = gemini_client.models.generate_content.call_args.kwargs["contents"]
                self.assertIn(expected_instruction, prompt)

    def test_missing_api_key_returns_service_unavailable(self):
        with patch("main.gemini_client", None):
            response = client.post("/summarize", json={"text": "Source text."})

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"detail": "Summarization is not configured"})

    def test_empty_text_and_unknown_summary_length_are_rejected(self):
        invalid_requests = [
            {"text": ""},
            {"text": "   "},
            {"text": "Source text.", "summary_length": "long"},
            {"summary_length": "medium"},
        ]

        for request_data in invalid_requests:
            with self.subTest(request_data=request_data):
                response = client.post("/summarize", json=request_data)
                self.assertEqual(response.status_code, 422)

    @patch("main.gemini_client")
    def test_gemini_api_error_returns_generic_message(self, gemini_client):
        gemini_client.models.generate_content.side_effect = APIError(
            500,
            {"error": "private upstream detail"},
        )

        response = client.post("/summarize", json={"text": "Source text."})

        self.assertEqual(response.status_code, 502)
        self.assertEqual(
            response.json(),
            {"detail": "Gemini summarization failed. Please try again later."},
        )
        self.assertNotIn("private upstream detail", response.text)

    @patch("main.gemini_client")
    def test_empty_gemini_response_is_reported(self, gemini_client):
        gemini_client.models.generate_content.return_value.text = None

        response = client.post("/summarize", json={"text": "Source text."})

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json(), {"detail": "Gemini returned an empty summary"})


if __name__ == "__main__":
    unittest.main()
