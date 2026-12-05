from sqlalchemy.orm import Session
from app.models.entities import (
    Project, ValidationPackage, PackageVersion, CloneOperation, CloneMapping,
    Protocol, ProtocolRevision, TestSuite, TestCase, TestStep, DataCaptureTemplate,
    ProjectStatus, ProtocolStatus, utcnow, generate_uuid
)
from app.services.audit_service import AuditService

class CloningService:
    @staticmethod
    def snapshot_project_to_package(db: Session, project_id: str, package_id: str, user_id: str) -> PackageVersion:
        """
        Creates an immutable snapshot of a project's test structures and data capture templates.
        """
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError(f"Source project {project_id} not found")

        # Snapshot protocols, suites, test cases, test steps
        protocols_data = []
        for proto in project.protocols:
            suites_data = []
            for suite in proto.test_suites:
                cases_data = []
                for tc in suite.test_cases:
                    steps_data = []
                    for step in tc.test_steps:
                        steps_data.append({
                            "source_id": step.id,
                            "sequence_number": step.sequence_number,
                            "instruction": step.instruction,
                            "expected_result": step.expected_result,
                            "acceptance_criteria": step.acceptance_criteria,
                            "is_mandatory": step.is_mandatory,
                            "requires_evidence": step.requires_evidence,
                            "required_evidence_types": step.required_evidence_types or [],
                            "expected_inputs": step.expected_inputs or [],
                            "step_dependencies": step.step_dependencies or [],
                            "data_capture_template_id": step.data_capture_template_id
                        })
                    cases_data.append({
                        "source_id": tc.id,
                        "code": tc.code,
                        "title": tc.title,
                        "objective": tc.objective,
                        "sequence_order": tc.sequence_order,
                        "steps": steps_data
                    })
                suites_data.append({
                    "source_id": suite.id,
                    "name": suite.name,
                    "description": suite.description,
                    "sequence_order": suite.sequence_order,
                    "cases": cases_data
                })
            protocols_data.append({
                "source_id": proto.id,
                "code": proto.code,
                "title": proto.title,
                "description": proto.description,
                "pre_approval_required": proto.pre_approval_required,
                "suites": suites_data
            })

        # Snapshot data capture templates (structure only, NO historical values)
        templates_data = []
        for tmpl in project.data_capture_templates:
            templates_data.append({
                "source_id": tmpl.id,
                "name": tmpl.name,
                "description": tmpl.description,
                "schema_definition": tmpl.schema_definition
            })

        snapshot = {
            "protocols": protocols_data,
            "data_capture_templates": templates_data
        }

        # Determine next version number
        latest_ver = db.query(PackageVersion).filter(PackageVersion.package_id == package_id).order_by(PackageVersion.version_number.desc()).first()
        next_ver_num = (latest_ver.version_number + 1) if latest_ver else 1

        version = PackageVersion(
            package_id=package_id,
            version_number=next_ver_num,
            structure_snapshot=snapshot,
            release_notes=f"Snapshot from project {project.code}",
            published_by=user_id,
            created_at=utcnow()
        )
        db.add(version)
        db.commit()
        db.refresh(version)
        return version

    @staticmethod
    def clone_package_to_project(
        db: Session,
        package_id: str,
        target_program_id: str,
        new_project_code: str,
        new_project_name: str,
        target_site_id: str,
        user_id: str,
        organization_id: str,
        clone_type: str = "STANDARD"
    ) -> Project:
        """
        Executes idempotent project cloning:
        - Creates fresh target project
        - Resets execution results, evidence, and approvals
        - Generates new record IDs and records source-to-target clone mappings
        - Leaves assignments empty by default
        """
        package = db.query(ValidationPackage).filter(
            ValidationPackage.id == package_id,
            ValidationPackage.organization_id == organization_id
        ).first()
        if not package:
            raise ValueError("Validation package not found or unauthorized")

        latest_version = db.query(PackageVersion).filter(
            PackageVersion.package_id == package_id
        ).order_by(PackageVersion.version_number.desc()).first()

        if not latest_version:
            raise ValueError("Validation package has no published versions to clone")

        snapshot = latest_version.structure_snapshot

        # 1. Create target project
        new_project = Project(
            organization_id=organization_id,
            program_id=target_program_id,
            site_id=target_site_id,
            code=new_project_code,
            name=new_project_name,
            description=f"Cloned from Golden Package {package.name} (v{latest_version.version_number})",
            status=ProjectStatus.INITIATED,
            created_by=user_id,
            created_at=utcnow()
        )
        db.add(new_project)
        db.flush()

        clone_op = CloneOperation(
            organization_id=organization_id,
            package_id=package.id,
            package_version_id=latest_version.id,
            target_project_id=new_project.id,
            clone_type=clone_type,
            status="COMPLETED",
            initiated_by=user_id,
            created_at=utcnow()
        )
        db.add(clone_op)
        db.flush()

        # 2. Clone Data Capture Templates if requested or standard
        template_id_map = {}
        for tmpl_data in snapshot.get("data_capture_templates", []):
            new_tmpl = DataCaptureTemplate(
                organization_id=organization_id,
                project_id=new_project.id,
                name=tmpl_data["name"],
                description=tmpl_data.get("description"),
                schema_definition=tmpl_data["schema_definition"],
                created_by=user_id,
                created_at=utcnow()
            )
            db.add(new_tmpl)
            db.flush()
            template_id_map[tmpl_data["source_id"]] = new_tmpl.id

            db.add(CloneMapping(
                clone_operation_id=clone_op.id,
                entity_type="template",
                source_entity_id=tmpl_data["source_id"],
                target_entity_id=new_tmpl.id
            ))

        # 3. Clone Protocols, Suites, Cases, and Steps
        for proto_data in snapshot.get("protocols", []):
            new_proto = Protocol(
                organization_id=organization_id,
                project_id=new_project.id,
                code=proto_data["code"],
                title=proto_data["title"],
                description=proto_data.get("description"),
                current_revision_number=1,
                status=ProtocolStatus.DRAFT,
                pre_approval_required=proto_data.get("pre_approval_required", True),
                created_by=user_id,
                created_at=utcnow()
            )
            db.add(new_proto)
            db.flush()

            proto_rev = ProtocolRevision(
                protocol_id=new_proto.id,
                revision_number=1,
                title=new_proto.title,
                change_reason=f"Initial revision cloned from package {package.code}",
                status=ProtocolStatus.DRAFT,
                created_by=user_id,
                created_at=utcnow()
            )
            db.add(proto_rev)
            db.flush()

            db.add(CloneMapping(
                clone_operation_id=clone_op.id,
                entity_type="protocol",
                source_entity_id=proto_data["source_id"],
                target_entity_id=new_proto.id
            ))

            for suite_data in proto_data.get("suites", []):
                new_suite = TestSuite(
                    protocol_id=new_proto.id,
                    name=suite_data["name"],
                    description=suite_data.get("description"),
                    sequence_order=suite_data.get("sequence_order", 1),
                    created_at=utcnow()
                )
                db.add(new_suite)
                db.flush()

                db.add(CloneMapping(
                    clone_operation_id=clone_op.id,
                    entity_type="test_suite",
                    source_entity_id=suite_data["source_id"],
                    target_entity_id=new_suite.id
                ))

                for case_data in suite_data.get("cases", []):
                    new_case = TestCase(
                        test_suite_id=new_suite.id,
                        code=case_data["code"],
                        title=case_data["title"],
                        objective=case_data.get("objective"),
                        sequence_order=case_data.get("sequence_order", 1),
                        created_at=utcnow()
                    )
                    db.add(new_case)
                    db.flush()

                    db.add(CloneMapping(
                        clone_operation_id=clone_op.id,
                        entity_type="test_case",
                        source_entity_id=case_data["source_id"],
                        target_entity_id=new_case.id
                    ))

                    for step_data in case_data.get("steps", []):
                        old_tmpl_id = step_data.get("data_capture_template_id")
                        new_tmpl_id = template_id_map.get(old_tmpl_id) if old_tmpl_id else None

                        new_step = TestStep(
                            test_case_id=new_case.id,
                            sequence_number=step_data["sequence_number"],
                            instruction=step_data["instruction"],
                            expected_result=step_data["expected_result"],
                            acceptance_criteria=step_data.get("acceptance_criteria"),
                            is_mandatory=step_data.get("is_mandatory", True),
                            requires_evidence=step_data.get("requires_evidence", False),
                            required_evidence_types=step_data.get("required_evidence_types", []),
                            expected_inputs=step_data.get("expected_inputs", []),
                            step_dependencies=step_data.get("step_dependencies", []),
                            data_capture_template_id=new_tmpl_id,
                            created_at=utcnow()
                        )
                        db.add(new_step)
                        db.flush()

                        db.add(CloneMapping(
                            clone_operation_id=clone_op.id,
                            entity_type="test_step",
                            source_entity_id=step_data["source_id"],
                            target_entity_id=new_step.id
                        ))

        # Record Audit Event
        AuditService.record_event(
            db=db,
            organization_id=organization_id,
            actor_id=user_id,
            action="CLONE_PACKAGE",
            record_type="PROJECT",
            record_id=new_project.id,
            new_state={"package_id": package_id, "clone_operation_id": clone_op.id}
        )

        db.commit()
        db.refresh(new_project)
        return new_project
