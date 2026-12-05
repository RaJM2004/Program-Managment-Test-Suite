import io
import pytest

def test_all_api_endpoints_comprehensive(client):
    # -------------------------------------------------------------
    # 1. ROOT & HEALTH ENDPOINTS (2 endpoints)
    # -------------------------------------------------------------
    r = client.get("/")
    assert r.status_code == 200, f"GET / failed: {r.text}"
    assert "service" in r.json()

    r = client.get("/health")
    assert r.status_code == 200, f"GET /health failed: {r.text}"
    assert r.json()["status"] == "healthy"

    # -------------------------------------------------------------
    # 2. AUTHENTICATION & ORGANIZATION ENDPOINTS (5 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/auth/register-organization
    reg_payload = {
        "name": "Global Test Pharma",
        "slug": "global-test-pharma",
        "description": "Validation Testing Org",
        "admin_email": "admin@globalpharma.com",
        "admin_password": "SecurePassword123!",
        "admin_name": "Chief Auditor"
    }
    r = client.post("/api/v1/auth/register-organization", json=reg_payload)
    assert r.status_code == 200, f"register-organization failed: {r.text}"
    org_id = r.json()["id"]

    # POST /api/v1/auth/login
    login_payload = {
        "email": "admin@globalpharma.com",
        "password": "SecurePassword123!"
    }
    r = client.post("/api/v1/auth/login", json=login_payload)
    assert r.status_code == 200, f"login failed: {r.text}"
    token_data = r.json()
    admin_token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {admin_token}"}

    # GET /api/v1/auth/users/me
    r = client.get("/api/v1/auth/users/me", headers=headers)
    assert r.status_code == 200, f"users/me failed: {r.text}"
    assert r.json()["email"] == "admin@globalpharma.com"

    # POST /api/v1/auth/users
    user_payload = {
        "email": "tester.full@globalpharma.com",
        "password": "Password123!",
        "full_name": "Full Suite Tester",
        "role_names": ["Test Executor", "QA Approver"]
    }
    r = client.post("/api/v1/auth/users", json=user_payload, headers=headers)
    assert r.status_code == 200, f"create user failed: {r.text}"
    new_user_id = r.json()["id"]

    # POST /api/v1/auth/sites
    site_payload = {
        "name": "Boston GMP Facility",
        "code": "BOS-01",
        "location": "Boston, MA",
        "description": "Biologics manufacturing site"
    }
    r = client.post("/api/v1/auth/sites", json=site_payload, headers=headers)
    assert r.status_code == 200, f"create site failed: {r.text}"
    site_id = r.json()["id"]

    # -------------------------------------------------------------
    # 3. PROGRAMS (7 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/programs
    prog_payload = {
        "code": "PGM-ALL-TEST",
        "name": "Complete Endpoint Verification Program",
        "description": "Program to test all endpoints",
        "site_ids": [site_id]
    }
    r = client.post("/api/v1/programs", json=prog_payload, headers=headers)
    assert r.status_code == 200, f"create program failed: {r.text}"
    program_id = r.json()["id"]

    # GET /api/v1/programs
    r = client.get("/api/v1/programs", headers=headers)
    assert r.status_code == 200, f"list programs failed: {r.text}"
    assert any(p["id"] == program_id for p in r.json())

    # GET /api/v1/programs/{program_id}
    r = client.get(f"/api/v1/programs/{program_id}", headers=headers)
    assert r.status_code == 200, f"get program failed: {r.text}"
    assert r.json()["code"] == "PGM-ALL-TEST"

    # PATCH /api/v1/programs/{program_id}
    r = client.patch(f"/api/v1/programs/{program_id}", json={"name": "Updated Program Name"}, headers=headers)
    assert r.status_code == 200, f"patch program failed: {r.text}"
    assert r.json()["name"] == "Updated Program Name"

    # -------------------------------------------------------------
    # 4. PROJECTS (9 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/projects
    proj_payload = {
        "program_id": program_id,
        "site_id": site_id,
        "code": "PRJ-ALL-01",
        "name": "Full Verification Project"
    }
    r = client.post("/api/v1/projects", json=proj_payload, headers=headers)
    assert r.status_code == 200, f"create project failed: {r.text}"
    project_id = r.json()["id"]

    # GET /api/v1/programs/{program_id}/projects
    r = client.get(f"/api/v1/programs/{program_id}/projects", headers=headers)
    assert r.status_code == 200, f"get program projects failed: {r.text}"
    assert len(r.json()) >= 1

    # GET /api/v1/programs/{program_id}/dashboard
    r = client.get(f"/api/v1/programs/{program_id}/dashboard", headers=headers)
    assert r.status_code == 200, f"get program dashboard failed: {r.text}"

    # POST /api/v1/programs/{program_id}/archive
    r = client.post(f"/api/v1/programs/{program_id}/archive", headers=headers)
    assert r.status_code == 200, f"archive program failed: {r.text}"
    assert r.json()["status"] == "ARCHIVED"

    # GET /api/v1/projects
    r = client.get("/api/v1/projects", headers=headers)
    assert r.status_code == 200, f"list projects failed: {r.text}"

    # GET /api/v1/projects/{project_id}
    r = client.get(f"/api/v1/projects/{project_id}", headers=headers)
    assert r.status_code == 200, f"get project failed: {r.text}"

    # PATCH /api/v1/projects/{project_id}
    r = client.patch(f"/api/v1/projects/{project_id}", json={"description": "Updated project description"}, headers=headers)
    assert r.status_code == 200, f"patch project failed: {r.text}"

    # POST /api/v1/projects/{project_id}/members
    member_payload = {
        "user_id": new_user_id,
        "role_name": "Test Executor"
    }
    r = client.post(f"/api/v1/projects/{project_id}/members", json=member_payload, headers=headers)
    assert r.status_code == 200, f"add project member failed: {r.text}"

    # GET /api/v1/projects/{project_id}/members
    r = client.get(f"/api/v1/projects/{project_id}/members", headers=headers)
    assert r.status_code == 200, f"list project members failed: {r.text}"
    assert len(r.json()) >= 1

    # DELETE /api/v1/projects/{project_id}/members/{user_id}
    r = client.delete(f"/api/v1/projects/{project_id}/members/{new_user_id}", headers=headers)
    assert r.status_code == 200, f"delete project member failed: {r.text}"

    # GET /api/v1/projects/{project_id}/activities
    r = client.get(f"/api/v1/projects/{project_id}/activities", headers=headers)
    assert r.status_code == 200, f"get project activities failed: {r.text}"

    # GET /api/v1/projects/{project_id}/dashboard
    r = client.get(f"/api/v1/projects/{project_id}/dashboard", headers=headers)
    assert r.status_code == 200, f"get project dashboard failed: {r.text}"

    # -------------------------------------------------------------
    # 5. ASSETS & EQUIPMENT (6 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/assets
    asset_payload = {
        "site_id": site_id,
        "code": "AST-HPLC-01",
        "name": "High Performance Liquid Chromatograph",
        "category": "Analytical Equipment",
        "manufacturer": "Agilent",
        "model_number": "1260 Infinity II",
        "software_version": "ChemStation v4.2"
    }
    r = client.post("/api/v1/assets", json=asset_payload, headers=headers)
    assert r.status_code == 200, f"create asset failed: {r.text}"
    asset_id = r.json()["id"]

    # GET /api/v1/assets
    r = client.get("/api/v1/assets", headers=headers)
    assert r.status_code == 200, f"list assets failed: {r.text}"
    assert any(a["id"] == asset_id for a in r.json())

    # GET /api/v1/assets/{asset_id}
    r = client.get(f"/api/v1/assets/{asset_id}", headers=headers)
    assert r.status_code == 200, f"get asset failed: {r.text}"

    # PATCH /api/v1/assets/{asset_id}
    r = client.patch(f"/api/v1/assets/{asset_id}", json={"installation_location": "Cleanroom Lab 2B"}, headers=headers)
    assert r.status_code == 200, f"patch asset failed: {r.text}"

    # POST /api/v1/assets/{asset_id}/versions
    ver_payload = {
        "version_tag": "v1.1",
        "change_summary": "Firmware upgrade to fix sensor drift",
        "firmware_version": "2.4.1"
    }
    r = client.post(f"/api/v1/assets/{asset_id}/versions", json=ver_payload, headers=headers)
    assert r.status_code == 200, f"create asset version failed: {r.text}"

    # GET /api/v1/assets/{asset_id}/versions
    r = client.get(f"/api/v1/assets/{asset_id}/versions", headers=headers)
    assert r.status_code == 200, f"get asset versions failed: {r.text}"
    assert len(r.json()) >= 1

    # -------------------------------------------------------------
    # 6. PROTOCOLS, SUITES, CASES & STEPS (8 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/protocols
    proto_payload = {
        "project_id": project_id,
        "code": "PROT-OQ-01",
        "title": "HPLC Operational Qualification",
        "description": "Operational verification of pump flow rate",
        "pre_approval_required": False
    }
    r = client.post("/api/v1/protocols", json=proto_payload, headers=headers)
    assert r.status_code == 200, f"create protocol failed: {r.text}"
    protocol_id = r.json()["id"]

    # GET /api/v1/protocols
    r = client.get("/api/v1/protocols", headers=headers)
    assert r.status_code == 200, f"list protocols failed: {r.text}"

    # GET /api/v1/protocols/{protocol_id}
    r = client.get(f"/api/v1/protocols/{protocol_id}", headers=headers)
    assert r.status_code == 200, f"get protocol failed: {r.text}"

    # POST /api/v1/protocols/{protocol_id}/revisions
    r = client.post(f"/api/v1/protocols/{protocol_id}/revisions", json={"change_reason": "Added pressure test"}, headers=headers)
    assert r.status_code == 200, f"create protocol revision failed: {r.text}"

    # POST /api/v1/test-suites
    suite_payload = {
        "protocol_id": protocol_id,
        "name": "Flow Rate Precision Suite",
        "description": "Verifying volumetric precision"
    }
    r = client.post("/api/v1/test-suites", json=suite_payload, headers=headers)
    assert r.status_code == 200, f"create test suite failed: {r.text}"
    suite_id = r.json()["id"]

    # POST /api/v1/test-cases
    case_payload = {
        "test_suite_id": suite_id,
        "code": "TC-FLOW-01",
        "title": "1.0 mL/min Flow Rate Test"
    }
    r = client.post("/api/v1/test-cases", json=case_payload, headers=headers)
    assert r.status_code == 200, f"create test case failed: {r.text}"
    case_id = r.json()["id"]

    # POST /api/v1/test-steps
    step_payload = {
        "test_case_id": case_id,
        "sequence_number": 1,
        "instruction": "Dispense water for 5 minutes and record weight",
        "expected_result": "Weight is 5.00g +/- 0.05g",
        "acceptance_criteria": "4.95g <= weight <= 5.05g",
        "is_mandatory": True,
        "requires_evidence": True
    }
    r = client.post("/api/v1/test-steps", json=step_payload, headers=headers)
    assert r.status_code == 200, f"create test step failed: {r.text}"
    step_id = r.json()["id"]

    # GET /api/v1/protocols/{protocol_id}/steps
    r = client.get(f"/api/v1/protocols/{protocol_id}/steps", headers=headers)
    assert r.status_code == 200, f"get protocol steps failed: {r.text}"
    assert len(r.json()) >= 1

    # -------------------------------------------------------------
    # 7. GOLDEN PACKAGES & CLONING (6 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/packages
    pkg_payload = {
        "source_project_id": project_id,
        "code": "PKG-HPLC-GOLDEN",
        "name": "HPLC Master Qualification Package",
        "description": "Standard reusable package"
    }
    r = client.post("/api/v1/packages", json=pkg_payload, headers=headers)
    assert r.status_code == 200, f"create package failed: {r.text}"
    package_id = r.json()["id"]

    # GET /api/v1/packages
    r = client.get("/api/v1/packages", headers=headers)
    assert r.status_code == 200, f"list packages failed: {r.text}"

    # GET /api/v1/packages/{package_id}
    r = client.get(f"/api/v1/packages/{package_id}", headers=headers)
    assert r.status_code == 200, f"get package failed: {r.text}"

    # POST /api/v1/packages/{package_id}/publish
    r = client.post(f"/api/v1/packages/{package_id}/publish", json={"release_notes": "Official Release v1"}, headers=headers)
    assert r.status_code == 200, f"publish package failed: {r.text}"

    # POST /api/v1/packages/{package_id}/clone
    clone_req = {
        "target_program_id": program_id,
        "new_project_code": "PRJ-CLONE-VERIFY",
        "new_project_name": "Cloned Verification Project"
    }
    r = client.post(f"/api/v1/packages/{package_id}/clone", json=clone_req, headers=headers)
    assert r.status_code == 200, f"clone package failed: {r.text}"
    cloned_project_id = r.json()["id"]

    # GET /api/v1/packages/history/{project_id}
    r = client.get(f"/api/v1/packages/history/{cloned_project_id}", headers=headers)
    assert r.status_code == 200, f"get clone history failed: {r.text}"
    assert len(r.json()) >= 1

    # -------------------------------------------------------------
    # 8. DATA CAPTURE ENGINE (4 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/data-capture/templates
    dc_template_payload = {
        "project_id": project_id,
        "name": "Flow Rate Tabular Form",
        "schema_definition": [
            {"name": "time_min", "type": "number", "unit": "min", "required": True},
            {"name": "measured_weight_g", "type": "number", "unit": "g", "required": True}
        ]
    }
    r = client.post("/api/v1/data-capture/templates", json=dc_template_payload, headers=headers)
    assert r.status_code == 200, f"create data-capture template failed: {r.text}"
    dc_template_id = r.json()["id"]

    # GET /api/v1/data-capture/templates
    r = client.get(f"/api/v1/data-capture/templates?project_id={project_id}", headers=headers)
    assert r.status_code == 200, f"list data-capture templates failed: {r.text}"
    assert len(r.json()) >= 1

    # -------------------------------------------------------------
    # 9. TEST EXECUTION ENGINE (8 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/executions
    exec_payload = {
        "project_id": project_id,
        "protocol_id": protocol_id
    }
    r = client.post("/api/v1/executions", json=exec_payload, headers=headers)
    assert r.status_code == 200, f"create execution run failed: {r.text}"
    execution_id = r.json()["id"]

    # GET /api/v1/executions
    r = client.get("/api/v1/executions", headers=headers)
    assert r.status_code == 200, f"list executions failed: {r.text}"

    # GET /api/v1/executions/{execution_id}
    r = client.get(f"/api/v1/executions/{execution_id}", headers=headers)
    assert r.status_code == 200, f"get execution failed: {r.text}"

    # POST /api/v1/executions/{execution_id}/start
    r = client.post(f"/api/v1/executions/{execution_id}/start", headers=headers)
    assert r.status_code == 200, f"start execution failed: {r.text}"
    assert r.json()["status"] == "IN_PROGRESS"

    # POST /api/v1/executions/{execution_id}/pause
    r = client.post(f"/api/v1/executions/{execution_id}/pause", headers=headers)
    assert r.status_code == 200, f"pause execution failed: {r.text}"
    assert r.json()["status"] == "PAUSED"

    # POST /api/v1/executions/{execution_id}/resume
    r = client.post(f"/api/v1/executions/{execution_id}/resume", headers=headers)
    assert r.status_code == 200, f"resume execution failed: {r.text}"
    assert r.json()["status"] == "IN_PROGRESS"

    # GET /api/v1/executions/{execution_id}/steps
    r = client.get(f"/api/v1/executions/{execution_id}/steps", headers=headers)
    assert r.status_code == 200, f"get execution steps failed: {r.text}"
    assert len(r.json()) >= 1

    # -------------------------------------------------------------
    # 10. EVIDENCE MANAGEMENT (4 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/evidence/upload
    fake_evidence = b"Gravimetric Reading: 5.01g water weighed. System PASS."
    r = client.post(
        "/api/v1/evidence/upload",
        data={
            "project_id": project_id,
            "execution_id": execution_id,
            "step_id": step_id,
            "category": "REPORT"
        },
        files={"file": ("balance_log.txt", io.BytesIO(fake_evidence), "text/plain")},
        headers=headers
    )
    assert r.status_code == 200, f"upload evidence failed: {r.text}"
    evidence_id = r.json()["id"]

    # GET /api/v1/evidence/{evidence_id}
    r = client.get(f"/api/v1/evidence/{evidence_id}", headers=headers)
    assert r.status_code == 200, f"get evidence failed: {r.text}"

    # GET /api/v1/evidence/{evidence_id}/download
    r = client.get(f"/api/v1/evidence/{evidence_id}/download", headers=headers)
    assert r.status_code == 200, f"download evidence failed: {r.text}"
    assert r.content == fake_evidence

    # POST /api/v1/evidence/{evidence_id}/verify-integrity
    r = client.post(f"/api/v1/evidence/{evidence_id}/verify-integrity", headers=headers)
    assert r.status_code == 200, f"verify evidence integrity failed: {r.text}"
    assert r.json()["is_intact"] == True

    # -------------------------------------------------------------
    # 11. SUBMIT DATA CAPTURE & EXECUTION STEP
    # -------------------------------------------------------------
    # POST /api/v1/data-capture/submissions
    dc_sub_payload = {
        "template_id": dc_template_id,
        "execution_id": execution_id,
        "step_id": step_id,
        "rows": [
            {"time_min": 5, "measured_weight_g": 5.01}
        ]
    }
    r = client.post("/api/v1/data-capture/submissions", json=dc_sub_payload, headers=headers)
    assert r.status_code == 200, f"submit data capture failed: {r.text}"
    dc_submission_id = r.json()["id"]

    # GET /api/v1/data-capture/submissions/{submission_id}
    r = client.get(f"/api/v1/data-capture/submissions/{dc_submission_id}", headers=headers)
    assert r.status_code == 200, f"get data capture submission failed: {r.text}"

    # POST /api/v1/executions/{execution_id}/steps/{step_id}/submit
    r = client.post(
        f"/api/v1/executions/{execution_id}/steps/{step_id}/submit",
        json={"verdict": "PASS", "actual_result": "5.01g measured, meets acceptance criteria."},
        headers=headers
    )
    assert r.status_code == 200, f"submit execution step failed: {r.text}"

    # POST /api/v1/executions/{execution_id}/submit-review
    r = client.post(f"/api/v1/executions/{execution_id}/submit-review", headers=headers)
    assert r.status_code == 200, f"submit execution review failed: {r.text}"
    assert r.json()["status"] == "SUBMITTED"

    # -------------------------------------------------------------
    # 12. DEVIATIONS & ISSUES (7 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/deviations
    dev_payload = {
        "project_id": project_id,
        "execution_id": execution_id,
        "step_id": step_id,
        "title": "Minor Drift in Balancer",
        "description": "Initial tare shifted by 0.02g",
        "severity": "MINOR"
    }
    r = client.post("/api/v1/deviations", json=dev_payload, headers=headers)
    assert r.status_code == 200, f"create deviation failed: {r.text}"
    deviation_id = r.json()["id"]

    # GET /api/v1/deviations
    r = client.get(f"/api/v1/deviations?project_id={project_id}", headers=headers)
    assert r.status_code == 200, f"list deviations failed: {r.text}"

    # GET /api/v1/deviations/{deviation_id}
    r = client.get(f"/api/v1/deviations/{deviation_id}", headers=headers)
    assert r.status_code == 200, f"get deviation failed: {r.text}"

    # POST /api/v1/deviations/{deviation_id}/investigations
    r = client.post(
        f"/api/v1/deviations/{deviation_id}/investigations",
        json={"root_cause": "Draft shield was slightly open", "impact_assessment": "No impact after re-tare"},
        headers=headers
    )
    assert r.status_code == 200, f"add deviation investigation failed: {r.text}"

    # POST /api/v1/deviations/{deviation_id}/corrective-actions
    r = client.post(
        f"/api/v1/deviations/{deviation_id}/corrective-actions",
        json={"action_description": "Clean draft shield and recalibrate zero point", "assigned_to": new_user_id},
        headers=headers
    )
    assert r.status_code == 200, f"add corrective action failed: {r.text}"

    # POST /api/v1/deviations/{deviation_id}/retests
    r = client.post(
        f"/api/v1/deviations/{deviation_id}/retests",
        json={"step_id": step_id, "verdict": "PASS", "actual_result": "Tare verified at 0.0000g"},
        headers=headers
    )
    assert r.status_code == 200, f"add retest record failed: {r.text}"

    # POST /api/v1/deviations/{deviation_id}/close
    r = client.post(
        f"/api/v1/deviations/{deviation_id}/close",
        json={"closure_reason": "Retest successful and verified"},
        headers=headers
    )
    assert r.status_code == 200, f"close deviation failed: {r.text}"
    assert r.json()["status"] == "CLOSED"

    # -------------------------------------------------------------
    # 13. APPROVALS (4 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/approvals
    appr_payload = {
        "project_id": project_id,
        "entity_type": "EXECUTION",
        "entity_id": execution_id
    }
    r = client.post("/api/v1/approvals", json=appr_payload, headers=headers)
    assert r.status_code == 200, f"create approval failed: {r.text}"
    approval_id = r.json()["id"]

    # GET /api/v1/approvals
    r = client.get(f"/api/v1/approvals?project_id={project_id}", headers=headers)
    assert r.status_code == 200, f"list approvals failed: {r.text}"

    # GET /api/v1/approvals/{approval_id}
    r = client.get(f"/api/v1/approvals/{approval_id}", headers=headers)
    assert r.status_code == 200, f"get approval failed: {r.text}"

    # Login as second user to test separation of duties approval
    login2 = client.post("/api/v1/auth/login", json={"email": "tester.full@globalpharma.com", "password": "Password123!"})
    token2_headers = {"Authorization": f"Bearer {login2.json()['access_token']}"}

    # POST /api/v1/approvals/{approval_id}/decision
    decision_payload = {
        "decision": "APPROVED",
        "decision_reason": "All operational criteria and gravimetric logs verified."
    }
    r = client.post(f"/api/v1/approvals/{approval_id}/decision", json=decision_payload, headers=token2_headers)
    assert r.status_code == 200, f"submit approval decision failed: {r.text}"
    assert r.json()["status"] == "APPROVED"

    # -------------------------------------------------------------
    # 14. EXPORTS (PDF & ZIP) (3 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/exports (PDF)
    r = client.post("/api/v1/exports", json={"project_id": project_id, "export_type": "PDF"}, headers=headers)
    assert r.status_code == 200, f"create PDF export failed: {r.text}"
    export_id = r.json()["id"]

    # GET /api/v1/exports/{export_id}
    r = client.get(f"/api/v1/exports/{export_id}", headers=headers)
    assert r.status_code == 200, f"get export job failed: {r.text}"
    assert r.json()["status"] == "COMPLETED"

    # GET /api/v1/exports/{export_id}/download
    r = client.get(f"/api/v1/exports/{export_id}/download", headers=headers)
    assert r.status_code == 200, f"download export failed: {r.text}"
    assert len(r.content) > 0

    # -------------------------------------------------------------
    # 15. REQUIREMENTS & TRACEABILITY (6 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/requirements
    req_payload = {
        "project_id": project_id,
        "code": "REQ-HPLC-01",
        "title": "Volumetric Flow Rate Specification",
        "description": "Flow rate accuracy must be within 1.0%",
        "category": "FUNCTIONAL_SPEC"
    }
    r = client.post("/api/v1/requirements", json=req_payload, headers=headers)
    assert r.status_code == 200, f"create requirement failed: {r.text}"
    req_id = r.json()["id"]

    # GET /api/v1/requirements
    r = client.get(f"/api/v1/requirements?project_id={project_id}", headers=headers)
    assert r.status_code == 200, f"list requirements failed: {r.text}"

    # POST /api/v1/risks
    risk_payload = {
        "project_id": project_id,
        "code": "RSK-HPLC-PUMP",
        "title": "Pump Seal Leakage",
        "failure_mode": "Loss of mobile phase compression",
        "severity": "HIGH",
        "likelihood": "LOW",
        "requirement_ids": [req_id]
    }
    r = client.post("/api/v1/risks", json=risk_payload, headers=headers)
    assert r.status_code == 200, f"create risk failed: {r.text}"

    # POST /api/v1/traceability/links
    r = client.post("/api/v1/traceability/links", json={"requirement_id": req_id, "test_case_id": case_id}, headers=headers)
    assert r.status_code == 200, f"create traceability link failed: {r.text}"

    # GET /api/v1/projects/{project_id}/traceability-matrix
    r = client.get(f"/api/v1/projects/{project_id}/traceability-matrix", headers=headers)
    assert r.status_code == 200, f"get traceability matrix failed: {r.text}"

    # GET /api/v1/projects/{project_id}/coverage-gaps
    r = client.get(f"/api/v1/projects/{project_id}/coverage-gaps", headers=headers)
    assert r.status_code == 200, f"get coverage gaps failed: {r.text}"
    assert r.json()["coverage_percentage"] == 100.0

    # -------------------------------------------------------------
    # 16. DOCUMENT INTELLIGENCE (2 endpoints)
    # -------------------------------------------------------------
    # POST /api/v1/documents/ingest
    sop_bytes = b"HPLC Standard Operating Procedure: Pump calibration and leak test at 200 bar."
    r = client.post(
        "/api/v1/documents/ingest",
        data={"project_id": project_id, "title": "HPLC Pump SOP", "document_type": "SOP"},
        files={"file": ("hplc_sop.txt", io.BytesIO(sop_bytes), "text/plain")},
        headers=headers
    )
    assert r.status_code == 200, f"ingest document failed: {r.text}"
    doc_id = r.json()["id"]

    # GET /api/v1/documents/{document_id}
    r = client.get(f"/api/v1/documents/{doc_id}", headers=headers)
    assert r.status_code == 200, f"get document failed: {r.text}"
    assert r.json()["title"] == "HPLC Pump SOP"

    # -------------------------------------------------------------
    # 17. AI ORCHESTRATION & EVIDENCE INTELLIGENCE (6 endpoints)
    # -------------------------------------------------------------
    # GET /api/v1/ai/models
    r = client.get("/api/v1/ai/models", headers=headers)
    assert r.status_code == 200, f"get AI models failed: {r.text}"
    assert "supported_models" in r.json()

    # POST /api/v1/ai/retrieval
    rag_payload = {
        "project_id": project_id,
        "query": "pump calibration procedure leak test",
        "top_k": 3
    }
    r = client.post("/api/v1/ai/retrieval", json=rag_payload, headers=headers)
    assert r.status_code == 200, f"RAG retrieval failed: {r.text}"
    assert len(r.json()) >= 1

    # POST /api/v1/ai/evidence-analysis
    r = client.post("/api/v1/ai/evidence-analysis", json={"evidence_id": evidence_id}, headers=headers)
    assert r.status_code == 200, f"AI evidence analysis failed: {r.text}"
    analysis_id = r.json()["id"]

    # GET /api/v1/ai/evidence-analysis/{analysis_id}
    r = client.get(f"/api/v1/ai/evidence-analysis/{analysis_id}", headers=headers)
    assert r.status_code == 200, f"get AI analysis failed: {r.text}"
    assert r.json()["id"] == analysis_id

    # POST /api/v1/ai/evidence-analysis/{analysis_id}/review
    r = client.post(
        f"/api/v1/ai/evidence-analysis/{analysis_id}/review",
        json={"decision": "ACCEPTED", "reviewer_comments": "Verified gravimetric findings match HPLC protocol"},
        headers=headers
    )
    assert r.status_code == 200, f"review AI analysis failed: {r.text}"

    # GET /api/v1/ai/usage
    r = client.get("/api/v1/ai/usage", headers=headers)
    assert r.status_code == 200, f"get AI usage failed: {r.text}"
    assert r.json()["total_operations"] >= 1

    # POST /api/v1/projects/{project_id}/archive (Project archive endpoint)
    r = client.post(f"/api/v1/projects/{project_id}/archive", headers=headers)
    assert r.status_code == 200, f"archive project failed: {r.text}"
    assert r.json()["status"] == "ARCHIVED"
