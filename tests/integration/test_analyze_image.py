from uuid import UUID


def test_analyze_image_base64_flow(client, sample_image_bytes):
	_bytes, b64 = sample_image_bytes

	payload = {"image_data": b64}

	response = client.post("/analyze-image", json=payload)

	assert response.status_code == 202
	data = response.json()

	# Validate response structure
	UUID(data["job_id"])  # should not raise
	assert data["status"] in {"PENDING", "COMPLETED"}
	assert isinstance(data["from_cache"], bool)
