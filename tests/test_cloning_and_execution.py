import io

def test_cloning_and_execution_engine(client, org_admin_token):
    headers = {"Authorization": f"Bearer {org_admin_token}"}

    # 1. Setup Source Program & Project
    prog = client.post("/api/v1/programs", json={
        "code": "PROG-TEMPLATE-01",
        "name": "Master Template Program"
    }, headers=headers).json()

    proj = client.post("/api/v1/projects", json={
        "program_id": prog["id"],
        "code": "PRJ-SOURCE-01",
        "name": "Master Source Project"
    }, headers=headers).json()

    # 2. Add Protocol, Suite, Case, Steps
    proto = client.post("/api/v1/protocols", json={
        "project_id": proj["id"],
        "code": "IQ-BIO-001",
        "title": "Installation Qualification Protocol",
        "pre_approval_required": True
    }, headers=headers).json()

    suite = client.post("/api/v1/test-suites", json={
        "protocol_id": proto["id"],
        "name": "Hardware Integrity Suite"
    }, headers=headers).json()

    tc = client.post("/api/v1/test-cases", json={
        "test_suite_id": suite["id"],
        "code": "TC-HW-01",
        "title": "Power Verification"
    }, headers=headers).json()

    step1 = client.post("/api/v1/test-steps", json={
        "test_case_id": tc["id"],
        "sequence_number": 1,
        "instruction": "Verify 220V power supply",
        "expected_result": "220V +/- 5% measured",
        "is_mandatory": True,
        "requires_evidence": True
    }, headers=headers).json()

    step2 = client.post("/api/v1/test-steps", json={
        "test_case_id": tc["id"],
        "sequence_number": 2,
        "instruction": "Check LED status indicator",
        "expected_result": "Solid green LED",
        "is_mandatory": True,
        "step_dependencies": [1]
    }, headers=headers).json()

    # 3. Create Golden Package and clone it
    pkg = client.post("/api/v1/packages", json={
        "source_project_id": proj["id"],
        "code": "PKG-BIO-IQ",
        "name": "Bioreactor IQ Golden Package"
    }, headers=headers).json()
    assert pkg["is_published"] == True

    # Clone package
    clone_res = client.post(f"/api/v1/packages/{pkg['id']}/clone", json={
        "target_program_id": prog["id"],
        "new_project_code": "PRJ-CLONED-01",
        "new_project_name": "Site B Cloned Qualification Project"
    }, headers=headers)
    assert clone_res.status_code == 200
    cloned_proj = clone_res.json()
    assert cloned_proj["id"] != proj["id"]

    # 4. Verify Cloned Protocols and Steps exist with NEW IDs
    cloned_protos = client.get("/api/v1/protocols", headers=headers).json()
    cloned_proto = [p for p in cloned_protos if p["project_id"] == cloned_proj["id"]][0]
    assert cloned_proto["id"] != proto["id"]

    cloned_steps = client.get(f"/api/v1/protocols/{cloned_proto['id']}/steps", headers=headers).json()
    assert len(cloned_steps) == 2
    assert cloned_steps[0]["id"] != step1["id"]

    # 5. Approve cloned protocol to satisfy pre_approval_required
    appr_wf = client.post("/api/v1/approvals", json={
        "project_id": cloned_proj["id"],
        "entity_type": "PROTOCOL",
        "entity_id": cloned_proto["id"]
    }, headers=headers).json()

    # Create QA approver for separation of duties
    qa_user = client.post("/api/v1/auth/users", json={
        "email": "qa.approver@valpharma.com",
        "password": "QAPassword123!",
        "full_name": "QA Lead Jane",
        "role_names": ["QA Approver"]
    }, headers=headers).json()

    qa_token = client.post("/api/v1/auth/login", json={
        "email": "qa.approver@valpharma.com",
        "password": "QAPassword123!"
    }).json()["access_token"]
    qa_headers = {"Authorization": f"Bearer {qa_token}"}

    client.post(f"/api/v1/approvals/{appr_wf['id']}/decision", json={
        "decision": "APPROVED",
        "decision_reason": "Protocol verified and compliant"
    }, headers=qa_headers)

    # 6. Start Test Execution Run
    run = client.post("/api/v1/executions", json={
        "project_id": cloned_proj["id"],
        "protocol_id": cloned_proto["id"]
    }, headers=headers).json()

    client.post(f"/api/v1/executions/{run['id']}/start", headers=headers)

    # 7. Test Mandatory Evidence Enforcement on Step 1
    c_step1_id = cloned_steps[0]["id"]
    fail_submit = client.post(f"/api/v1/executions/{run['id']}/steps/{c_step1_id}/submit", json={
        "verdict": "PASS",
        "actual_result": "220V verified"
    }, headers=headers)
    assert fail_submit.status_code == 400
    assert "Mandatory evidence violation" in fail_submit.json()["detail"]

    # Upload evidence
    fake_img = io.BytesIO(b"Simulated screenshot image data")
    upload_res = client.post("/api/v1/evidence/upload", data={
        "project_id": cloned_proj["id"],
        "execution_id": run["id"],
        "step_id": c_step1_id,
        "category": "SCREENSHOT"
    }, files={"file": ("voltage_test.png", fake_img, "image/png")}, headers=headers)
    assert upload_res.status_code == 200
    evidence_id = upload_res.json()["id"]

    # Verify evidence integrity
    integrity = client.post(f"/api/v1/evidence/{evidence_id}/verify-integrity", headers=headers).json()
    assert integrity["is_intact"] == True

    # Now submit Step 1 PASS
    pass_submit = client.post(f"/api/v1/executions/{run['id']}/steps/{c_step1_id}/submit", json={
        "verdict": "PASS",
        "actual_result": "220V verified"
    }, headers=headers)
    assert pass_submit.status_code == 200

    # 8. Submit Step 2 FAIL and create Deviation
    c_step2_id = cloned_steps[1]["id"]
    step2_res = client.post(f"/api/v1/executions/{run['id']}/steps/{c_step2_id}/submit", json={
        "verdict": "FAIL",
        "actual_result": "Blinking red LED instead of solid green"
    }, headers=headers)
    assert step2_res.status_code == 200

    # Create Deviation
    dev = client.post("/api/v1/deviations", json={
        "project_id": cloned_proj["id"],
        "execution_id": run["id"],
        "step_id": c_step2_id,
        "title": "Power LED Error",
        "description": "Blinking red LED observed during qualification",
        "severity": "MAJOR"
    }, headers=headers).json()
    assert dev["status"] == "OPEN"

    # Add Investigation and Corrective Action
    client.post(f"/api/v1/deviations/{dev['id']}/investigations", json={
        "root_cause": "Faulty fuse on secondary board",
        "impact_assessment": "Low impact to safety circuit"
    }, headers=headers)

    client.post(f"/api/v1/deviations/{dev['id']}/corrective-actions", json={
        "action_description": "Replaced fuse F1",
        "assigned_to": qa_user["id"]
    }, headers=headers)

    # Initiate Retest
    retest = client.post(f"/api/v1/deviations/{dev['id']}/retests", json={
        "step_id": c_step2_id,
        "verdict": "PASS",
        "actual_result": "LED solid green verified after fuse replacement"
    }, headers=headers)
    assert retest.status_code == 200

    # Close Deviation
    closed_dev = client.post(f"/api/v1/deviations/{dev['id']}/close", json={
        "closure_reason": "Retest confirmed normal operation"
    }, headers=headers).json()
    assert closed_dev["status"] == "CLOSED"

    # 9. Verify Dashboards
    dashboard = client.get(f"/api/v1/projects/{cloned_proj['id']}/dashboard", headers=headers).json()
    assert dashboard["passed_steps"] == 1
    assert dashboard["failed_steps"] == 1

    # 10. Generate PDF & Evidence ZIP Exports
    pdf_export = client.post("/api/v1/exports", json={
        "project_id": cloned_proj["id"],
        "export_type": "PDF"
    }, headers=headers).json()
    assert pdf_export["status"] == "COMPLETED"

    zip_export = client.post("/api/v1/exports", json={
        "project_id": cloned_proj["id"],
        "export_type": "ZIP"
    }, headers=headers).json()
    assert zip_export["status"] == "COMPLETED"
