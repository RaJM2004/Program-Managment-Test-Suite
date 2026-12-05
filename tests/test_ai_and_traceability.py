import io

def test_ai_traceability_and_evidence_intelligence(client, org_admin_token):
    headers = {"Authorization": f"Bearer {org_admin_token}"}

    # 1. Create Program & Project
    prog = client.post("/api/v1/programs", json={
        "code": "PROG-AI-VAL-01",
        "name": "AI Validation & Intelligence Program"
    }, headers=headers).json()

    proj = client.post("/api/v1/projects", json={
        "program_id": prog["id"],
        "code": "PRJ-AI-01",
        "name": "Bioreactor pH Control Validation"
    }, headers=headers).json()

    # 2. Ingest Validation SOP / Requirements Document
    doc_content = b"Standard Operating Procedure for Bioreactor pH sensor calibration. Sensor voltage must read 220V +/- 5%. Acceptance criteria requires solid green indicator light and log confirmation."
    doc_res = client.post(
        "/api/v1/documents/ingest",
        data={
            "project_id": proj["id"],
            "title": "pH Sensor Calibration SOP",
            "document_type": "SOP"
        },
        files={"file": ("SOP-pH-001.txt", io.BytesIO(doc_content), "text/plain")},
        headers=headers
    )
    assert doc_res.status_code == 200
    doc = doc_res.json()
    assert doc["title"] == "pH Sensor Calibration SOP"

    # 3. Test Semantic RAG Retrieval
    rag_res = client.post("/api/v1/ai/retrieval", json={
        "project_id": proj["id"],
        "query": "bioreactor sensor voltage calibration",
        "top_k": 3
    }, headers=headers)
    assert rag_res.status_code == 200
    retrieved_chunks = rag_res.json()
    assert len(retrieved_chunks) > 0
    assert "calibration" in retrieved_chunks[0]["content"].lower()

    # 4. Create Requirement & Link Traceability
    req_res = client.post("/api/v1/requirements", json={
        "project_id": proj["id"],
        "code": "URS-PH-01",
        "title": "pH Sensor Voltage Regulation",
        "description": "System shall maintain 220V +/- 5%",
        "category": "FUNCTIONAL_SPEC",
        "acceptance_criteria": "220V +/- 5% measured across terminal"
    }, headers=headers)
    assert req_res.status_code == 200
    req = req_res.json()

    # Create Risk
    risk_res = client.post("/api/v1/risks", json={
        "project_id": proj["id"],
        "code": "RSK-PH-01",
        "title": "Voltage Fluctuation",
        "failure_mode": "Overvoltage damaging probe",
        "severity": "HIGH",
        "likelihood": "LOW",
        "requirement_ids": [req["id"]]
    }, headers=headers)
    assert risk_res.status_code == 200

    # 5. Create Protocol, Suite, Case, Step and link Traceability
    proto = client.post("/api/v1/protocols", json={
        "project_id": proj["id"],
        "code": "PROTO-AI-01",
        "title": "pH AI Validation Protocol",
        "pre_approval_required": False
    }, headers=headers).json()

    suite = client.post("/api/v1/test-suites", json={
        "protocol_id": proto["id"],
        "name": "Sensor Power Suite"
    }, headers=headers).json()

    tc = client.post("/api/v1/test-cases", json={
        "test_suite_id": suite["id"],
        "code": "TC-PH-PWR",
        "title": "Check pH sensor voltage"
    }, headers=headers).json()

    # Link requirement to test case
    client.post("/api/v1/traceability/links", json={
        "requirement_id": req["id"],
        "test_case_id": tc["id"]
    }, headers=headers)

    # Verify Traceability Matrix
    matrix_res = client.get(f"/api/v1/projects/{proj['id']}/traceability-matrix", headers=headers)
    assert matrix_res.status_code == 200
    matrix = matrix_res.json()
    assert len(matrix) == 1
    assert matrix[0]["is_verified"] == True
    assert "TC-PH-PWR" in matrix[0]["test_cases"]

    step = client.post("/api/v1/test-steps", json={
        "test_case_id": tc["id"],
        "sequence_number": 1,
        "instruction": "Measure input voltage on terminal A",
        "expected_result": "220V +/- 5% measured",
        "acceptance_criteria": "Value between 209V and 231V",
        "is_mandatory": True,
        "requires_evidence": True
    }, headers=headers).json()

    # 6. Start Execution & Upload Evidence
    run = client.post("/api/v1/executions", json={
        "project_id": proj["id"],
        "protocol_id": proto["id"]
    }, headers=headers).json()
    client.post(f"/api/v1/executions/{run['id']}/start", headers=headers)

    evidence_bytes = b"Digital Meter Log: Terminal A Measured Voltage = 220.4 V. Sensor Status: NORMAL PASS"
    upload_res = client.post(
        "/api/v1/evidence/upload",
        data={
            "project_id": proj["id"],
            "execution_id": run["id"],
            "step_id": step["id"],
            "category": "LOG"
        },
        files={"file": ("meter_reading.txt", io.BytesIO(evidence_bytes), "text/plain")},
        headers=headers
    )
    assert upload_res.status_code == 200
    evidence = upload_res.json()

    # 7. Execute Multimodal AI Evidence Analysis Engine
    analysis_res = client.post("/api/v1/ai/evidence-analysis", json={
        "evidence_id": evidence["id"]
    }, headers=headers)
    assert analysis_res.status_code == 200
    analysis = analysis_res.json()
    assert analysis["assessment_category"] == "MATCH"
    assert analysis["confidence_score"] > 0.8
    assert len(analysis["source_references"]) > 0

    # 8. Human Review & Governance
    review_res = client.post(f"/api/v1/ai/evidence-analysis/{analysis['id']}/review", json={
        "decision": "ACCEPTED",
        "reviewer_comments": "Verified AI match analysis against multimeter log and SOP"
    }, headers=headers)
    assert review_res.status_code == 200
    review = review_res.json()
    assert review["decision"] == "ACCEPTED"

    # 9. Verify AI Usage Tracking
    usage_res = client.get("/api/v1/ai/usage", headers=headers)
    assert usage_res.status_code == 200
    assert usage_res.json()["total_operations"] >= 1
