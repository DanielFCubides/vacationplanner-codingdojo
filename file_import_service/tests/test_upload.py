import pytest

from tests.fakes import JPEG, PNG, pdf, upload


@pytest.mark.parametrize("content, media_type", [
    (pdf(), "application/pdf"),
    (pdf(pages=10), "application/pdf"),
    (PNG, "image/png"),
    (JPEG, "image/jpeg"),
])
def test_a_booking_file_is_accepted_and_read_by_its_content(client, extractor, content, media_type):
    response = upload(client, content, name="booking.txt")

    assert response.status_code == 202
    assert response.json()["id"]
    assert [(file.media_type, file.content) for file in extractor.read] == [(media_type, content)]
