def test_program_project_management(client, org_admin_token, org2_admin_token):
    headers = {"Authorization": f"Bearer {org_admin_token}"}
    headers_org2 = {"Authorization": f"Bearer {org2_admin_token}"}

    # 1. Create Program
    prog_res = client.post("/api/v1/programs", json={
        "code": "PROG-BIO-001",
        "name": "Bioreactor Automation Program",
        "description": "Validation of automated bioreactors"
    }, headers=headers)
    assert prog_res.status_code == 200
    prog_id = prog_res.json()["id"]

    # 2. Cross-organization isolation test
    cross_res = client.get(f"/api/v1/programs/{prog_id}", headers=headers_org2)
    assert cross_res.status_code == 404

    # 3. Create Project under Program
    proj_res = client.post("/api/v1/projects", json={
        "program_id": prog_id,
        "code": "PRJ-BIO-BATCH1",
        "name": "Bioreactor Batch 1 Qualification"
    }, headers=headers)
    assert proj_res.status_code == 200
    proj_id = proj_res.json()["id"]

    # 4. Attempt to create project with cross-org program
    invalid_proj = client.post("/api/v1/projects", json={
        "program_id": prog_id,
        "code": "PRJ-INVALID",
        "name": "Invalid Org Project"
    }, headers=headers_org2)
    assert invalid_proj.status_code == 400
